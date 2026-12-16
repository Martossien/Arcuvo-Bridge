# Arcuvo 3S / 4S — wide-spacing GPU bridge (Rev A)

Arcuvo is a 3-slot and 4-slot derivative of **Open NVHS Bridge Rev 2A** by XROSSLINK LABS
(2-slot, A100 PCIe). It exists because 3- and 4-slot bridges for GA102 cards (RTX 3090,
RTX A5000/A6000) are expensive and no longer made, while many multi-GPU rigs need that spacing.

> **Status: first prototype ordered (Dec 2026, 4S: 5 PCBs, 3 assembled), not yet tested.**
> Everything below is design-file verification only. Build it at your own risk (CERN-OHL-S-2.0 §6).

## Differences from the original

| | Open NVHS Bridge Rev 2A | Arcuvo 3S Rev A | Arcuvo 4S Rev A |
|---|---|---|---|
| Connector pitch | 40.64 mm (2 slots) | **60.96 mm** (3 slots) | **81.28 mm** (4 slots) |
| Board | 49.33 × 48.09 mm | 49.33 × 68.41 mm | 49.33 × 88.73 mm |
| Length added per trace | — | +20.62 mm | +41.25 mm |
| Bottom silkscreen | halftone artwork, QR code, branding | plain text: name, revision, licence notice, source locations | same |
| Target | A100 @ 50 Gb/s (simulated) | GA102 @ 28.125 Gb/s (not simulated) | GA102 @ 28.125 Gb/s (not simulated) |

Unchanged: stackup (6 layers, 1.2 mm, JLC06121H-3313), 85 Ω pairs (w 0.1782 mm / s 0.200 mm),
TX on L1 / RX on L6, via-in-pad breakouts, connector footprints, clock circuit. BOM unchanged except
Y1: the out-of-stock Epson SG3225VEN is replaced in the JLC BOM by the pin-compatible
SiTime SiT9121AI-2B1-33E156.250000 (LCSC C832635), see `fab/ORDERING.md`.

## How the board was stretched

`tools/stretch_bridge.py` edits the EasyEDA Pro project directly (the `.epro2` is a zip of
JSON-lines records):

* The board is cut on the zig-zag apex line at y = −1210.4 mil (below the clock circuit).
  Everything below moves down by 800 mil (3S) or 1600 mil (4S).
* Each of the 64 lane traces gets one (3S) or two (4S) extra zig-zag periods: two 400 mil legs
  at the original 10° angle, built from translated copies of that trace's own apex arcs.
  The translation is identical for all 64 traces (to 0.0002 mil), so pair coupling,
  arc radii and intra-pair balance are kept.
* GND stitching vias follow the zig-zag (mirrored/translated from the original via field);
  straight via columns are refilled at the original pitch (≥ 21 mil centre spacing).
* REFCLK_1 lines are lengthened; outline, inner planes, keep-outs, GPU1 and silkscreen move.

`tools/rebrand.py` then removes the bottom artwork and the original branding (not covered by
the licence, see `../TRADEMARKS.md`) and adds the required product marking.

## Verification done

| Check | Result |
|---|---|
| Lane continuity (64 traces) | all continuous |
| Intra-pair length difference | 0 added (both legs of every pair gain the same length) |
| Minimum clearances (trace–trace / via–trace / via–via centre) | 4.90 / 8.95 / 20.08 mil — identical to the original |
| EasyEDA Pro 4.1.128 format validator | no new finding vs. the original project |
| EasyEDA Pro DRC after rebuilding all pours (61 regions) | **passed, 0 violations, 0 failed rules** — same as the original |
| Exported Gerbers vs. original | same layers and drill sizes; via count as expected; only GPU1 moved in pick-and-place (−20.32 / −40.64 mm) |
| Mechanical | 1:1 printed template (`docs/`) laid against official 3- and 4-slot bridges: matches by eye (no precision measurement yet) |

**Not done:** signal-integrity simulation of the longer channel, fabrication, electrical test.
Rough estimate (not simulated): the added microstrip costs about 1 dB (3S) and 2–2.5 dB (4S)
at 14 GHz. The original simulation reports 9.3–11 dB COM at 28.125 Gb/s, so GA102 should keep
a comfortable margin; at 50 Gb/s (A100) the 4S variant would be marginal.

## Known issues (Rev A)

**Wider ground-via spacing at the stretch seams.** In the zig-zag area, the GND stitching vias are
0.57 mm apart along each column on the original board. Where `tools/stretch_bridge.py` joins the
added sections, 19 columns have one gap of 0.96 mm:

| Variant | Seams, distance from the GPU0 board edge |
|---|---|
| 3S | 35.3 mm |
| 4S | 35.3 mm and 55.6 mm |

The lane traces are continuous there and DRC passes. The effect is expected to be negligible at
28.125 Gb/s (14 GHz Nyquist): a simple half-wave estimate puts the resonance of a 0.96 mm gap
near 75 GHz. This has not been simulated. The first prototype (4S) was ordered with these gaps.

