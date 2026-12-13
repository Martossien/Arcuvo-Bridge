#!/usr/bin/env python3
"""1:1 printable PDF template of Open NVHS Bridge variants (outline + NVLink receptacle footprints).

Usage: make_template.py OUT.pdf FILE.epro2 [FILE.epro2 ...]
For each file: one page "top view" (connector side) and one page "seen from above
when installed" (mirror image). Every page carries calibration rulers.
"""
import json, math, sys, zipfile
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch, Polygon

MM = 0.0254  # mil -> mm
FP_SUFFIX = 'dce5c2b6c105b025'  # board-instance footprint of GPU0 (identical for GPU1)


def read(fn):
    z = zipfile.ZipFile(fn)
    txt = z.read([n for n in z.namelist() if n.endswith('.epru')][0]).decode()
    docs, cur = {}, None
    for l in txt.split('\n'):
        p = l.split('||', 1)
        try:
            h = json.loads(p[0])
        except Exception:
            continue
        b = None
        if len(p) > 1 and len(p[1]) > 1:
            try:
                b = json.loads(p[1][:-1])
            except Exception:
                b = None
        if h['type'] == 'DOCHEAD':
            cur = (b or {}).get('uuid'); docs[cur] = []; continue
        docs.setdefault(cur, []).append((h, b))
    pcb = next(v for k, v in docs.items() if any(h['type'] == 'VIA' for h, b in v))
    fp = next(v for k, v in docs.items() if k and k.endswith(FP_SUFFIX))
    title = json.loads(z.read('project2.json'))['title']
    return pcb, fp, title


def geometry(fn):
    pcb, fp, title = read(fn)
    outline = next(b['path'] for h, b in pcb if h['type'] == 'POLY' and b['layerId'] == 11)
    _, x, yt, w, hh, _, r = outline
    comps = [(b['x'], b['y']) for h, b in pcb if h['type'] == 'COMPONENT'
             and 'Receptacle' in b['attrs'].get('DeviceName', '')]
    comps.sort(key=lambda c: -c[1])
    pads = [b for h, b in fp if h['type'] == 'PAD']
    body = [b['path'] for h, b in fp if h['type'] == 'POLY' and b['layerId'] == 9]
    return dict(title=title, board=(x * MM, (yt - hh) * MM, w * MM, hh * MM, r * MM),
                comps=[(cx * MM, cy * MM) for cx, cy in comps], pads=pads, body=body)


