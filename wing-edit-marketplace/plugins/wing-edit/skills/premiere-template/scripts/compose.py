#!/usr/bin/env python3
"""使うテイクとテロップから、タイムライン（フレーム数）を計算する。
使い方: python3 compose.py <edit.json> <audio_db.npy> <timeline.json>
edit.json:
{ "fps": 30, "speed": 1.2,
  "takes": [ {"id":"hook", "src":[28.0,29.7]}, ... ],        # 使う順。src は元素材の秒（おおよそでよい。音量で前後を詰める）
  "telops": [ {"take":"hook","text":"正直\\rむずかしくないです"},
              {"take":"point2","text":"続けるコツは","from_src":73.72} ]  # from_src: テイクの途中から始まるとき
}
間（0.12秒以上の無音）でカットを分け、前後に少し余白を付ける。声の頭・お尻は切らない。
"""
import sys, json, numpy as np
ed = json.load(open(sys.argv[1])); db = np.load(sys.argv[2]); hop = 0.02
fps = ed.get('fps', 30); sp = ed.get('speed', 1.0); THR = ed.get('threshold_db', -41)
def refine(a, b):
    i0, i1 = int(a / hop), int(b / hop); act = db[i0:i1] > THR; idx = np.where(act)[0]
    if not len(idx): return [[a, b]]
    parts = []; start = idx[0]; sil = 0
    for k in range(idx[0], idx[-1] + 1):
        if act[k]:
            if sil >= 6: parts.append((start, k - sil)); start = k
            sil = 0
        else: sil += 1
    parts.append((start, idx[-1] + 1))
    out = []
    for p, q in parts:
        s, e = (i0 + p) * hop - 0.06, (i0 + q) * hop + 0.08
        if out and s - out[-1][1] < 0.03: out[-1][1] = e
        else: out.append([round(s, 3), round(e, 3)])
    return out
cuts = []; pos = 0
for t in ed['takes']:
    for a, b in refine(*t['src']):
        n = round((b - a) / sp * fps)
        cuts.append({'take': t['id'], 'src_in': a, 'src_out': a + n * sp / fps, 't0': pos, 't1': pos + n}); pos += n
total = pos
def src2tl(x):
    for c in cuts:
        if c['src_in'] - 1e-6 <= x <= c['src_out'] + 1e-6: return c['t0'] + round((x - c['src_in']) / sp * fps)
    for c in cuts:
        if c['src_in'] > x: return c['t0']
    return total
span = {}
for c in cuts:
    s = span.setdefault(c['take'], [c['t0'], c['t1']]); s[1] = c['t1']
tel = []
for t in ed['telops']:
    st = src2tl(t['from_src']) if t.get('from_src') else span[t['take']][0]
    tel.append(dict(t, t0=st))
for i, t in enumerate(tel): t['t1'] = tel[i+1]['t0'] if i + 1 < len(tel) else total
json.dump({'fps': fps, 'speed': sp, 'total': total, 'cuts': cuts, 'telops': tel, 'take_span': span}, open(sys.argv[3], 'w'), ensure_ascii=False, indent=1)
print(f'長さ {total/fps:.2f}秒  カット {len(cuts)}  テロップ {len(tel)}')
for t in tel: print(f"{t['t0']/fps:6.2f}-{t['t1']/fps:6.2f} {t['text']!r}")
