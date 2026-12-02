"""例（架空の案件）: SAMPLE チャンネル【03-1】のプロジェクトをひな形に【03-2】を作る。
timeline.json（compose.py の出力）と prproj_analysis.md（analyze の結果）を見ながら、
plan.json（Premiere 用）・overlays.json（テロップ画像用）・render_plan.json（完成動画用）を作る。
★ の数字・名前は、analyze の結果を見てその案件に合わせて書き換える。
"""
import json
tl = json.load(open('timeline.json')); fps = tl['fps']; total = tl['total']; span = tl['take_span']
WS = "/Users/<ユーザー名>/Desktop/動画制作"                    # ★ 作業フォルダの絶対パス
REL = "案件/SAMPLE/【03-2】朝の習慣"                             # ★ 案件（作業フォルダからの相対パス）
PKG = WS + "/" + REL + "/3_完成/Premiere"

# ---- ★ 参考プロジェクトの役割（analyze の結果から決める）
CUT_TRACK = "V1"                 # 本編（リンクされた音声 A1 は自動で付いてくる）
N_CUTS = 57                      # 参考の V1 のクリップ数
DRAMA_CUTS = [23, 24, 25]        # 色補正などの演出が付いたカット（演出をかけたい場面に使う）
ADJ_TRACK = "V2"                 # ズーム用の調整レイヤー（区間ごと）
TELOP_TRACK = "V4"
TEL_TPL = [0, 2, 5, 3]           # テロップ順に、参考のどの枠（index）を使うか
STYLE = {0: 'punch_red', 3: 'yellow'}   # 完成動画用の見た目（それ以外は plain_white）
TITLE = {"track": "V5", "index": 0, "texts": [None, "朝5分で\r変わる?", None]}   # タイトルの文字（None=変えない）
TRANS = ["V7", "V8"]; OLD_INTRO_END = 124; TRANS_T0 = 121       # 転換（参考での区切りのフレーム）
SE = [("A2", 0, 'title', "pop.mp3"), ("A2", 1, 0, "hit.mp3"), ("A3", 0, 3, "ding.mp3")]  # (トラック, index, 付いていたテロップ枠, ファイル名)
BGM = {"track": "A4", "index": 0, "file": "bgm.mp4", "stream": 1, "src_in": 3.8}
KEEP = ["V6", "V9"]              # ロゴ・ガイドは全尺に伸ばす

hook_end = span['hook'][1]; ie = span['point1'][0]; end0 = span['ending'][0]
items = []
pool = [i for i in range(N_CUTS) if i not in DRAMA_CUTS]
for c in tl['cuts']:
    items.append({"track": CUT_TRACK, "index": pool.pop(0), "t0": c['t0'], "t1": c['t1'], "src_in_sec": c['src_in'], "speed": tl['speed']})
for k, (a, b) in enumerate([(0, ie), (ie, end0), (end0, total)]):
    items.append({"track": ADJ_TRACK, "index": k, "t0": a, "t1": b})
tstart = {}
for t, tp in zip(tl['telops'], TEL_TPL):
    items.append({"track": TELOP_TRACK, "index": tp, "t0": t['t0'], "t1": t['t1'], "texts": [t['text']]}); tstart[tp] = t['t0']
items.append(dict(TITLE, t0=0, t1=hook_end))
shift = ie - OLD_INTRO_END
for tr in TRANS:
    for k in range(2): items.append({"track": tr, "index": k, "shift": shift})
def se_time(m): return 0 if m == 'title' else (TRANS_T0 + shift if m == 'trans' else tstart[m])
for tr, k, m, f in SE: items.append({"track": tr, "index": k, "t0": se_time(m), "keep_length": True})
items.append({"track": BGM['track'], "index": BGM['index'], "t0": ie, "t1": total})
plan = {"sequence_name": "【03-2】朝の習慣", "total_frames": total, "relink_dir": PKG + "/リンク素材",
        "media_swap": [{"old_name": "OLD_CLIP.MP4", "new_file": "NEW_CLIP.MP4", "duration_frames": 4624, "timecode": "10:00:00;00"}],  # ★ ffprobe で調べる
        "items": items, "keep_tracks": KEEP}
json.dump(plan, open('plan.json', 'w'), ensure_ascii=False, indent=1)

ov = {"y": 0.577, "size": 96,
      "items": [{"name": f"telop_{i:02d}", "text": t['text'], "style": STYLE.get(tp, 'plain_white')} for i, (t, tp) in enumerate(zip(tl['telops'], TEL_TPL))],
      "title": {"label": "質問！", "band": "会社員のみなさん", "main": "朝5分で\r変わる?", "accent_last_line": True}}
json.dump(ov, open('overlays.json', 'w'), ensure_ascii=False, indent=1)

s = lambda f: round(f / fps, 4)
def zoom(t0):
    if t0 < ie: return {"anim": [[0, 1.0, 540, 960], [0.667, 1.3, 580, 975], [4.1, 1.5, 620, 985]]}
    if t0 >= end0: return {"z": 1.5, "x": 600, "y": 1070}
    return {"z": 1.2, "x": 600, "y": 1010}
PNG = REL + "/3_完成/Premiere/予備_XML/テロップ画像"
rp = {"fps": fps, "speed": tl['speed'], "source": REL + "/2_素材/撮影素材/NEW_CLIP.MP4", "src_size": [1728, 3072],
      "cuts": [{"a": c['src_in'], "b": c['src_out'], "t0": s(c['t0']), "zoom": zoom(c['t0'])} for c in tl['cuts']],
      "overlays": [{"png": PNG + "/title.png", "t0": 0, "t1": s(hook_end)}] + [{"png": PNG + f"/telop_{i:02d}.png", "t0": s(t['t0']), "t1": s(t['t1'])} for i, t in enumerate(tl['telops'])],
      "logo": {"png": "案件/SAMPLE/_チャンネル共通/ロゴ/logo.png", "width": 296, "x": 59, "y": 8, "opacity": 0.8},
      "flash": [s(ie) - 0.133],
      "se": [{"file": REL + "/3_完成/Premiere/リンク素材/" + f, "t": s(se_time(m)), "vol": 0.6} for tr, k, m, f in SE],
      "bgm": {"file": REL + "/3_完成/Premiere/リンク素材/" + BGM['file'], "stream": BGM['stream'], "src_in": BGM['src_in'], "t0": s(ie), "t1": s(total), "lufs": -27},
      "loudness": -14}
json.dump(rp, open('render_plan.json', 'w'), ensure_ascii=False, indent=1)
print('ok', s(total))
