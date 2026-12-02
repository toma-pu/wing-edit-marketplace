#!/usr/bin/env python3
"""話者の見分けと、使うテイクの候補づくり（ルール1: 演者の声だけを使う）。
ピンマイクを付けた演者の声は大きく、カメラマン（お手本読み）や周りの声は小さい。
発話ごとの音量（中央値）を2グループに分け、大きい方を「演者」とする。
使い方: python3 speakers.py <audio.wav> <fw.json> <out.json>
出力: 発話ごとに speaker(performer/other), loud, 同じ文の繰り返しグループ, 推奨テイク(recommended)
"""
import sys, json, wave, numpy as np, difflib
wav, fwj, out = sys.argv[1:4]
w = wave.open(wav); sr = w.getframerate()
a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
if w.getnchannels() > 1: a = a.reshape(-1, w.getnchannels()).mean(1)
hop = int(sr * 0.02)
db = 20 * np.log10(np.array([np.sqrt(np.mean(a[i:i+hop]**2) + 1e-9) for i in range(0, len(a) - hop, hop)]) / 32768)
np.save(out.replace('.json', '_db.npy'), db)
segs = json.load(open(fwj))
rows = []
for i, s in enumerate(segs):
    ws = s['words']; st = ws[0][1] if ws else s['start']; en = ws[-1][2] if ws else s['end']
    x = db[int(st / 0.02):int(en / 0.02)]; x = x[x > -45]
    wl = []
    for wd in ws:
        y = db[int(wd[1] / 0.02):max(int(wd[1] / 0.02) + 1, int(wd[2] / 0.02))]
        wl.append(float(np.percentile(y, 80)) if len(y) else -99.0)
    rows.append({'i': i, 'start': st, 'end': en, 'text': s['text'].strip(), 'loud': float(np.percentile(x, 80)) if len(x) else -99.0, 'word_loud': wl, 'words': ws})
vals = np.array([r['loud'] for r in rows if r['loud'] > -90])
# 2-means
c1, c2 = np.percentile(vals, 25), np.percentile(vals, 75)
for _ in range(20):
    g1 = vals[np.abs(vals - c1) <= np.abs(vals - c2)]; g2 = vals[np.abs(vals - c1) > np.abs(vals - c2)]
    if len(g1) and len(g2): c1, c2 = g1.mean(), g2.mean()
thr = float((c1 + c2) / 2)
for r in rows:
    r['speaker'] = 'performer' if r['loud'] >= thr else 'other'
    r['uncertain'] = bool(abs(r['loud'] - thr) < 3)
def norm(t): return ''.join(ch for ch in t if not ch.isspace() and ch not in '、。?？!！')
# 繰り返しグループ（似た文が連続）
gid = 0
for k, r in enumerate(rows):
    if k and difflib.SequenceMatcher(None, norm(rows[k-1]['text']), norm(r['text'])).ratio() > 0.6: r['group'] = rows[k-1]['group']
    else: gid += 1; r['group'] = gid
for g in set(r['group'] for r in rows):
    mem = [r for r in rows if r['group'] == g]
    perf = [r for r in mem if r['speaker'] == 'performer']
    pick = (perf[-1] if perf else None)
    for r in mem: r['recommended'] = (r is pick)
json.dump({'threshold_db': thr, 'rows': rows}, open(out, 'w'), ensure_ascii=False, indent=1)
for r in rows:
    print(f"{r['i']:3d} {r['start']:7.2f}-{r['end']:7.2f} {r['loud']:6.1f}dB {('演者' if r['speaker']=='performer' else '他  ')+('?' if r['uncertain'] else ' ')} g{r['group']:<3d}{' ★' if r['recommended'] else '  '} {r['text']}" )
print(f'境目 {thr:.1f} dB（?=境目に近いので耳か波形で確認。★=推奨: 演者のテイクのうち最後のもの。言い間違いがあれば別の演者テイクを選ぶ）')
