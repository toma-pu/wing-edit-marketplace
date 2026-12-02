#!/usr/bin/env python3
"""プレビュー動画用のテロップ画像（1080x1920 透過PNG）を作る（クラウド側。Playwright を使う）。
Premiere 側の本物のテロップはプロジェクトの中にある。これは「完成動画」用の近似。
使い方: python3 telop_png.py <overlays.json> <out_dir>
overlays.json:
{ "y": 0.577, "size": 96,
  "items": [ {"name":"telop_00","text":"正直\\rほぼ無理だと\\r思います","style":"punch_red"}, ... ],
  "title": {"label":"質問！","band":"会社員のみなさん","main":"朝5分で\\r変わる?","accent_last_line":true} }
style: plain_white / yellow / punch_red / kira_yellow / serif_blue / serif_dark
"""
import sys, json, html, asyncio
from pathlib import Path
from playwright.async_api import async_playwright
STY = {
 'plain_white': ("'Noto Sans CJK JP'", "#ffffff", [("#0d1a3a", 16)], None),
 'yellow':      ("'Noto Sans CJK JP'", "#ffe14a", [("#0d1a3a", 16)], None),
 'punch_red':   ("'Noto Sans CJK JP'", "#ff3a2a", [("#ffffff", 10), ("#0d1a3a", 22)], None),
 'kira_yellow': ("'Noto Sans CJK JP'", "#ffd23a", [("#7a2e00", 14)], "0 0 18px rgba(255,230,120,.9)"),
 'serif_blue':  ("'Noto Serif CJK JP'", "#ffffff", [("#0b2a7a", 16)], "0 0 22px rgba(40,110,255,.85)"),
 'serif_dark':  ("'Noto Serif CJK JP'", "#ffffff", [("#1a1a1a", 14)], "0 0 16px rgba(0,0,0,.6)"),
}
def telop_html(text, style, y, size):
    fam, col, strokes, glow = STY[style]
    body = '<br>'.join(html.escape(x) for x in text.replace('​', '').split('\r'))
    layers = ''.join(f'<div class="l" style="-webkit-text-stroke:{w*2}px {c};color:{c}">{body}</div>' for c, w in reversed(strokes))
    layers += f'<div class="l" style="color:{col};{("text-shadow:"+glow) if glow else ""}">{body}</div>'
    return f'''<html><body style="margin:0;width:1080px;height:1920px;background:transparent">
<style>.l{{position:absolute;left:0;right:0;top:0;text-align:center;font-family:{fam};font-weight:900;font-size:{size}px;line-height:1.18;letter-spacing:.02em}}</style>
<div style="position:absolute;left:0;top:{int(y*1920)}px;width:1080px;transform:translateY(-50%);filter:drop-shadow(0 6px 8px rgba(0,0,0,.45))">
<div style="position:relative"><div class="l" style="position:relative;visibility:hidden">{body}</div>{layers}</div></div></body></html>'''
def title_html(t):
    lines = t['main'].split('\r')
    main = '<br>'.join((f'<span style="color:#ffe14a">{html.escape(x)}</span>' if (t.get('accent_last_line') and i == len(lines) - 1) else html.escape(x)) for i, x in enumerate(lines))
    return f'''<html><body style="margin:0;width:1080px;height:1920px;background:transparent;font-family:'Noto Sans CJK JP';font-weight:900">
<div style="position:absolute;left:0;width:1080px;top:{t.get('top', 930)}px;text-align:center"><div style="display:inline-block;position:relative">
<div style="position:absolute;left:-90px;top:-90px;transform:rotate(-10deg);font-size:76px;color:#ffe14a;-webkit-text-stroke:16px #0d1a3a;paint-order:stroke fill">{html.escape(t.get('label',''))}</div>
<div style="background:#e8241c;color:#fff;font-size:80px;padding:6px 34px 12px;box-shadow:0 8px 0 rgba(0,0,0,.35);border:5px solid #fff">{html.escape(t.get('band',''))}</div></div>
<div style="margin-top:22px;font-size:150px;line-height:1.12;color:#fff;-webkit-text-stroke:26px #0d1a3a;paint-order:stroke fill;font-style:italic;filter:drop-shadow(0 8px 6px rgba(0,0,0,.5))">{main}</div></div></body></html>'''
async def main(cfg, out):
    out.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page(viewport={'width': 1080, 'height': 1920})
        for it in cfg['items']:
            await pg.set_content(telop_html(it['text'], it.get('style', 'plain_white'), cfg.get('y', 0.577), cfg.get('size', 96)))
            await pg.screenshot(path=str(out / f"{it['name']}.png"), omit_background=True)
        if cfg.get('title'):
            await pg.set_content(title_html(cfg['title'])); await pg.screenshot(path=str(out / 'title.png'), omit_background=True)
        await b.close()
if __name__ == '__main__':
    asyncio.run(main(json.load(open(sys.argv[1])), Path(sys.argv[2]))); print('ok')
