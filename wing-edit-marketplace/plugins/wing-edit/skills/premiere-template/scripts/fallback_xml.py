#!/usr/bin/env python3
"""予備: .prproj が開けなかったとき用の Premiere 読み込み XML（FCP7 XML）と字幕 SRT を作る。
使い方: python3 fallback_xml.py <render_plan.json> <timeline.json> <絶対パスの作業フォルダ> <出力フォルダ> [シーケンス名]
テロップは画像（render_plan の overlays）で入る。文字で打ち直すときは SRT を読み込む。
"""
import sys, json, html, urllib.parse
from pathlib import Path
rp = json.load(open(sys.argv[1])); tl = json.load(open(sys.argv[2])); ROOT = sys.argv[3].rstrip('/'); out = Path(sys.argv[4]); name = sys.argv[5] if len(sys.argv) > 5 else 'sequence'
fps = tl['fps']; nt = 'TRUE' if abs(fps - 29.97) < 0.01 else 'FALSE'; tb = round(fps)
RATE = f'<rate><timebase>{tb}</timebase><ntsc>{nt}</ntsc></rate>'
def A(p): return p if p.startswith('/') else ROOT + '/' + p
def url(p): return 'file://localhost' + urllib.parse.quote(A(p))
fr = lambda s: round(s * fps)
files = {}; ci = [0]
def fileel(path, video=True, audio=True, w=1728, h=3072):
    if path in files: return f'<file id="{files[path]}"/>'
    k = f'file-{len(files)+1}'; files[path] = k
    m = '<media>' + (f'<video><samplecharacteristics>{RATE}<width>{w}</width><height>{h}</height></samplecharacteristics></video>' if video else '') + \
        ('<audio><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics><channelcount>2</channelcount></audio>' if audio else '') + '</media>'
    return f'<file id="{k}"><name>{html.escape(Path(path).name)}</name><pathurl>{url(path)}</pathurl>{RATE}<duration>{fr(3600)}</duration>{m}</file>'
def clip(nm, s, e, i, o, fe, extra=''):
    ci[0] += 1
    return f'<clipitem id="ci-{ci[0]}"><name>{html.escape(nm)}</name><duration>{fr(3600)}</duration>{RATE}<start>{s}</start><end>{e}</end><in>{i}</in><out>{o}</out>{fe}{extra}</clipitem>'
sp = rp.get('speed', 1.0)
TR = f'<filter><effect><name>Time Remap</name><effectid>timeremap</effectid><effectcategory>motion</effectcategory><effecttype>motion</effecttype><mediatype>video</mediatype><parameter><parameterid>variablespeed</parameterid><name>variablespeed</name><value>0</value></parameter><parameter><parameterid>speed</parameterid><name>speed</name><value>{sp*100:g}</value></parameter><parameter><parameterid>reverse</parameterid><name>reverse</name><value>FALSE</value></parameter></effect></filter>' if sp != 1 else ''
SC = f'<filter><effect><name>Basic Motion</name><effectid>basic</effectid><effectcategory>motion</effectcategory><effecttype>motion</effecttype><mediatype>video</mediatype><parameter><parameterid>scale</parameterid><name>Scale</name><value>{1080/rp.get("src_size",[1080])[0]*120:.1f}</value></parameter></effect></filter>'
v1 = []; a1 = []
for c in tl['cuts']:
    i, o = fr(c['src_in']), fr(c['src_out']); fe = fileel(rp['source'])
    v1.append(clip(Path(rp['source']).name, c['t0'], c['t1'], i, o, fe, TR + SC)); a1.append(clip(Path(rp['source']).name, c['t0'], c['t1'], i, o, fe, TR))
v2 = [clip(Path(o['png']).stem, fr(o['t0']), fr(o['t1']), 0, fr(o['t1']) - fr(o['t0']), fileel(o['png'], audio=False, w=1080, h=1920)) for o in rp.get('overlays', [])]
v3 = []
if rp.get('logo'):
    v3 = [clip('ロゴ', 0, tl['total'], 0, tl['total'], fileel(rp['logo']['png'], audio=False, w=1080, h=1920))]
a2 = []; a3 = []; last = -1
for s in sorted(rp.get('se', []), key=lambda x: x['t']):
    st = fr(s['t']); en = st + fr(1.5); it = clip(Path(s['file']).name, st, en, 0, fr(1.5), fileel(s['file'], video=False))
    (a2 if st >= last else a3).append(it); last = max(last, en) if st >= last else last
a4 = []
if rp.get('bgm'):
    b = rp['bgm']; a4 = [clip('BGM', fr(b['t0']), fr(b['t1']), fr(b['src_in']), fr(b['src_in']) + fr(b['t1']) - fr(b['t0']), fileel(b['file']))]
T = lambda xs: '<track>' + ''.join(xs) + '</track>'
xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE xmeml>
<xmeml version="4"><sequence id="seq-1"><name>{html.escape(name)}（予備XML）</name><duration>{tl['total']}</duration>{RATE}
<media><video><format><samplecharacteristics>{RATE}<width>1080</width><height>1920</height><pixelaspectratio>square</pixelaspectratio></samplecharacteristics></format>
{T(v1)}{T(v2)}{T(v3)}</video><audio>{T(a1)}{T(a2)}{T(a3)}{T(a4)}</audio></media></sequence></xmeml>'''
out.mkdir(parents=True, exist_ok=True)
(out / f'予備_{name}.xml').write_text(xml, encoding='utf-8')
def ts(s):
    return f'{int(s//3600):02d}:{int(s%3600//60):02d}:{int(s%60):02d},{int(round((s-int(s))*1000)):03d}'.replace(',1000', ',999')
srt = ''.join(f"{i+1}\n{ts(t['t0']/fps)} --> {ts(t['t1']/fps)}\n{t['text'].replace(chr(13), chr(10))}\n\n" for i, t in enumerate(tl['telops']))
(out / '字幕.srt').write_text(srt, encoding='utf-8')
print('ok', out)
