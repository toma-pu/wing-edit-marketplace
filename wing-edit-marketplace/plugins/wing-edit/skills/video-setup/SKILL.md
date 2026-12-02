---
name: video-setup
description: WING EDITのセットアップ（初回の導入・更新）と動作チェック。「セットアップして」「動画制作の準備」「動画のツールが動かない」「更新して」と言われたとき、または vk_status で setup_done が false のときに使う。
---

# セットアップ（初回だけ・15〜30分）

1. `vk_status` で状態を確認する。ツールが無ければ、デスクトップ拡張「PulseUp 動画制作エンジン」を入れてもらう（手順書 STEP2）
2. 「15〜30分ほどかかります。インターネットにつないだまま、パソコンの電源を切らずにお待ちください」と伝えて `vk_setup` を呼ぶ
3. `vk_job(job_id, wait_seconds=55)` を「完了」か「失敗」になるまで繰り返す。5分おきくらいに進み具合（[1/5]〜[5/5]）を一言で伝える
4. 最後の出力に `動画制作キット チェック` の一覧が出る
   - すべて [OK] → 作業フォルダ（`vk_status` の workspace）の場所を伝え、
     「Cowork でこのフォルダを選ぶと使い始められます。作りたい動画のイメージと参考動画を送ってください」と案内する
   - [NG] がある → 作業フォルダの `.claude/skills/kit-setup/SKILL.md` の表で直し、
     `vk_run(script="system/setup/check_env.py")` で確かめ直す
5. 「失敗」で止まったとき: `output_tail` を読む。ネットワークの問題（ダウンロードの失敗）なら、もう一度 `vk_setup`。
   それ以外は、最後の数行を依頼者に見せて社内の担当者に相談してもらう

## 追加部品（プラグイン v1.2 以降。セットアップ・更新のあと毎回行う）
作業フォルダ（vk_status の workspace。device_bash では `$HOME/mnt/<workspace_folder_name>`）に対して:
1. **案件フォルダのテンプレート**を作る（すでにあれば何もしない）:
   ```
   mkdir -p 案件/_テンプレート/{1_指示書/参考動画,2_素材/撮影素材,2_素材/参考プロジェクト,3_完成,_作業}
   ```
   `案件/_テンプレート/使い方.txt` に次を書く（無いときだけ）:
   「新しい案件はこのフォルダを、チャンネルのフォルダ（例 案件/SAMPLE/）の中へコピーして『【回番号】タイトル』に名前を変える。
   1_指示書=台本・指示・参考動画 / 2_素材/撮影素材=撮った動画 / 2_素材/参考プロジェクト=参考にする過去のPremiereプロジェクト一式 /
   3_完成=できあがり（Premiere 引き継ぎ用一式も）/ _作業=触らない。チャンネル共通のロゴや分析は 案件/<チャンネル>/_チャンネル共通/ に置く」
2. **プレビュー書き出しの部品**を置く: `premiere-template` スキルの `scripts/render_preview.py` を `/mnt/user-data/outputs/` にコピーし、
   device_commit_files で `<workspace>/system/scripts/pulseup_pro/render_preview.py` に書き込む（先に device_bash で `mkdir -p system/scripts/pulseup_pro`）
3. **音割れ防止**: `system/scripts/finish.py` に `alimiter` が無ければ、最後の書き出しの音声フィルタ `[mx]{ln},aresample=48000[out]` を
   `[mx]{ln},aresample=192000,alimiter=limit=0.79:attack=1:release=50:level=false,aresample=48000[out]` に置き換える（device_bash で python の read-modify-write。元は finish.py.bak に控える）
4. 終わったら「案件フォルダのテンプレートを用意しました（案件/_テンプレート）」と一言伝える

## 更新
`vk_status` の `update_available: true` のときは、`vk_setup` を呼ぶだけ（案件・BGM・修正履歴は残る）。
