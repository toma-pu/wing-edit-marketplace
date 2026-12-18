"""営業AIの設定ファイル（営業AI_設定.json）を作る・読む・変える。レベルの判定もここで行う。
  作る：python3 settings.py init 営業AI_設定.json --jobs-done 0 --rating ""
  見る：python3 settings.py show 営業AI_設定.json
  変える：python3 settings.py set 営業AI_設定.json daily_cap=15 tone=標準 genres=ショート,切り抜き
  レベル：python3 settings.py level 営業AI_設定.json --jobs-done 12 --rating 4.9 [--hires 3]
         （CWの受注実績・評価と、応募記録の採用数からレベルを判定し、レベルの既定値を入れ直す。
           利用者が自分で変えた項目は残す）
安全のための上限（1日20件まで・5分以上あける）は、set でも超えられない。"""
import argparse, json, os, sys
from datetime import datetime

HARD_DAILY_CAP = 20      # CW規約の「大量送信」に当たらない範囲として、どの設定でも超えない
MIN_INTERVAL_MIN = 5     # 応募と応募の間隔の下限（分）

LEVELS = {
    1: {"name": "はじめて", "price_floor": 500, "price_band": [500, 3000], "daily_cap": 20,
        "prefer_beginner_ok": True, "experienced_only": "避ける"},
    2: {"name": "実績あり", "price_floor": 1500, "price_band": [1500, 6000], "daily_cap": 20,
        "prefer_beginner_ok": False, "experienced_only": "応募する"},
    3: {"name": "経験者", "price_floor": 3000, "price_band": [3000, 30000], "daily_cap": 15,
        "prefer_beginner_ok": False, "experienced_only": "優先"},
}
LEVEL_KEYS = ["price_floor", "price_band", "daily_cap", "prefer_beginner_ok", "experienced_only"]

DEFAULTS = {
    "version": 1,
    "level": 1,
    "level_name": "はじめて",
    "cw_jobs_done": 0,          # CWの受注実績（件）
    "cw_rating": None,          # CWの評価（5点満点）
    "daily_cap": 20,            # 1日の応募上限（20まで）
    "interval_min": 5,          # 応募の間隔（5分以上）
    "price_floor": 500,         # 1本単価の下限（円）
    "price_band": [500, 3000],  # 加点する1本単価の帯（円）
    "prefer_beginner_ok": True, # 「未経験OK」を加点するか
    "experienced_only": "避ける",  # 「経験者のみ」の扱い：避ける／応募する／優先
    "genres": [],               # 狙うジャンル（空ならプロフィールの得意ジャンル）
    "avoid": [],                # 避けたい案件の条件
    "continuous_first": True,   # 継続案件を優先するか
    "tone": "丁寧",              # 丁寧／標準
    "length": 400,              # 応募文の目安（字）：300／400／500
    "must_phrase": "",          # 必ず入れたい一言
    "price_rule": "提示額",      # 提示額／希望単価
    "unanswerable": "保留",      # 答えられない質問がある案件：保留／その場で聞く
    "send_mode": "おまかせ",      # おまかせ（承認後は自動送信）／コピペ（送信は本人）
    "custom": [],               # 利用者が自分で変えた項目（レベル変更で上書きしない）
    "updated": "",
}

def judge_level(jobs_done, rating, hires):
    r = rating if rating is not None else 0
    if jobs_done >= 30 and r >= 4.8:
        return 3
    if jobs_done >= 5 or hires >= 5:
        return 2
    return 1

def clamp(s):
    s["daily_cap"] = max(1, min(HARD_DAILY_CAP, int(s.get("daily_cap") or HARD_DAILY_CAP)))
    s["interval_min"] = max(MIN_INTERVAL_MIN, int(s.get("interval_min") or MIN_INTERVAL_MIN))
    return s

def load(path):
    s = dict(DEFAULTS)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            s.update(json.load(f))
    return clamp(s)

def save(path, s):
    s["updated"] = datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(clamp(s), f, ensure_ascii=False, indent=2)

def apply_level(s, lv):
    s["level"] = lv
    s["level_name"] = LEVELS[lv]["name"]
    for k in LEVEL_KEYS:
        if k not in s.get("custom", []):
            s[k] = LEVELS[lv][k]
    return s

def parse_value(key, v):
    cur = DEFAULTS.get(key)
    if isinstance(cur, bool):
        return v in ("1", "true", "True", "はい", "yes")
    if isinstance(cur, int) and not isinstance(cur, bool):
        return int(v)
    if isinstance(cur, list):
        if key == "price_band":
            a, b = v.split("-")
            return [int(a), int(b)]
        return [x for x in v.replace("、", ",").split(",") if x]
    if key == "cw_rating":
        return float(v) if v else None
    return v

def num(v, f=float):
    try:
        return f(v)
    except (TypeError, ValueError):
        return None

def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["init", "show", "set", "level"])
    p.add_argument("path")
    p.add_argument("pairs", nargs="*")
    p.add_argument("--jobs-done", default="0")
    p.add_argument("--rating", default="")
    p.add_argument("--hires", default="0")
    a = p.parse_args()

    if a.cmd == "init":
        if os.path.exists(a.path):
            print("exists: 設定ファイルはすでにあります（show で確認、set で変更）"); sys.exit(1)
        s = dict(DEFAULTS)
        s["cw_jobs_done"] = num(a.jobs_done, int) or 0
        s["cw_rating"] = num(a.rating)
        apply_level(s, judge_level(s["cw_jobs_done"], s["cw_rating"], num(a.hires, int) or 0))
        save(a.path, s)
        print(json.dumps(s, ensure_ascii=False, indent=2))
    elif a.cmd == "show":
        print(json.dumps(load(a.path), ensure_ascii=False, indent=2))
    elif a.cmd == "set":
        s = load(a.path)
        notes = []
        for pair in a.pairs:
            if "=" not in pair:
                print("形式は key=value"); sys.exit(1)
            k, v = pair.split("=", 1)
            if k not in DEFAULTS or k in ("version", "custom", "updated", "level_name"):
                print("unknown key: " + k); sys.exit(1)
            s[k] = parse_value(k, v)
            if k == "level":
                apply_level(s, max(1, min(3, s[k])))
            elif k in LEVEL_KEYS and k not in s["custom"]:
                s["custom"].append(k)
        before = (s["daily_cap"], s["interval_min"])
        clamp(s)
        if before != (s["daily_cap"], s["interval_min"]):
            notes.append(f"安全のため 1日{HARD_DAILY_CAP}件まで・{MIN_INTERVAL_MIN}分以上の間隔 に直しました")
        save(a.path, s)
        print(json.dumps(s, ensure_ascii=False, indent=2))
        for n in notes:
            print(n)
    else:
        s = load(a.path)
        s["cw_jobs_done"] = num(a.jobs_done, int) or 0
        if a.rating:
            s["cw_rating"] = num(a.rating)
        old = s["level"]
        new = judge_level(s["cw_jobs_done"], s["cw_rating"], num(a.hires, int) or 0)
        apply_level(s, new)
        save(a.path, s)
        print(json.dumps({"old_level": old, "new_level": new, "level_name": s["level_name"],
                          "price_floor": s["price_floor"], "price_band": s["price_band"],
                          "daily_cap": s["daily_cap"], "kept_custom": s["custom"]}, ensure_ascii=False))

if __name__ == "__main__":
    main()
