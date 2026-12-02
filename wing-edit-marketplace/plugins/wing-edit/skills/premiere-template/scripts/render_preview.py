"""完成動画（プレビュー）を書き出す。パソコン本体で vk_run から実行する（高速な書き出しを使う）。
使い方: vk_run(script="system/scripts/pulseup_pro/render_preview.py", args=["<render_plan.json>", "<出力.mp4>"])
パスは作業フォルダからの相対パス、または絶対パス。
render_plan.json:
{ "fps": 30, "speed": 1.2, "source": "案件/…/撮影素材/xxx.MP4", "src_size": [1728,3072],
  "cuts": [{"a":28.04,"b":29.64,"t0":0.0,"zoom":{"z":1.2,"x":600,"y":1010}}, ...],   # zoom: 出力画面(1080x1920)で人物の中心を置く位置と倍率
        # 冒頭アニメ: "zoom":{"anim":[[0,1.0,540,960],[0.667,1.3,580,975],[4.1,1.5,620,985]]}（タイムライン秒, 倍率, x, y）
        # 引きの演出: "zoom":{"z":0.9,"x":600,"y":1010,"grade":"drama"}
  "overlays": [{"png":"…/telop_00.png","t0":1.33,"t1":3.40}, ...],
  "logo": {"png":"…/ロゴ.png","width":296,"x":59,"y":8,"opacity":0.8},
  "flash": [3.27],
  "se": [{"file":"…/pop.mp3","t":0.0,"vol":0.6}, ...],
  "bgm": {"file":"…/bgm.mp4","stream":1,"src_in":3.83,"t0":3.40,"t1":43.0,"lufs":-27},
  "loudness": -14 }
"""
import sys, json, subprocess, re
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import vk
ROOT = Path(__file__).resolve().parents[3]
def P(p):
    p = Path(p); return p if p.is_absolute() else ROOT / p
plan = json.loads(P(sys.argv[1]).read_text(encoding='utf-8')); out = P(sys.argv[2])
fps = plan.get('fps', 30); FPS = '30000/1001' if abs(fps - 29.97) < 0.01 else str(fps)
sp = plan.get('speed', 1.0); W, H = plan.get('src_size', [1728, 3072])
inputs = ['-i', str(P(plan['source']))]; fc = []; n = 1
def lin(anim, T):
    pts = anim
    if T <= pts[0][0]: return pts[0][1:]
    for (t0, *a), (t1, *b) in zip(pts, pts[1:]):
        if T <= t1: k = (T - t0) / (t1 - t0); return [x + (y - x) * k for x, y in zip(a, b)]
    return pts[-1][1:]
for i, c in enumerate(plan['cuts']):
    a, b, t0 = c['a'], c['b'], c['t0']; z = c.get('zoom', {'z': 1.0, 'x': 540, 'y': 960})
    base = f"[0:v]trim=start={a:.5f}:end={b:.5f},setpts=(PTS-STARTPTS)/{sp},fps={FPS},format=yuv420p"
    if 'anim' in z:
        pts = z['anim']
        def ex(k):
            e = f"{pts[-1][k]}"
            for (ta, *va), (tb, *vb) in reversed(list(zip(pts, pts[1:]))):
                e = f"if(lt(T,{tb}),{va[k-1]}+({vb[k-1]}-{va[k-1]})*(T-{ta})/({tb}-{ta}),{e})"
            return e.replace('T', f"({t0:.5f}+in/{fps})")
        fc.append(base + f",zoompan=z='max(1,{ex(1)})':x='iw/2-({ex(2)})/1080*iw/zoom':y='ih/2-({ex(3)})/1920*ih/zoom':d=1:s=1080x1920:fps={FPS}[v{i}]")
    elif z['z'] < 1:
        w, h = int(1080 * z['z']) // 2 * 2, int(1920 * z['z']) // 2 * 2
        g = ',eq=saturation=0.55:contrast=1.08,vignette=PI/4' if z.get('grade') == 'drama' else ''
        fc.append(base + f",scale={w}:{h},pad=1080:1920:{int(z['x'] - w/2)}:{int(z['y'] - h/2)}:black{g}[v{i}]")
    else:
        ww, hh = W / z['z'], H / z['z']; x = W / 2 - (z['x'] / 1080) * ww; y = H / 2 - (z['y'] / 1920) * hh
        x = min(max(0, x), W - ww); y = min(max(0, y), H - hh)
        fc.append(base + f",crop={ww:.0f}:{hh:.0f}:{x:.0f}:{y:.0f},scale=1080:1920[v{i}]")
    d = (b - a) / sp
    fc.append(f"[0:a]atrim=start={a:.5f}:end={b:.5f},asetpts=PTS-STARTPTS,atempo={sp},afade=t=in:d=0.01,afade=t=out:st={d-0.012:.4f}:d=0.012[a{i}]")
