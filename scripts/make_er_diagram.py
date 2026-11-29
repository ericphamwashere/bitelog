"""Render an ER / schema diagram (PNG) straight from the live database.

Columns, primary keys, foreign keys, UNIQUE and CHECK constraints are all read
from PostgreSQL's catalogs, so the picture always matches the real schema.
Only the box positions are fixed below.

    python scripts/make_er_diagram.py [--out docs/er_diagram.png]
"""

import argparse
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import psycopg  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

from bitelog.db import conninfo_from_env  # noqa: E402

# x, y of each table box (px). Layout only, no schema facts here.
LAYOUT = {
    "users": (40, 40), "follow": (40, 480),
    "reviews": (450, 40), "saved_restaurant": (450, 480),
    "restaurants": (860, 150),
    "dishes": (1270, 40), "restaurant_cuisine": (1270, 360), "cuisines": (1270, 560),
}

TYPE_SHORT = {
    "integer": "INT", "smallint": "SMALLINT", "text": "TEXT", "date": "DATE", "numeric": "NUMERIC",
    "timestamp without time zone": "TIMESTAMP", "character varying": "VARCHAR", "character": "CHAR",
}


def read_schema(conninfo):
    with psycopg.connect(conninfo) as conn:
        cols = conn.execute("""
            SELECT c.table_name, c.column_name, c.data_type, c.character_maximum_length,
                   c.numeric_precision, c.numeric_scale, c.is_nullable, c.column_default
            FROM information_schema.columns c
            WHERE c.table_schema = 'public' ORDER BY c.table_name, c.ordinal_position""").fetchall()
        cons = conn.execute("""
            SELECT con.conrelid::regclass::text, con.contype,
                   ARRAY(SELECT a.attname FROM unnest(con.conkey) k
                         JOIN pg_attribute a ON a.attrelid = con.conrelid AND a.attnum = k),
                   con.confrelid::regclass::text, pg_get_constraintdef(con.oid)
            FROM pg_constraint con
            WHERE con.connamespace = 'public'::regnamespace""").fetchall()
    tables = {}
    for t, name, dtype, length, prec, scale, nullable, default in cols:
        typ = TYPE_SHORT.get(dtype, dtype.upper())
        if default and default.startswith("nextval("):
            typ = "SERIAL"
        elif length:
            typ += f"({length})"
        elif dtype == "numeric" and prec:
            typ += f"({prec},{scale})"
        tables.setdefault(t, {"cols": [], "checks": []})["cols"].append(
            {"name": name, "type": typ, "null": nullable == "YES", "tags": []})
    fks = []
    for t, kind, keycols, ref, definition in cons:
        cols_by_name = {c["name"]: c for c in tables[t]["cols"]}
        if kind == "p":
            for k in keycols:
                cols_by_name[k]["tags"].append("PK")
        elif kind == "f":
            for k in keycols:
                cols_by_name[k]["tags"].append("FK")
            fks.append({"from": t, "to": ref, "col": keycols[0]})
        elif kind == "u":
            if len(keycols) == 1:
                cols_by_name[keycols[0]]["tags"].append("UQ")
            else:
                tables[t]["checks"].append("UNIQUE (" + ", ".join(keycols) + ")")
        elif kind == "c":
            tables[t]["checks"].append(definition.replace("((", "(").replace("))", ")")
                                       .replace("(0)::numeric", "0"))
    return tables, fks


