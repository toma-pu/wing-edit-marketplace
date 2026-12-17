"""営業AIの応募記録（CSV）を追加・更新する。
  追加：python3 record.py add 記録.csv --job 12345678 --title "案件名" --genre ショート --price 2500 \
          --applicants 12 --slots 2 --age-h 3 --template A --hook チャンネル言及 --chars 420 \
          --sample "近いジャンル" --proposal テロップ --sent-hour 21
  結果：python3 record.py result 記録.csv --job 12345678 --result 返信あり [--memo "理由など"]
  今日：python3 record.py today 記録.csv   （今日の応募数と最後の送信時刻）
結果は 未定／返信あり／テスト依頼／採用／不採用／無反応。採用＞テスト依頼＞返信ありの順に、上の結果で上書きしない。"""
import argparse, csv, os, sys
from datetime import datetime

COLS = ["日時", "案件ID", "案件名", "ジャンル", "1本単価", "応募数", "募集人数", "掲載からの時間h", "型", "冒頭の切り口",
        "文字数", "サンプル", "改善提案の観点", "送信時刻h", "結果", "結果日時", "メモ"]
RANK = {"未定": 0, "無反応": 1, "不採用": 1, "返信あり": 2, "テスト依頼": 3, "採用": 4}

def load(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

def save(path, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in COLS})

def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["add", "result", "today"])
    p.add_argument("path")
    for k in ["job", "title", "genre", "price", "applicants", "slots", "age-h", "template", "hook", "chars", "sample", "proposal", "sent-hour", "result", "memo"]:
        p.add_argument("--" + k, default="")
    a = p.parse_args()
    rows = load(a.path)
    now = datetime.now()
    if a.cmd == "add":
        if any(r["案件ID"] == a.job for r in rows):
            print("duplicate: この案件は応募済みです"); sys.exit(1)
        rows.append({"日時": now.strftime("%Y-%m-%d %H:%M"), "案件ID": a.job, "案件名": a.title, "ジャンル": a.genre, "1本単価": a.price,
                     "応募数": a.applicants, "募集人数": a.slots, "掲載からの時間h": a.age_h, "型": a.template, "冒頭の切り口": a.hook,
                     "文字数": a.chars, "サンプル": a.sample, "改善提案の観点": a.proposal, "送信時刻h": a.sent_hour or now.hour,
                     "結果": "未定", "結果日時": "", "メモ": a.memo})
        save(a.path, rows); print("ok")
    elif a.cmd == "result":
        if a.result not in RANK:
            print("結果は " + "／".join(RANK) + " のどれか"); sys.exit(1)
        for r in rows:
            if r["案件ID"] == a.job:
                if RANK[a.result] >= RANK.get(r["結果"], 0) or a.result == "不採用":
                    r["結果"] = a.result; r["結果日時"] = now.strftime("%Y-%m-%d %H:%M")
                if a.memo:
                    r["メモ"] = (r["メモ"] + " / " if r["メモ"] else "") + a.memo
                save(a.path, rows); print("ok"); return
        print("not found"); sys.exit(1)
    else:
        today = now.strftime("%Y-%m-%d")
        mine = [r for r in rows if r["日時"].startswith(today)]
        print({"today": len(mine), "remaining": max(0, 20 - len(mine)), "last_sent": mine[-1]["日時"] if mine else None})

if __name__ == "__main__":
    main()