N = len(plan['cuts'])
fc.append(''.join(f'[v{i}][a{i}]' for i in range(N)) + f"concat=n={N}:v=1:a=1[vb][vo]"); cur = 'vb'
for k, o in enumerate(plan.get('overlays', [])):
    inputs += ['-i', str(P(o['png']))]; j = n; n += 1
    fc.append(f"[{cur}][{j}:v]overlay=0:0:enable='between(t,{o['t0']:.4f},{o['t1']-0.001:.4f})'[o{k}]"); cur = f'o{k}'
for k, tf in enumerate(plan.get('flash', [])):
    fc.append(f"color=c=white:s=1080x1920:r={FPS}:d=0.5,format=rgba,fade=t=in:st=0:d=0.13:alpha=1,fade=t=out:st=0.13:d=0.33:alpha=1,setpts=PTS+{tf:.4f}/TB[fl{k}]")
    fc.append(f"[{cur}][fl{k}]overlay=0:0:eof_action=pass[of{k}]"); cur = f'of{k}'
lg = plan.get('logo')
if lg:
    inputs += ['-i', str(P(lg['png']))]; j = n; n += 1
    fc.append(f"[{j}:v]scale={lg['width']}:-1,format=rgba,colorchannelmixer=aa={lg.get('opacity',1)}[logo]")
    fc.append(f"[{cur}][logo]overlay={lg['x']}:{lg['y']}[olg]"); cur = 'olg'
fc.append(f"[{cur}]format=yuv420p[vout]")
mix = ['[vo]']
for k, s in enumerate(plan.get('se', [])):
    inputs += ['-i', str(P(s['file']))]; j = n; n += 1; ms = int(s['t'] * 1000)
    fc.append(f"[{j}:a]aresample=48000,aformat=channel_layouts=stereo,volume={s.get('vol',0.6)},adelay={ms}|{ms}[se{k}]"); mix.append(f'[se{k}]')
bg = plan.get('bgm')
if bg:
    f = P(bg['file']); st = bg.get('stream', 0); dur = bg['t1'] - bg['t0']
    r = subprocess.run([vk.ffmpeg(), '-hide_banner', '-nostats', '-ss', str(bg['src_in']), '-t', str(dur), '-i', str(f), '-map', f'0:a:{st}', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True, errors='replace')
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr); I = float(m[-1]) if m else -20.0
    gain = bg.get('lufs', -27) - I if I > -60 else 0
    print(f'BGM {I} LUFS -> {gain:+.1f} dB', flush=True)
    inputs += ['-ss', str(bg['src_in']), '-t', str(dur), '-i', str(f)]; j = n; n += 1; ms = int(bg['t0'] * 1000)
    fc.append(f"[{j}:a:{st}]aresample=48000,aformat=channel_layouts=stereo,volume={gain}dB,afade=t=in:d=0.3,afade=t=out:st={dur-0.6:.3f}:d=0.6,adelay={ms}|{ms}[bgm]"); mix.append('[bgm]')
L = plan.get('loudness', -14)
fc.append(''.join(mix) + f"amix=inputs={len(mix)}:duration=first:normalize=0,loudnorm=I={L}:TP=-1.5:LRA=9,aresample=192000,alimiter=limit=0.79:level=false,aresample=48000[aout]")
g = out.with_suffix('.filter.txt'); out.parent.mkdir(parents=True, exist_ok=True); g.write_text(';\n'.join(fc), encoding='utf-8')
cmd = [vk.ffmpeg(), '-hide_banner', '-loglevel', 'error', '-y', *inputs, '-filter_complex_script', str(g), '-map', '[vout]', '-map', '[aout]',
       *vk.venc('h264', '16M'), '-r', FPS, '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(out)]
subprocess.run(cmd, check=True)
try: g.unlink()
except Exception: pass
print('done', out)
