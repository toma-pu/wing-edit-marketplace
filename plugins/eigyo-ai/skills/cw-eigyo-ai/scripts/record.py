"""営業AIの応募記録（CSV）を追加・更新する。
  追加：python3 record.py add 記録.csv --job 12345678 --title "案件名" --genre ショート --price 2500 \
          --applicants 12 --slots 2 --age-h 3 --template A --hook チャンネル言及 --chars 420 \
          --sample "近いジャンル" --proposal テロップ --sent-hour 21
  結果：python3 record.py result 記録.csv --job 12345678 --result 返信あり [--memo "理由など"]
  今日：python3 record.py today 記録.csv   （今日の応募数・残り件数・次に送ってよい時刻。上限と間隔は同じフォルダの 営業AI_設定.json から読む）
  確認：python3 record.py has 記録.csv --job 12345678   （応募済みなら yes）
  未定：python3 record.py pending 記録.csv   （結果がまだの応募の一覧。結果の取り込み〈F〉に使う）
  採用数：python3 record.py hires 記録.csv
結果は 未定／返信あり／テスト依頼／採用／不採用／無反応。採用＞テスト依頼＞返信ありの順に、上の結果で上書きしない。"""
import argparse, csv, json, os, sys
from datetime import datetime, timedelta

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

def limits(path):
    """設定ファイルから1日の上限と間隔を読む（無ければ 20件・5分）。安全のため 20件・5分を超えない。"""
    cap, interval = 20, 5
    sp = os.path.join(os.path.dirname(os.path.abspath(path)), "営業AI_設定.json")
    if os.path.exists(sp):
        try:
            with open(sp, encoding="utf-8") as f:
                st = json.load(f)
            cap = int(st.get("daily_cap") or cap)
            interval = int(st.get("interval_min") or interval)
        except (ValueError, OSError):
            pass
    return max(1, min(20, cap)), max(5, interval)

def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["add", "result", "today", "has", "pending", "hires"])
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
    elif a.cmd == "has":
        print("yes" if any(r["案件ID"] == a.job for r in rows) else "no")
    elif a.cmd == "pending":
        out = []
        for r in rows:
            if r["結果"] == "未定":
                try:
                    days = (now - datetime.strptime(r["日時"], "%Y-%m-%d %H:%M")).days
                except ValueError:
                    days = None
                out.append({"案件ID": r["案件ID"], "案件名": r["案件名"], "応募日": r["日時"][:10], "経過日数": days})
        print(json.dumps(out, ensure_ascii=False))
    elif a.cmd == "hires":
        print(sum(1 for r in rows if r["結果"] == "採用"))
    else:
        cap, interval = limits(a.path)
        today = now.strftime("%Y-%m-%d")
        mine = [r for r in rows if r["日時"].startswith(today)]
        last = mine[-1]["日時"] if mine else None
        next_ok = None
        if last:
            t = datetime.strptime(last, "%Y-%m-%d %H:%M") + timedelta(minutes=interval)
            if t > now:
                next_ok = t.strftime("%H:%M")
        print(json.dumps({"today": len(mine), "daily_cap": cap, "remaining": max(0, cap - len(mine)),
                          "interval_min": interval, "last_sent": last, "next_ok_at": next_ok}, ensure_ascii=False))

if __name__ == "__main__":
    main()
