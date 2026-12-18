# 設定ファイル（営業AI_設定.json）

作業フォルダに置き、毎回最初に読む。作る・変えるのは `scripts/settings.py`（手で書き換えない）。

| 項目 | 意味 | 既定 |
| --- | --- | --- |
| level / level_name | レベル（levels.md） | 1 はじめて |
| cw_jobs_done / cw_rating | CWの受注実績・評価 | 0 / なし |
| daily_cap | 1日の応募上限。**20を超えられない** | レベルの既定 |
| interval_min | 応募の間隔（分）。**5未満にできない** | 5 |
| price_floor / price_band | 単価の下限・加点する帯 | レベルの既定 |
| prefer_beginner_ok / experienced_only | 未経験OKの加点・経験者のみの扱い | レベルの既定 |
| genres / avoid | 狙うジャンル・避けたい条件 | 空（プロフィールから） |
| continuous_first | 継続案件を優先 | true |
| tone / length / must_phrase | 文体（丁寧／標準）・字数（300／400／500）・必ず入れる一言 | 丁寧 / 400 / なし |
| price_rule | 契約金額：提示額／希望単価 | 提示額 |
| unanswerable | 答えられない質問がある案件：保留／その場で聞く | 保留 |
| send_mode | おまかせ（承認後は自動送信）／コピペ（送信は本人） | おまかせ |

## 使い方
- B-2 の方針は、この設定を既定として提案する。利用者が「いつもこれで」と言った変更は `settings.py set` で保存する。「今日だけ」の変更は保存しない
- 「設定を見せて」→ `show` の内容を表にして見せる。「設定を変えて」→ 変えたい項目を聞いて `set`
- 上限・間隔を超える変更を頼まれたら、規約上の理由（rules.md）を一言添えて、上限の値にとどめる