Planned for Rev B: even out the via spacing at the seams.

## Files

| Path | Content |
|---|---|
| `hardware/Arcuvo-3S_RevA.epro2`, `hardware/Arcuvo-4S_RevA.epro2` | EasyEDA Pro projects |
| `fab/3S/`, `fab/4S/` | Gerbers, BOM, pick-and-place, STEP (exported by EasyEDA Pro 4.1.128) |
| `fab/*/JLC_*_noGPU.csv` | JLC assembly BOM/CPL without the two NVLink receptacles |
| `fab/*/Arcuvo-*_impedance.xlsx`, `*_impedance_position.jpg` | JLC impedance-control template, filled, and the picture of the controlled pairs |
| `fab/ORDERING.md` | JLCPCB options, parts, placement fixes and cost of the first prototype order |
| `docs/Arcuvo_template_1-1_2S-3S-4S.pdf` | 1:1 A4 template (top view and as-installed mirror view) |
| `docs/*.png` | routing overview, zig-zag seam, bottom silkscreen render |
| `tools/` | stretch, rebrand, Y1 part swap, impedance files, geometry checks, template, Gerber viewer, EasyEDA Pro CLI pipeline |

## Building

1. Read `../fab/FABRICATION.md` — the stackup, VIPPO vias, OSP finish and CAM checks apply unchanged.
2. Order the PCB with assembly of the standard parts using `JLC_BOM_*_noGPU.csv` / `JLC_CPL_*_noGPU.csv`.
   Follow `fab/ORDERING.md`: Standard PCBA, bottom side only, and **rotate U1 and Y1 by 180° in
   JLC's placement viewer** if their pin-1 markers are opposite the silkscreen dots (they were on
   the first order). Attach `Arcuvo-*_impedance.xlsx` and `*_impedance_position.jpg` when you
   select impedance control: JLC asks for them before production. About $197 for 5 PCBs with 3 assembled, shipped to France, VAT included.
3. Fit the two receptacles yourself. They are not sold separately; the prototype plan uses
   receptacles recovered from NVIDIA 1-slot bridges (124 contacts, 0.60 mm pitch, 34 + 28 split).
4. Dry-fit on the cards before powering. Test with `nvidia-smi nvlink -s` / `-e` and a P2P bandwidth test.

## Reproducing

```sh
python3 tools/stretch_bridge.py ../hardware/Open-NVHS-Bridge-2S2W_Rev2A.epro2 stretched-4S.epro2 2   # 1 = 3S, 2 = 4S
python3 tools/rebrand.py stretched-4S.epro2 rebranded-4S.epro2 4S
python3 tools/swap_y1.py rebranded-4S.epro2 Arcuvo-4S_RevA.epro2          # Y1 -> SiT9121 (C832635)
python3 tools/check_bridge.py ../hardware/Open-NVHS-Bridge-2S2W_Rev2A.epro2 Arcuvo-4S_RevA.epro2      # needs shapely
python3 tools/impedance_files.py Arcuvo-4S_RevA.epro2 Required_impedance_control.xlsx Arcuvo-4S_impedance   # JLC template, needs Pillow
# with EasyEDA Pro desktop running (offline mode), any session id for the import call:
tools/eda_pipeline.sh <session> $PWD/Arcuvo-4S_RevA.epro2 $PWD/projects $PWD/fab_4S Arcuvo-4S_RevA
```

## Licence and trademarks

Hardware: CERN-OHL-S-2.0 (see `../LICENSE`), documentation and images: CC-BY-4.0. Arcuvo is a
modified version of Open NVHS Bridge by XROSSLINK LABS; its source location is
github.com/Martossien/Arcuvo-Bridge. Every board carries the required marking.

Not affiliated with or endorsed by NVIDIA or XROSSLINK LABS. NVIDIA, NVLink, A100 and GeForce RTX
are trademarks of NVIDIA Corporation; "Open NVHS Bridge" and the XrossLink Labs name are used
here only to state where this design comes from.

---

### Résumé en français

Arcuvo est une version 3 slots et 4 slots du pont Open NVHS Bridge (2 slots, A100), étirée par
script pour les cartes GA102 (RTX 3090, A5000, A6000). Routage, empilement et composants sont
identiques ; seules la longueur des pistes (+20,6 mm ou +41,3 mm, sans écart dans les paires)
et la sérigraphie changent. Le DRC d'EasyEDA Pro passe sans aucune erreur, comme l'original.
Premier prototype 4S commandé chez JLCPCB en décembre 2026 (5 PCB, 3 assemblés, environ 197 $
livrés TTC) : options, remplacement de l'oscillateur Y1 et corrections de placement dans
`fab/ORDERING.md`. **Pas encore testé** : à vos risques.
Défaut connu : l'espacement des vias de masse passe de 0,57 à 0,96 mm aux jonctions de
l'allongement (une sur le 3S, deux sur le 4S) ; effet attendu négligeable, correction prévue en Rev B.