def render_html(tables, fks):
    boxes = []
    for t, (x, y) in LAYOUT.items():
        info = tables[t]
        rows = "".join(
            f'<tr><td class="k">{"&nbsp;".join(c["tags"])}</td>'
            f'<td class="{"pk" if "PK" in c["tags"] else ""}">{html.escape(c["name"])}</td>'
            f'<td class="ty">{html.escape(c["type"])}{"" if c["null"] else " NN"}</td></tr>'
            for c in info["cols"])
        checks = "".join(f'<div class="chk">{html.escape(ch)}</div>' for ch in sorted(set(info["checks"])))
        boxes.append(f'<div class="box" id="t-{t}" style="left:{x}px;top:{y}px">'
                      f'<div class="h">{t}</div><table>{rows}</table>{checks}</div>')
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;font-family:Arial,Helvetica,sans-serif;background:#fff;color:#111}}
#c{{position:relative;width:1610px;height:740px}}
.box{{position:absolute;width:300px;border:1.5px solid #222;background:#fff;z-index:2}}
.h{{background:#e9e9e9;border-bottom:1.5px solid #222;font-weight:bold;font-size:17px;padding:6px 10px}}
table{{border-collapse:collapse;width:100%;font-size:14px}}
td{{padding:3px 8px;border-top:1px solid #ddd;white-space:nowrap}}
td.k{{width:44px;font-size:11px;font-weight:bold;color:#444}}
td.pk{{font-weight:bold;text-decoration:underline}}
td.ty{{color:#555;font-size:12px;text-align:right}}
.chk{{font-size:11.5px;color:#333;padding:4px 8px;border-top:1px dashed #999;background:#fafafa}}
svg{{position:absolute;left:0;top:0;z-index:1}}
.lbl{{font:bold 15px Arial;fill:#111}}
.legend{{position:absolute;left:450px;top:700px;font-size:13px;color:#333}}
</style></head><body><div id="c">{''.join(boxes)}
<svg id="s" width="1610" height="740"></svg>
<div class="legend">PK = primary key &nbsp;·&nbsp; FK = foreign key (all ON DELETE CASCADE) &nbsp;·&nbsp; UQ = unique &nbsp;·&nbsp; NN = NOT NULL &nbsp;·&nbsp; 1 — N = one-to-many</div>
</div><script>
const fks = {json.dumps(fks)};
const s = document.getElementById('s'), NS = 'http://www.w3.org/2000/svg';
function r(t) {{ const e = document.getElementById('t-' + t); return {{x:e.offsetLeft,y:e.offsetTop,w:e.offsetWidth,h:e.offsetHeight}}; }}
function add(tag, attrs, text) {{ const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text) e.textContent = text; s.appendChild(e); }}
const seen = {{}};
for (const fk of fks) {{
  const a = r(fk.from), b = r(fk.to);
  const key = [fk.from, fk.to].join(); const n = seen[key] = (seen[key] || 0) + 1;
  let p, q;
  if (Math.abs((a.x + a.w/2) - (b.x + b.w/2)) < 50) {{          // stacked vertically
    const off = (n - 1) * 120 - (fks.filter(f => f.from==fk.from && f.to==fk.to).length - 1) * 60;
    const cx = a.x + a.w/2 + off;
    if (a.y > b.y) {{ p = [cx, a.y]; q = [cx, b.y + b.h]; }} else {{ p = [cx, a.y + a.h]; q = [cx, b.y]; }}
  }} else {{
    const ay = a.y + Math.min(a.h - 20, 40 + 20 * n), by = b.y + Math.min(b.h - 20, b.h / 2);
    if (a.x < b.x) {{ p = [a.x + a.w, ay]; q = [b.x, by]; }} else {{ p = [a.x, ay]; q = [b.x + b.w, by]; }}
  }}
  add('line', {{x1:p[0], y1:p[1], x2:q[0], y2:q[1], stroke:'#222', 'stroke-width':1.6}});
  const lab = (pt, other, t) => {{ const dx = other[0]-pt[0], dy = other[1]-pt[1], L = Math.hypot(dx,dy);
      add('text', {{x: pt[0] + dx/L*16 + (Math.abs(dy) > Math.abs(dx) ? 8 : -4), y: pt[1] + dy/L*16 + (Math.abs(dy) > Math.abs(dx) ? 5 : -6), class:'lbl'}}, t); }};
  lab(p, q, 'N'); lab(q, p, '1');
  if (fks.filter(f => f.from==fk.from && f.to==fk.to).length > 1) {{  // label only parallel edges
    const mx = (p[0]+q[0])/2, my = (p[1]+q[1])/2;
    add('text', {{x: mx + 6, y: my, style:'font:12px Arial;fill:#555'}}, fk.col);
  }}
}}
</script></body></html>"""


def main():
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/er_diagram.png")
    ap.add_argument("--channel", default="msedge")
    args = ap.parse_args()
    tables, fks = read_schema(conninfo_from_env())
    missing = set(tables) ^ set(LAYOUT)
    if missing:
        raise SystemExit(f"Layout and database tables differ: {missing}")
    page_html = render_html(tables, fks)
    Path(args.out).with_suffix(".html").write_text(page_html, encoding="utf-8")
    with sync_playwright() as p:
        browser = p.chromium.launch(channel=args.channel)
        page = browser.new_page(viewport={"width": 1610, "height": 740}, device_scale_factor=2)
        page.set_content(page_html)
        page.locator("#c").screenshot(path=args.out)
        browser.close()
    print(f"Wrote {args.out}: {len(tables)} tables, {len(fks)} foreign keys")


if __name__ == "__main__":
    main()
