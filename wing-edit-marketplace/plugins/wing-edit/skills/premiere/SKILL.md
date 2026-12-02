---
name: premiere
description: 完成した動画を Premiere Pro で直せる形（XML・字幕・透過素材）で書き出す。納品時は毎回使う。「Premiereで直したい」「Premiere用に出して」「プロジェクトファイル」「メディアがオフライン」と言われたときにも使う。
---

# Premiere Pro 用の書き出し

- 実行: `vk_run(script="system/scripts/premiere/export_premiere.py", args=["<作業フォルダ>"])` → `vk_job` で待つ
  - リール: `<作業フォルダ>` = `案件/<案件名>/_作業/<作業名>`（2〜5分）
  - イベント: `案件/<案件名>/_作業/event`（版を指定するなら args に `edl_digest.json` などを足す）
- 出力: `案件/<案件名>/3_完成/Premiere_<版>/`（.xml・字幕.srt・graphics・開き方.txt）
- 伝え方・注意点は作業フォルダの `.claude/skills/premiere/SKILL.md` を読む

依頼者への伝え方（そのまま使ってよい）:
> Premiere Pro 用のファイルも入れました（3_完成 → Premiere_〇〇 フォルダ）。
> Premiere で「ファイル → 読み込み」からフォルダの中の .xml を選ぶと、編集済みのシーケンスが開きます。
> そのまま保存すれば Premiere のプロジェクトとして使えます。
