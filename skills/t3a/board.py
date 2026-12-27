#!/usr/bin/env python3
import html, json, os, subprocess, sys

CSS = '''*{box-sizing:border-box}body{margin:0;font-size:14px;line-height:1.55;word-break:keep-all;overflow-wrap:anywhere}
h2{font-size:18px;line-height:1.4;margin:0}h2+p{margin:2px 0 0;font-size:13px;color:var(--muted-foreground)}section+section{margin-top:44px;padding-top:28px;border-top:1px solid var(--border)}
.scene{margin-top:24px}h3{font-size:14px;margin:0 0 8px}.grid{position:relative;display:grid;grid-template-columns:184px minmax(0,1fr);gap:36px}
.note{position:relative;padding-left:24px;margin-bottom:14px}.note q{quotes:none;display:block;font-size:12.5px;color:var(--muted-foreground)}.note p{margin:3px 0 0;font-size:13px;font-weight:600}
em{font-style:normal;font-size:11px;font-weight:700;line-height:17px;width:17px;height:17px;border-radius:50%;text-align:center;display:block;position:absolute;color:var(--background);background:var(--c)}.note em{left:0;top:1px}
.removed{--c:var(--destructive)}.now{--c:var(--success)}.pending{--c:var(--warning)}
figure{margin:0 0 12px}figcaption{font-size:12px;color:var(--muted-foreground);margin-bottom:4px}.shot{position:relative;border-radius:6px;box-shadow:0 0 0 1px var(--border)}.shot img{display:block;width:100%;border-radius:6px}
.box{position:absolute;border:2px solid var(--c);border-radius:5px;background:color-mix(in srgb,var(--c) 10%,transparent)}.box em{right:-8px;top:-9px}.box.low em{top:auto;bottom:-13px}
svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible}path{fill:none;stroke-width:1.5}
ul{padding-left:18px;margin:10px 0 0}li+li{margin-top:4px}
@media(max-width:560px){.grid{grid-template-columns:minmax(0,1fr);gap:8px}svg{display:none}}'''

JS = '''function draw(){document.querySelectorAll('.grid').forEach(g=>{g.querySelector('svg')?.remove();const R=g.getBoundingClientRect(),ns=[...g.querySelectorAll('.note')],of=n=>[...g.querySelectorAll('.box[data-n="'+n.dataset.n+'"]')];ns.forEach(n=>n.style.marginTop='0');if(innerWidth<=560)return;
ns.forEach(n=>{const b=of(n)[0];if(b)n.style.marginTop=Math.max(0,b.getBoundingClientRect().top-n.getBoundingClientRect().top)+'px'});
const s=document.createElementNS('http://www.w3.org/2000/svg','svg');ns.forEach(n=>{const a=n.getBoundingClientRect();of(n).forEach(b=>{const r=b.getBoundingClientRect(),x1=a.right-R.left+4,y1=a.top-R.top+10,x2=r.left-R.left,y2=r.top-R.top+Math.min(r.height/2,24),p=document.createElementNS(s.namespaceURI,'path');p.setAttribute('d',`M${x1} ${y1}C${x1+20} ${y1} ${x2-20} ${y2} ${x2} ${y2}`);p.style.stroke=getComputedStyle(b).getPropertyValue('--c');s.append(p)})});g.append(s)})}
addEventListener('load',draw);addEventListener('resize',draw);draw()'''

KINDS = ('removed', 'now', 'pending')
esc = html.escape


def fail(message):
    sys.exit(f'board.py: {message}')


def shot(s, base, out, i):
    src = os.path.join(base, os.path.expanduser(s['src']))
    if not os.path.isfile(src):
        fail(f'캡처가 없음: {src}')
    x, y, w, h = s['crop']
    size = subprocess.run(['sips', '-g', 'pixelWidth', '-g', 'pixelHeight', src], check=True, capture_output=True, text=True).stdout.split()
    W, H = int(size[-3]), int(size[-1])
    if min(x, y) < 0 or min(w, h) <= 0 or x + w > W or y + h > H:
        fail(f'crop {s["crop"]} 이 캡처 {W}x{H} 밖: {src}')
    target = f'{os.path.splitext(out)[0]}-crop{i}.png'
    subprocess.run(['sips', '-c', str(h), str(w), '--cropOffset', str(y), str(x), src, '-o', target], check=True, capture_output=True)
    boxes = ''
    for b in s.get('boxes', []):
        x1, y1, x2, y2 = b['at']
        if b['kind'] not in KINDS:
            fail(f'kind 는 {KINDS} 중 하나: {b["kind"]}')
        if not (x <= x1 < x2 <= x + w and y <= y1 < y2 <= y + h):
            fail(f'칸 {b["at"]} 이 crop {s["crop"]} 밖: {src}')
        low = ' low' if b.get('low') else ''
        boxes += (f'<i class="box {b["kind"]}{low}" data-n="{b["n"]}" style="left:{(x1-x)/w*100:.2f}%;top:{(y1-y)/h*100:.2f}%;'
                  f'width:{(x2-x1)/w*100:.2f}%;height:{(y2-y1)/h*100:.2f}%"><em>{b["n"]}</em></i>')
    caption = f'<figcaption>{esc(s["caption"])}</figcaption>' if s.get('caption') else ''
    return f'<figure>{caption}<div class="shot"><img src="{esc(target)}" alt="{esc(s.get("caption", ""))}">{boxes}</div></figure>'


def main():
    if len(sys.argv) != 3:
        fail('사용법: board.py <spec.json> <out.html>')
    spec_path, out = map(os.path.abspath, sys.argv[1:])
    with open(spec_path, encoding='utf-8') as f:
        spec = json.load(f)
    base, i, body = os.path.dirname(spec_path), 0, ''
    for section in spec['sections']:
        body += f'<section><h2>{esc(section["title"])}</h2>'
        if section.get('sub'):
            body += f'<p>{esc(section["sub"])}</p>'
        for scene in section.get('scenes', []):
            targets = {b['n'] for s in scene['shots'] for b in s.get('boxes', [])}
            numbers = {n['n'] for n in scene['notes']}
            if targets != numbers:
                fail(f'「{scene["title"]}」 설명 번호 {sorted(numbers)} 와 칸 번호 {sorted(targets)} 가 다름')
            notes = ''.join(
                f'<div class="note {n["kind"]}" data-n="{n["n"]}"><em>{n["n"]}</em><q>{esc(n["ask"])}</q><p>{esc(n["result"])}</p></div>'
                for n in scene['notes'])
            shots = ''
            for s in scene['shots']:
                i += 1
                shots += shot(s, base, out, i)
            body += f'<div class="scene"><h3>{esc(scene["title"])}</h3><div class="grid"><div class="notes">{notes}</div><div class="shots">{shots}</div></div></div>'
        if section.get('list'):
            body += '<ul>' + ''.join(f'<li>{esc(t)}</li>' for t in section['list']) + '</ul>'
        body += '</section>'
    with open(out, 'w', encoding='utf-8') as f:
        f.write(f'<!doctype html><html lang="ko"><meta charset="utf-8"><style>{CSS}</style>{body}<script>{JS}</script></html>')
    print(out)


main()
