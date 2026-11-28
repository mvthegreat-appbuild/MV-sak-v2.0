import json, re, sys, datetime
from playwright.sync_api import sync_playwright

URL = "https://groww.in/stocks/mtf/list"
JS = r"""() => [...document.querySelectorAll('table tbody tr')].map(tr => {
  const a = tr.querySelector('a[href*="/stocks/"]'); if (!a) return null;
  const cells = [...tr.querySelectorAll('td')].map(c => c.innerText.trim());
  const img = tr.querySelector('img'); const m = img && img.src.match(/logos2\/([A-Z0-9&-]+)\.(webp|png)/);
  return {name: a.innerText.split('\n')[0].trim(), sym: m ? m[1] : '',
    req: (cells.find(c => /^\d+(\.\d+)?%$/.test(c)) || '').replace('%',''),
    price: (cells.find(c => /^₹[\d,]+(\.\d+)?$/.test(c)) || '').replace(/[₹,]/g,'')};
}).filter(Boolean)"""

rows = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1400, "height": 900})
    pg.goto(URL, wait_until="networkidle")
    stable = 0
    while stable < 6:
        before = len(rows)
        for r in pg.evaluate(JS):
            if r["req"] and float(r["req"]) > 0:
                rows[r["name"]] = r
        btn = pg.query_selector("text=/load more|show more/i")
        if btn: btn.click()
        pg.mouse.wheel(0, 4000); pg.wait_for_timeout(900)
        stable = stable + 1 if len(rows) == before else 0
    b.close()

if len(rows) < 200:
    sys.exit(f"Only {len(rows)} rows scraped - keeping old file")
out = {"updated": datetime.date.today().isoformat(),
       "stocks": [[r["sym"], r["name"], float(r["req"]), float(r["price"] or 0)] for r in rows.values()]}
json.dump(out, open("mtf-data.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("saved", len(rows))
