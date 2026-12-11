# 手順の詳細（premiere-template）

`<S>` = このスキルの scripts フォルダ。`<W>` = 作業フォルダの絶対パス（vk_status の workspace）。
案件 = `案件/<チャンネル>/<【回】タイトル>`（全体ルール 3）。

## 0. フォルダ
無ければ作る（device_bash の mkdir -p）:
`1_指示書/参考動画` `2_素材/撮影素材` `2_素材/参考プロジェクト` `3_完成/Premiere` `_作業`
撮影データ・参考プロジェクトが別の場所にあれば、そのフォルダへのアクセスを依頼して `2_素材/` にコピーする（元は消さない）。

## 1. 参考プロジェクトの分析
- .prproj をクラウドに持ってくる（device_stage_files。チャットに添付されていればそのまま）
- `python3 <S>/prproj_tool.py analyze <参考.prproj> <out>` → `prproj_analysis.md / .json`
- 読み取ること（カルテに書く）:
  - fps、本編の速度（例 1.2倍）、1カットの平均の長さ
  - トラックの役割: 本編(V1/A1)・ズーム用の調整レイヤー・差し込み写真・テロップ・タイトル・ロゴ・転換・ガイド（非表示）・効果音・BGM
  - テロップ枠ごとの書体・効果（ブラー等）・`resizable`（true=文字数を自由に変えられる / false=元の長さ以内に収める）
  - どのテロップに効果音が付いているか（時刻が同じもの）
  - BGM が動画ファイルの何番目の音声か（Media の StreamNumber。複数音声の録画ファイルに注意）
- 公開済みの動画が SNS にあれば、内蔵ブラウザで見た目（色・位置）も確認してカルテに足す

## 2. 文字起こしと話者
- `vk_run(script="system/scripts/prepare.py", args=["<チャンネル>/<案件>", "<撮影素材のパス>"])` → `_作業/<作業名>/audio.wav`
- audio.wav をクラウドへ（device_stage_files）
- `python3 <S>/transcribe_fw.py audio.wav fw.json "<話の分野のヒント>"`（数分）
- `python3 <S>/speakers.py audio.wav fw.json spk.json` → 発話ごとに 演者/他・同じ文のグループ・★推奨
- ★を基本に使うテイクを決める。台本と見比べ、言い間違いがあれば別の演者テイク。演者が言っていない文は使わない

## 3. 構成（edit.json → timeline.json）
- 例: `references/example_edit.json`
- takes: 使う順に `{"id", "src":[開始秒, 終了秒]}`（おおよそでよい。音量で前後を詰め、0.12秒以上の間で自動的にカットを分ける）
- telops: `{"take", "text"}`。テイクの途中から次のテロップにするときは `"from_src": 秒`（単語の時刻は fw.json の words を見る）
- テキストは `numerals.to_arabic()` を通す。改行は `\r`。1行9〜10文字、最大3行
- `python3 <S>/compose.py edit.json spk_db.npy timeline.json`（spk_db.npy は speakers.py が作る）
- fps は参考プロジェクトと同じにする。速度も同じ（例 1.2）

## 4. 割り当て（plan.json）
- 例: `references/example_make_plan.py`（参考の回 → 新しい回）。これをコピーして案件に合わせて書き換えるのが早い
- items の書き方は `prproj_tool.py` の先頭の説明を参照。考え方:
  - 本編カット → V1 のクリップを順に使う（リンクされた音声は自動で付いてくる）。演出つき（Lumetri 等）のクリップは、同じ演出をしたい場面に当てる
  - テロップ → 役割の近い枠を使う（普通の字幕 / 強調 / 明朝のしっとり系 など）。resizable=false の枠は元の文字数以内
  - 調整レイヤー（ズーム）→ 場面の区切りに合わせて区間を割り当てる
  - 効果音 → 元で付いていたテロップ枠の新しい開始時刻に置く（keep_length）
  - 転換 → shift で新しい区切りに合わせてずらす
  - ロゴ・ガイド → keep_tracks で全尺に伸ばす
  - 内容に合わない差し込み写真などは items に書かない（消える）
