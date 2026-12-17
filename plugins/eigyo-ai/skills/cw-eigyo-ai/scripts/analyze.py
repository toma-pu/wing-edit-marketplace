"""応募記録（CSV）から、どんな応募が返信・採用につながっているかを集計する。
使い方：python3 analyze.py 記録.csv
・結果が「未定」で7日以上たった応募は「無反応」として数える
・観点ごとに 返信率（返信あり以上）と採用率 を出し、件数が5件未満のグループは参考値として扱う
・最後に、次の応募で増やすべき条件（勝ちパターン）と避ける条件を出す"""
import csv, sys
from collections import defaultdict
from datetime import datetime, timedelta

POS = {"返信あり", "テスト依頼", "採用"}

def bucket_price(v):
    try: n = float(v)
    except ValueError: return "不明"
    return "〜999円" if n < 1000 else "1,000〜2,999円" if n < 3000 else "3,000〜5,999円" if n < 6000 else "6,000円〜"

def bucket_comp(a, s):
    try: x = float(a) / max(1.0, float(s or 1))
    except ValueError: return "不明"
    return "3未満" if x < 3 else "3〜6" if x < 6 else "6〜10" if x < 10 else "10以上"

def bucket_age(v):
    try: h = float(v)
    except ValueError: return "不明"
    return "6時間以内" if h <= 6 else "24時間以内" if h <= 24 else "3日以内" if h <= 72 else "3日超"

def bucket_hour(v):
    try: h = int(float(v))
    except ValueError: return "不明"
    return "朝(5-11時)" if 5 <= h < 12 else "昼(12-17時)" if h < 18 else "夜(18-23時)" if h < 24 else "深夜"

def bucket_chars(v):
    try: n = int(float(v))
    except ValueError: return "不明"
    return "〜349字" if n < 350 else "350〜499字" if n < 500 else "500字〜"

def main():
    rows = list(csv.DictReader(open(sys.argv[1], encoding="utf-8-sig")))
    now = datetime.now()
    for r in rows:
        if r.get("結果", "未定") == "未定":
            try:
                if now - datetime.strptime(r["日時"], "%Y-%m-%d %H:%M") >= timedelta(days=7): r["結果"] = "無反応"
            except ValueError: pass
    done = [r for r in rows if r.get("結果") != "未定"]
    total = len(done); pos = sum(r["結果"] in POS for r in done); win = sum(r["結果"] == "採用" for r in done)
    print(f"■ 全体：応募{len(rows)}件（結果が出た{total}件）　返信率 {pos/total:.0%}　採用率 {win/total:.0%}" if total else "■ まだ結果が出た応募がありません")
    if total < 10:
        print("※ 結果が出た応募が10件未満なので、傾向は参考程度です"); 
    dims = {
        "型": lambda r: r.get("型") or "不明", "ジャンル": lambda r: r.get("ジャンル") or "不明",
        "冒頭の切り口": lambda r: r.get("冒頭の切り口") or "不明", "改善提案の観点": lambda r: r.get("改善提案の観点") or "不明",
        "1本単価": lambda r: bucket_price(r.get("1本単価", "")), "競争（応募数÷募集人数）": lambda r: bucket_comp(r.get("応募数", ""), r.get("募集人数", "")),
        "掲載からの時間": lambda r: bucket_age(r.get("掲載からの時間h", "")), "送信時間帯": lambda r: bucket_hour(r.get("送信時刻h", "")),
        "文字数": lambda r: bucket_chars(r.get("文字数", "")),
    }
    base = pos / total if total else 0
    good, bad = [], []
    for name, f in dims.items():
        g = defaultdict(lambda: [0, 0, 0])
        for r in done:
            k = f(r); g[k][0] += 1; g[k][1] += r["結果"] in POS; g[k][2] += r["結果"] == "採用"
        print(f"\n■ {name}")
        for k, (n, p, w) in sorted(g.items(), key=lambda x: -x[1][1] / x[1][0]):
            mark = "" if n >= 5 else "（参考）"
            print(f"  {k}：{n}件　返信率 {p/n:.0%}　採用 {w}件{mark}")
            if n >= 5 and total >= 10:
                if p / n >= base + 0.1: good.append(f"{name}＝{k}（返信率 {p/n:.0%}・{n}件）")
                if p / n <= base - 0.1: bad.append(f"{name}＝{k}（返信率 {p/n:.0%}・{n}件）")
    print("\n■ 勝ちパターン（全体より返信率が10ポイント以上高い）")
    print("\n".join("  - " + x for x in good) or "  - まだ判断できる量がありません")
    print("■ 避けるパターン（全体より10ポイント以上低い）")
    print("\n".join("  - " + x for x in bad) or "  - まだ判断できる量がありません")

if __name__ == "__main__":
    main()