def draw_page(pdf, g, mirror, name):
    W, H = 210.0, 297.0
    fig = plt.figure(figsize=(W / 25.4, H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis('off')
    bx, by, bw, bh, br = g['board']
    # place board: centre x of board at 75 mm, top of board 35 mm from top
    ox = 75 - (bx + bw / 2)
    oy = (H - 35) - (by + bh)
    sx = -1 if mirror else 1
    X = lambda x: 75 + sx * (x + ox - 75)
    Y = lambda y: y + oy

    def rect(x0, y0, w, h, **kw):  # data coords (mm, board frame)
        xa, xb = sorted((X(x0), X(x0 + w)))
        ax.add_patch(Rectangle((xa, Y(y0)), xb - xa, h, **kw))

    # board outline (rounded)
    xa, xb = sorted((X(bx), X(bx + bw)))
    ax.add_patch(FancyBboxPatch((xa + br, Y(by) + br), xb - xa - 2 * br, bh - 2 * br,
                                boxstyle='round,pad=%f' % br, fill=False, lw=0.6, ec='k'))
    for gi, (cx, cy) in enumerate(g['comps']):
        # body outlines (assembly layer)
        for p in g['body']:
            pts = [(p[i], p[i + 1]) for i in range(0, len(p), 1) if False]
            nums = [v for v in p if not isinstance(v, str)]
            pts = [(X(cx + nums[i] * MM), Y(cy + nums[i + 1] * MM)) for i in range(0, len(nums), 2)]
            ax.add_patch(Polygon(pts, closed=True, fill=False, lw=0.3, ls='--', ec='0.4'))
        for b in g['pads']:
            px, py = cx + b['centerX'] * MM, cy + b['centerY'] * MM
            if b['layerId'] == 1:   # signal pad 0.35 x 1.2 mm
                w, h = b['defaultPad']['width'] * MM, b['defaultPad']['height'] * MM
                rect(px - w / 2, py - h / 2, w, h, color='k', lw=0)
            else:
                hole = b['hole']
                if hole['holeType'] == 'ROUND':
                    d = hole['width'] * MM
                    ax.add_patch(Circle((X(px), Y(py)), d / 2, fill=False, lw=0.35,
                                        ec='tab:red' if not b['plated'] else 'tab:blue'))
                    ax.plot([X(px) - d / 2, X(px) + d / 2], [Y(py)] * 2, lw=0.2, c='0.3')
                    ax.plot([X(px)] * 2, [Y(py) - d / 2, Y(py) + d / 2], lw=0.2, c='0.3')
                else:  # vertical slot 1.1 x 2.45 mm
                    sw, sl = hole['height'] * MM, hole['width'] * MM
                    xa2, xb2 = sorted((X(px - sw / 2), X(px + sw / 2)))
                    ax.add_patch(FancyBboxPatch((xa2 + sw / 2 - 1e-3, Y(py - sl / 2) + sw / 2), 1e-3, sl - sw,
                                                boxstyle='round,pad=%f' % (sw / 2), fill=False, lw=0.35, ec='tab:blue'))
            if b.get('num') in ('A1', 'A62', 'B1', 'B62'):
                off = -1.4 if b['num'].startswith('A') else 1.0
                ax.text(X(px), Y(py) + off, b['num'], fontsize=4, ha='center', va='center')
        # origin cross + label
        ax.plot([X(cx) - 3, X(cx) + 3], [Y(cy)] * 2, lw=0.3, c='tab:green')
        ax.plot([X(cx)] * 2, [Y(cy) - 3, Y(cy) + 3], lw=0.3, c='tab:green')
        ax.text(max(X(bx), X(bx + bw)) + 3, Y(cy), 'GPU%d' % gi, fontsize=7, ha='left', va='center')
    # pitch dimension
    (c0x, c0y), (c1x, c1y) = g['comps']
    dx = X(bx + bw) + (14 if not mirror else -14) if not mirror else X(bx + bw) - 14
    dx = max(X(bx), X(bx + bw)) + 14
    ax.annotate('', xy=(dx, Y(c0y)), xytext=(dx, Y(c1y)), arrowprops=dict(arrowstyle='<->', lw=0.5))
    ax.text(dx + 1.5, (Y(c0y) + Y(c1y)) / 2, 'entraxe\n%.2f mm' % (c0y - c1y), fontsize=8, va='center')
    # board width dimension
    ax.annotate('', xy=(X(bx), Y(by) - 6), xytext=(X(bx + bw), Y(by) - 6), arrowprops=dict(arrowstyle='<->', lw=0.5))
    ax.text(75, Y(by) - 9, '%.2f mm' % bw, fontsize=7, ha='center')
    ax.annotate('', xy=(min(X(bx), X(bx + bw)) - 6, Y(by)), xytext=(min(X(bx), X(bx + bw)) - 6, Y(by + bh)),
                arrowprops=dict(arrowstyle='<->', lw=0.5))
    ax.text(min(X(bx), X(bx + bw)) - 8, Y(by + bh / 2), '%.2f mm' % bh, fontsize=7, ha='right', va='center', rotation=90)

    # header
    view = ('VUE MIROIR : le pont vu de dessus une fois monté sur les cartes (connecteurs dessous)'
            if mirror else 'VUE DE DESSUS côté connecteurs (comme pour poser les embases sur le PCB)')
    ax.text(10, H - 10, g['title'], fontsize=10, weight='bold')
    ax.text(10, H - 15, view, fontsize=7.5)
    ax.text(10, H - 19.5, 'IMPRIMER À 100 % / « taille réelle » — PAS « ajuster à la page ». '
            'Vérifier les règles ci-dessous au pied à coulisse avant toute mesure.', fontsize=7, color='tab:red')
    # rulers: horizontal 100 mm, vertical 150 mm, 50 mm square
    def hruler(x0, y0, L):
        ax.plot([x0, x0 + L], [y0, y0], lw=0.4, c='k')
        for i in range(L + 1):
            t = 3 if i % 10 == 0 else (2 if i % 5 == 0 else 1)
            ax.plot([x0 + i, x0 + i], [y0, y0 + t], lw=0.25, c='k')
            if i % 10 == 0: ax.text(x0 + i, y0 + 4, str(i), fontsize=5, ha='center')
    def vruler(x0, y0, L):
        ax.plot([x0, x0], [y0, y0 + L], lw=0.4, c='k')
        for i in range(L + 1):
            t = 3 if i % 10 == 0 else (2 if i % 5 == 0 else 1)
            ax.plot([x0, x0 + t], [y0 + i, y0 + i], lw=0.25, c='k')
            if i % 10 == 0: ax.text(x0 + 4, y0 + i, str(i), fontsize=5, va='center')
    hruler(10, 18, 100); ax.text(10, 12, 'règle 100 mm', fontsize=6)
    vruler(185, 40, 150); ax.text(183, 36, 'règle 150 mm', fontsize=6)
    ax.add_patch(Rectangle((125, 12), 50, 50, fill=False, lw=0.4))
    ax.text(150, 37, 'carré\n50 × 50 mm', fontsize=6, ha='center', va='center')
    # legend / key numbers
    p = g['pads']
    sig = [b for b in p if b['layerId'] == 1]
    ra = sorted(b['centerX'] for b in sig if b['centerY'] < 0)
    rows = sorted(set(round(b['centerY'], 3) for b in sig))
    unpl = [b for b in p if b['layerId'] != 1 and not b['plated']]
    txt = ['Contacts : 2 rangées × 62, pas %.2f mm, pastilles 0,35 × 1,20 mm (noir)' % ((ra[1] - ra[0]) * MM),
           'Écart entre rangées A et B : %.2f mm ; détrompeur entre A29 et A28 (saut %.2f mm)' % (
               (rows[-1] - rows[0]) * MM, max(b - a for a, b in zip(ra, ra[1:])) * MM),
           'Rouge : trous non métallisés Ø1,10 (centrage) — Bleu : trous / fentes métallisés (crochets, Ø1,20, 1,10 × 2,45)',
           'Pointillés : corps du connecteur (couche assemblage) — Croix verte : origine du composant',
           'Entraxe GPU0 ↔ GPU1 : %.2f mm  |  Carte : %.2f × %.2f mm' % (c0y - c1y, bw, bh)]
    for i, t in enumerate(txt):
        ax.text(10, 78 - i * 4.2, t, fontsize=6.3)
    pdf.savefig(fig); plt.close(fig)


def main():
    out = sys.argv[1]
    with PdfPages(out) as pdf:
        for fn in sys.argv[2:]:
            g = geometry(fn)
            for m in (False, True):
                draw_page(pdf, g, m, fn)
    print('wrote', out)


if __name__ == '__main__':
    main()
