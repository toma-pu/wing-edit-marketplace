#!/usr/bin/env python3
"""ルール2: 数字は半角のアラビア数字にそろえる（一本→1本、二つ→2つ、三万円→3万円）。
「一緒・一番・一生・一応・唯一・統一・一気」など、数を表さない言葉はそのまま。
使い方: from numerals import to_arabic ; to_arabic("仕事一本で") -> "仕事1本で"
"""
import re
D = {'〇': 0, '零': 0, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9}
U = {'十': 10, '百': 100, '千': 1000}
COUNTERS = ('本', 'つ', '個', '人', '回', '日', '年', '月', '件', '円', '台', '社', '倍', '割', '%', '％', '時間', '時', '分', '秒',
            'ヶ月', 'か月', 'カ月', '週間', '週', '歳', '位', '番目', '枚', '冊', '点', '名', '店', '万', '億', '軒', '駅', '品', '缶', '箱', 'キロ', 'km', 'kg', '種類', '通り', '度目', '年目', '日目', '代')
KEEP = ('一緒', '一番', '一生', '一応', '唯一', '統一', '一気', '一瞬', '一方', '一般', '一部', '一体', '一切', '一流', '一人前', '一度も', '一言', '一石', '一長一短', '一時的', '一段', '一斉', '一致', '一通り', '一歩', '一面', '万一', '一旦', '一時', '同一', '均一', '一律', '十分', '二度と', '三日坊主', '一本化', '一筋')
def _num(s):
    total, cur = 0, 0
    for ch in s:
        if ch in D: cur = cur * 10 + D[ch]
        elif ch in U: total += (cur or 1) * U[ch]; cur = 0
    return total + cur
PAT = re.compile('([〇零一二三四五六七八九十百千]+)(?=' + '|'.join(map(re.escape, sorted(COUNTERS, key=len, reverse=True))) + ')')
def to_arabic(text):
    protected = {}
    for i, w in enumerate(sorted(KEEP, key=len, reverse=True)):
        if w in text:
            key = f'{i}'; protected[key] = w; text = text.replace(w, key)
    text = PAT.sub(lambda m: str(_num(m.group(1))), text)
    for k, w in protected.items(): text = text.replace(k, w)
    return text
if __name__ == '__main__':
    for t in ['仕事一本で', 'あくまでも一つの手段', '三万円', '二十五日稼働', '一緒にやろう', '一番大事', '月四万円', '百八十円', '1日100個', '一本化する', '十分です']:
        print(t, '->', to_arabic(t))
