"""応募文の下書きが、これまでの応募文と似すぎていないかを調べる。
使い方：python3 similarity.py 下書き.txt 過去の応募文1.txt 過去の応募文2.txt ...
0.6以上なら「似すぎ」。冒頭・質問への回答・改善提案を案件に合わせて書き直す。"""
import difflib
import sys

def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    draft = open(sys.argv[1], encoding="utf-8").read()
    scores = []
    for path in sys.argv[2:]:
        prev = open(path, encoding="utf-8").read()
        scores.append((round(difflib.SequenceMatcher(None, draft, prev).ratio(), 3), path))
    scores.sort(reverse=True)
    top = scores[0][0] if scores else 0
    print({"max_similarity": top, "too_similar": top >= 0.6, "top": scores[:3]})

if __name__ == "__main__":
    main()
