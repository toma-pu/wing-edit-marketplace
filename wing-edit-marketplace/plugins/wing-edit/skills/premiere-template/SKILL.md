---
name: premiere-template
description: 過去の Premiere プロジェクト（.prproj）をひな形にして、同じ編集の型で新しい動画を作り、人が Premiere で引き継げるプロジェクトと完成動画を納品する。「このプロジェクトを参考に」「過去案件の編集感を再現して」「同じアカウントに上げる動画」「Premiereで引き継げる形で」「プロジェクトファイルで納品」と言われたとき、または案件の 2_素材/参考プロジェクト に .prproj があるときに使う。
---

# 過去プロジェクトをひな形にした編集（Premiere 引き継ぎ納品）

参考プロジェクトのテロップ・効果音・ズーム・速度・BGM・ロゴを**そのまま使い回し**、中身（カット・テロップの文字・タイミング）だけを新しい素材に差し替える。テロップは元と同じエッセンシャルグラフィックスのまま残るので、Premiere 上で打ち直せる。

## 最初に
1. `video` スキルの「まず確認すること」を済ませる（vk_status・作業フォルダ）
2. 全体ルール `../video/references/house-rules.md` を読む（音声・数字・フォルダ）
3. 手順の詳細 `references/workflow.md` を読み、そのとおり進める
4. 道具はこのスキルの `scripts/`（以下 `<S>`）。重い処理以外はクラウド側の Bash で動かす
   - 初回だけ: `pip install faster-whisper --break-system-packages`
   - プレビュー書き出し用 `render_preview.py` は作業フォルダの `system/scripts/pulseup_pro/` に置く（無ければ `video-setup` の「追加部品」の手順で入れる）

## 流れ（概要）
1. **受け取り**: 参考 .prproj（＋リンク素材）を `2_素材/参考プロジェクト/`、撮影データを `2_素材/撮影素材/` へ。台本・指示を `1_指示書/brief.md` に
2. **型の分析**: `python3 <S>/prproj_tool.py analyze <参考.prproj> <out>` → トラックごとの役割（本編・調整レイヤー・テロップ・タイトル・ロゴ・効果音・BGM）、速度、テロップ枠の書体と「文字数を変えられるか」を把握し、チャンネルの `_チャンネル共通/カルテ.md` に要点を残す
3. **文字起こしと話者判定**: kit の `prepare.py` で audio.wav を作り、`transcribe_fw.py` → `speakers.py`。**演者のテイクだけ**を選ぶ（ルール1）
4. **構成**: `edit.json`（使うテイクとテロップ）→ `compose.py` でタイムライン。テロップは `numerals.py` で数字を半角に（ルール2）、1行9〜10文字
5. **割り当て**: 参考の各クリップを新しい役割に割り当てて `plan.json` を書く（例: `references/example_make_plan.py`）
6. **プロジェクト作成**: `python3 <S>/prproj_tool.py apply <参考.prproj> plan.json <out.prproj>`。「長すぎます」と出たテロップは文を短くするか、文字数を変えられる枠に替える
7. **完成動画**: `telop_png.py` でテロップ画像 → `render_plan.json` → `vk_run(script="system/scripts/pulseup_pro/render_preview.py", args=[plan, 出力mp4])`
8. **予備**: `fallback_xml.py` で予備XMLと字幕SRT
9. **検品**: 完成動画を文字起こしして、使った声がすべて演者か・言葉が切れていないか・数字表記・テロップのはみ出しを確認。静止画を目で見る
10. **納品**: `3_完成/` に mp4、`3_完成/Premiere/` に .prproj・リンク素材・予備_XML・開き方.txt。5行以内で報告

## 守ること
- プロジェクトを外から書き換えるのは公式の方法ではない。**必ず予備XMLも付け**、「Premiere で開けるか一度確認してほしい」と伝える
- シーケンスの fps は参考プロジェクトのものを使う（analyze の fps。29.97 と決めつけない）
- 参考プロジェクトの元ファイルは上書きしない（新しい名前で出力）
- 完成 mp4 のテロップは近似。正確な見た目は Premiere から書き出したもの、と伝える
