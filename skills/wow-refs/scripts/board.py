#!/usr/bin/env python3
import argparse
import html
import json
import pathlib

p = argparse.ArgumentParser()
p.add_argument("result")
p.add_argument("out")
p.add_argument("--start", type=int, default=1)
a = p.parse_args()

raw = pathlib.Path(a.result).read_text().strip()
try:
    rows = json.loads(raw)
    rows = rows if isinstance(rows, list) else [rows]
except json.JSONDecodeError:
    rows = [json.loads(line) for line in raw.splitlines() if line.strip()]

lost = [i for i, r in enumerate(rows, 1) if not r.get("name")]
if lost:
    raise SystemExit(f"name 칸이 없는 줄: {lost}. SKILL.md 의 result.json 모양에 맞춰 주세요.")

esc = lambda v: html.escape(str(v or ""), quote=True)
link = lambda u, t: f'<a href="{esc(u)}">{esc(t)}</a>' if str(u or "").startswith("https://") else esc(t)

page = ['''<!doctype html><html><head><meta charset="utf-8"><style>*{box-sizing:border-box}
body{margin:0;font:12.5px/1.5 var(--font-sans);display:grid;grid-template-columns:repeat(3,1fr);gap:22px 14px;word-break:keep-all}
img,.none{width:100%;aspect-ratio:16/10;object-fit:cover;border-radius:8px;display:block;background:var(--muted)}
.none{display:grid;place-items:center;color:var(--muted-foreground)}h3{font-size:14px;margin:8px 0 0}a{color:inherit}p{margin:0 0 5px}
.m{color:var(--muted-foreground);font-size:12px}.idea{border-left:2px solid var(--success);padding-left:8px}
@media(max-width:560px){body{grid-template-columns:1fr}}</style></head><body>''']
for n, r in enumerate(rows, a.start):
    shot = r.get("shot")
    pic = f'<img src="{esc(shot)}" alt="{esc(r["name"])} 화면">' if shot and pathlib.Path(shot).is_file() else '<div class="none">캡처 없음</div>'
    hearts = link(r.get("post"), f'하트 {r["hearts"]}') if r.get("hearts") not in (None, "") else "하트 확인 안 됨"
    idea = f'<p class="idea">{esc(r["idea"])}</p>' if r.get("idea") else ""
    page.append(f'<div>{pic}<h3>{n}. {link(r.get("url"), r["name"])}</h3><p class="m">{hearts}, {esc(r.get("tried") or "써 봤는지 모름")}</p><p>{esc(r.get("wow") or r.get("what"))}</p>{idea}</div>')
page.append("</body></html>")
pathlib.Path(a.out).write_text("".join(page))
print(f"{len(rows)}개 → {a.out}")