- media_swap: 参考の撮影データ名 → 新しい撮影データ名・長さ（フレーム）・タイムコード（ffprobe の timecode）
- relink_dir: 納品フォルダの `3_完成/Premiere/リンク素材` の**絶対パス**（このパソコンでの場所）

## 5. プロジェクト作成と素材の同梱
- `python3 <S>/prproj_tool.py apply <参考.prproj> plan.json "<出力>.prproj"` → 「参照切れ 0」を確認
- 端末側で `3_完成/Premiere/リンク素材/` に、参考のリンク素材（古い撮影データ以外）＋新しい撮影データをコピー（device_bash の cp。大きいファイルはクラウドを通さない）
- .prproj を `3_完成/Premiere/` に device_commit_files で置く
- `開き方.txt` を置く（トラックの中身・確認してほしい点・予備XMLの使い方）

## 6. 完成動画（プレビュー）
- overlays.json を書き `python3 <S>/telop_png.py overlays.json <png出力>`（style は枠の見た目に近いものを選ぶ）
- render_plan.json を書く（例の make_plan.py の後半）。パスは作業フォルダからの相対パス
- png と render_plan.json を端末へ commit → `vk_run(script="system/scripts/pulseup_pro/render_preview.py", args=["<render_plan.json>", "<案件>/3_完成/<タイトル>.mp4"])`
- `python3 <S>/fallback_xml.py render_plan.json timeline.json <W> <出力フォルダ> "<シーケンス名>"` → 予備_XML/ に置き、テロップ画像も 予備_XML/テロップ画像/ に置く

## 7. 検品
- 完成 mp4 から音声だけ書き出してクラウドで transcribe_fw.py → 台本と照合（言葉の欠け・重複・カメラマンの声が無いか）
- 静止画を6〜12枚つないで目で見る（テロップのはみ出し・顔へのかぶり・ロゴ）
- loudness（-14 LUFS 前後・True Peak 0 未満）

## うまくいかないとき
- 「このテロップ枠には長すぎます」: 文を短くする / resizable=true の枠に替える
- 「クリップが重なっています」: plan の時刻を見直す（効果音の重なりは自動で別トラックへ移す）
- Premiere で開けない: 予備XMLを使ってもらい、どのエラーが出たかを聞いて記録する

## 完成動画（プレビュー）の書体を .prproj に合わせる
analyze の「〔書体 …〕」を見て、テロップ画像（telop_png.py）は次の近い書体で作る。クラウドには Mac の書体（ヒラギノ等）が無いため、完全一致はしない → 開き方.txt に「最終の見た目は Premiere が正」と書く。
| .prproj の書体 | プレビューで使う書体 |
|---|---|
| HiraKakuStd-W7 / W8（ヒラギノ角ゴ 太） | Noto Sans CJK JP Black |
| HiraginoUDSansRStdN-W6 / HiraKaku W3〜W6 | Noto Sans CJK JP Bold / Medium |
| HiraMaruStdN-W8（ヒラギノ丸ゴ） | M PLUS Rounded 1c ExtraBold（無ければ Noto Sans CJK JP Black） |
| SourceHanSans-Heavy / Bold | Noto Sans CJK JP Black / Bold（同じ書体） |
| SourceHanSerif-Heavy / Bold、HiraMinPro（明朝） | Noto Serif CJK JP Black / Bold |

## よくある失敗（テスターの報告から）
- 「書き出した動画と Premiere が違う」→ 上の書体合わせをしていない／.prproj を捨てて画像 XML に差し替えた。.prproj を正にする
- 「MP4 しか出てこない」→ Premiere の書き出しを飛ばした・失敗を黙っていた。必ず 3_完成 を一覧で確認してから報告
- 「プロマネをくださいと言ったら、渡した参考プロジェクトが返ってきた」→ 参考プロジェクトは完成品ではない。3_完成/Premiere の新しい .prproj を案内する
- 「analyze でエラー」→ ネストしたシーケンス等のクリップは速度・開始点を不明として読み飛ばす（v1.3.0 で対応済み）
