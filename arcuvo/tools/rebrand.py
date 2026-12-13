#!/usr/bin/env python3
"""Replace the Open NVHS Bridge bottom-silkscreen artwork/branding with Arcuvo text.

Usage: rebrand.py IN.epro2 OUT.epro2 VARIANT   (VARIANT e.g. "3S" or "4S")

Removes from the PCB document: every bottom-silkscreen FILL (halftone artwork and
QR code, 4335 dots) and the three branding STRINGs. Footprint designators are kept.
Adds bottom-silkscreen text (EasyEDA default vector font, >= 1.0 mm high, so above
the 0.8 mm required by the CERN-OHL-S product-marking notice):
    ARCUVO <VARIANT> / REV A
    Based on Open NVHS Bridge by XROSSLINK LABS
    github.com/xrosslink-labs/Open-NVHS-Bridge
    github.com/Martossien/Arcuvo-Bridge          (modified source location)
Also renames the project to "Arcuvo <VARIANT> Rev A".
"""
import json, os, random, shutil, sys, tempfile, zipfile

IN, OUT, VAR = sys.argv[1], sys.argv[2], sys.argv[3]
BOT_SILK = 4
rnd = random.Random(4242)

tmp = tempfile.mkdtemp()
with zipfile.ZipFile(IN) as z:
    z.extractall(tmp)
epru = [f for f in os.listdir(tmp) if f.endswith('.epru')][0]
lines = open(os.path.join(tmp, epru), encoding='utf-8').read().split('\n')
start = next(i for i, l in enumerate(lines) if '"docType":"PCB"' in l)
end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith('{"type":"DOCHEAD"')), len(lines))

maxticket = 0
for l in lines:
    if l.startswith('{"type"'):
        try:
            maxticket = max(maxticket, json.loads(l.split('||', 1)[0]).get('ticket', 0))
        except Exception:
            pass

keep, removed, tmpl, conns, outline = [], {'FILL': 0, 'STRING': 0}, None, [], None
for l in lines[start:end]:
    p = l.split('||', 1)
    try:
        h = json.loads(p[0])
        b = json.loads(p[1][:-1]) if len(p) > 1 and len(p[1]) > 1 else None
    except Exception:
        keep.append(l); continue
    if isinstance(b, dict) and b.get('layerId') == BOT_SILK and h['type'] in ('FILL', 'STRING'):
        removed[h['type']] += 1
        if h['type'] == 'STRING':
            tmpl = b
        continue
    if h['type'] == 'COMPONENT' and isinstance(b, dict) and 'Receptacle' in b['attrs'].get('DeviceName', ''):
        conns.append(b['y'])
    if h['type'] == 'POLY' and isinstance(b, dict) and b.get('layerId') == 11:
        outline = b['path']
    keep.append(l)
assert tmpl is not None and len(conns) == 2 and outline, 'unexpected PCB content'
mid = sum(conns) / 2.0           # mil, half-way between the two receptacles

# Bottom-layer text is mirrored by EasyEDA: anchored at x it extends towards -x in top view.
XR = 380.0                       # right end (top view), clear of the clock circuit at x>=460
rows = [  # (text, size mil, stroke mil, dy from mid)
    ('ARCUVO ' + VAR, 118.11, 9.0, 200),
    ('REV A', 47.24, 6.0, 120),
    ('Based on Open NVHS Bridge by XROSSLINK LABS', 39.37, 5.5, -20),
    ('github.com/xrosslink-labs/Open-NVHS-Bridge', 39.37, 5.5, -90),
    ('github.com/Martossien/Arcuvo-Bridge', 39.37, 5.5, -160),
]
new = []
for text, size, stroke, dy in rows:
    maxticket += 1
    b = dict(tmpl, x=XR, y=round(mid + dy, 4), text=text, fontFamily='default',
             fontSize=size, strokeWidth=stroke, mirror=False, angle=0)
    h = {'type': 'STRING', 'ticket': maxticket, 'id': '%016x' % rnd.getrandbits(64)}
    new.append(json.dumps(h, separators=(',', ':')) + '||' + json.dumps(b, separators=(',', ':'), ensure_ascii=False) + '|')

lines = lines[:start] + keep + new + lines[end:]
open(os.path.join(tmp, epru), 'w', encoding='utf-8').write('\n'.join(lines))
pj = json.load(open(os.path.join(tmp, 'project2.json')))
pj['title'] = 'Arcuvo %s Rev A' % VAR
pj['description'] = 'Derived from Open NVHS Bridge Rev2A by XROSSLINK LABS (CERN-OHL-S-2.0). https://github.com/Martossien/Arcuvo-Bridge'
json.dump(pj, open(os.path.join(tmp, 'project2.json'), 'w'), indent=2)
with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(tmp):
        for f in files:
            full = os.path.join(root, f)
            z.write(full, os.path.relpath(full, tmp))
shutil.rmtree(tmp)
print('removed', removed, '| added', len(new), 'strings around y=%.1f mil | wrote %s' % (mid, OUT))
