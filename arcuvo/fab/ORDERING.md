# Ordering Arcuvo at JLCPCB — notes from the first prototype order (Dec 2026)

First order placed on 2026-12-13 for **Arcuvo 4S Rev A**: 5 PCBs, 3 assembled (bottom side only).
The NVLink receptacles (GPU0, GPU1, top side) are not assembled; they are fitted by hand.

## PCB options used

| Option | Value | Note |
|---|---|---|
| Base material / layers | FR-4, 6 layers | |
| Size / qty | 49.33 × 88.73 mm, 5 pcs | |
| Thickness | 1.2 mm | JLC warns the real thickness of this stackup is 1.138 mm ±10 %. Accept it: the 85 Ω pairs are solved for this stackup |
| Specify stackup | Yes, **JLC06121H-3313** | |
| Impedance control | ±10 % | +$33. JLC asks for its filled impedance template before production: see below. Its engineers may adjust trace widths, hence the remark |
| Via covering | Epoxy Filled & Capped | free on 6+ layers |
| Min via hole / diameter | **0.2 mm / (0.3/0.35 mm)** | smallest drill in the design is 0.20 mm. This choice forces 4-wire Kelvin test (+$17) and FR4 TG155 (+$3.5) |
| Surface finish | OSP | |
| Color | Green | |
| Confirm production file | Yes | auto-selected with impedance control |
| Mark on PCB | Remove mark | |

PCB remark (200 characters max). Use this wording:

> Inner layers: build exactly as Gerbers. Do not add or remove any pads. Signal vias have no inner pads by design. GND/3V3 vias stay connected. Keep 0.35mm via pads, L2 cutouts, L2-L5 oval antipads.

The first order used another wording, which JLC misread ("remove pads" instead of "do not add
pads"): its engineers asked whether to remove all inner via pads, including the GND vias in the
copper pours. That would have cut the 4,274 GND vias from the inner planes. The answer was: no pad
added, no pad removed. Only the 72 signal vias (`NVHS*`, `REFCLK*`) have no pads on L2–L5, and
the Gerbers already show this. The width note left the remark for space: the impedance template
and the e-mail below cover it. In JLC's production files, check that the GND vias still connect
to the inner planes.

<details><summary>Remark used on the first order (do not reuse)</summary>

> Do not add inner NFPs on signal vias. Keep 0.35mm via pads, L2 pad cutouts and L2-L5 oval antipads. 85ohm diff pairs on L1/L6 already sized for JLC06121H-3313: do not change trace widths.

</details>

## Impedance control: send the template with the order

Selecting impedance control is not enough: Gerbers carry no net names or impedance targets.
On the first order JLC put production on hold and asked by e-mail for its
"Required_impedance_control" template. It is ready in `3S/` and `4S/`:

- `Arcuvo-*_impedance.xlsx`: JLC's template, one row per layer.
- `Arcuvo-*_impedance_position.jpg`: both outer layers, controlled pairs highlighted.

| Signal layer | Reference | Type | Width | Spacing | Target |
|---|---|---|---|---|---|
| L1 (top) | L2 (GND) | Differential pair, non coplanar (coated edge-coupled microstrip) | 0.1782 mm (7.02 mil) | 0.200 mm (7.87 mil) | 85 Ω ±10 % |
| L6 (bottom) | L5 (GND) | same | same | same | 85 Ω ±10 % |

L1 holds the 16 TX pairs (`NVHS0..3_LANE0..3_TX±`), L6 the 16 RX pairs (`NVHS0..3_LANE0..3_RX±`).
The clock pairs (REFCLK, 156.25 MHz) are short and need no control.
Upload both files with the Gerbers (or reply to JLC's e-mail with them) and add:

> These widths were already calculated for JLC06121H-3313. If your calculation gives a different
> width, please send us your proposed values for approval before changing the design.

### JLC's answer on the first order (4S)

JLC recalculated the pairs and proposed a small correction, same values on L1 and L6:

| | Design files | JLC proposal | Change |
|---|---|---|---|
| Trace width | 7.02 mil (0.1782 mm) | **6.81 mil** (0.1730 mm) | −0.21 mil |
| Spacing | 7.87 mil (0.200 mm) | **8.08 mil** (0.2052 mm) | +0.21 mil |
| Center to center | 14.89 mil | 14.89 mil | none |

Stackup, references and the 85 Ω ±10 % target are unchanged. The correction is acceptable: the
trace centerlines do not move, so lengths and connector alignment stay the same. JLC applies it
in its own production files; the EasyEDA projects, Gerbers and impedance templates in this
repository keep the original 7.02 / 7.87 mil. When accepting, ask JLC to change only the 32
controlled pairs and nothing else (via pads, connector pads, L2 cutouts, antipads).

Then check the trace widths in the production files JLC sends for confirmation.
`tools/impedance_files.py` rebuilds both files from a project and a freshly downloaded template
(it also checks that both layers carry 16 pairs with the same width and spacing).

## Panel: choose routed gap, not V-cut

The GND stitching vias along the left and right board edges sit 0.31 mm from the edge (as on the
original 2-slot board). When JLC adds the assembly edge rails, a V-cut would trim these via pads
and the edge copper. On the first order JLC asked which to use:

- Option A: V-cut, via pads and copper partly trimmed.
- **Option B (chosen): 2.0 mm routed gap on the left and right, rails attached by breakaway tabs**,
  board size unchanged.

Ask for option B up front (or answer it when asked), and state that the outline (49.33 × 88.73 mm
for 4S, 49.33 × 68.41 mm for 3S) and all copper stay as in the Gerbers. On the boards, file off
the tab stubs lightly without reaching the edge copper, then clean off the dust before fitting
the receptacles.

## Standard compensation and data optimization: accept, with conditions

On the first order JLC's engineers asked to apply their "standard compensation and data
optimization", showing:

- copper pulled back on L2 around the corner locating holes and the plated hook slots;
- GND via pads on the outer layers flagged because the annular ring is under 0.130 mm.

Both are expected. Trimming copper around mechanical holes has no electrical effect. The ring is
small by design: (0.35 − 0.20) / 2 = 0.075 mm, which the 0.20/0.35 mm via option with epoxy
fill and capping allows. Accept, but state the limits. The reply used:

> Yes, you may proceed with standard compensation and data optimization, with these conditions:
> 1. Via pads: keep them at 0.35 mm (0.20 mm drill, epoxy filled and capped, as ordered). Do not
>    enlarge them, especially the signal vias inside the connector pads. A small annular ring is
>    expected for this via option.
> 2. Keep the L2 cutouts under the connector pads and the L2-L5 oval antipads at their original
>    size. Do not reduce them.
> 3. GND and 3V3 vias must stay connected to the inner planes. Signal vias keep no inner pads,
>    as agreed.
> 4. Impedance pairs: use the widths you proposed (6.81 / 8.08 mil).
> 5. Trimming copper around the mounting holes and plated slots is fine.
>
> Please send us the final production files for confirmation before manufacturing.

The critical point is the 72 signal vias inside the connector pads: a larger pad there changes
the impedance at the launch. When the production files come back, check these points against
the Gerbers before approving:

- via pads still 0.35 mm, and the 72 signal vias still without inner pads;
- the L2 cutouts (0.88 × 1.20 mm) and the L2–L5 oval antipads (1.22 × 0.62 mm) unchanged;
- GND and 3V3 vias still connected to the planes;
- NVHS trace widths near 6.81 mil, plus etch compensation;
- the outline, the drills, and the routed-gap panel with tabs.

## Assembly options used

| Option | Value | Note |
|---|---|---|
| PCBA type | **Standard** | Economic is not offered on 6-layer boards, and U1 (SY75602) is "Standard only" |
| Assembly side | **Bottom side** only | when asked, choose "Assemble Bottom side only" (the top side holds GPU0/GPU1) |
| PCBA qty | 3 of 5 | |
| Edge rails | added by JLC | |
| Confirm parts placement | Yes, "Do not confirm automatically" | nothing goes to production before you approve the DFM placement |
| Board cleaning | Solvent-based | flux removal recommended in `../../fab/FABRICATION.md` |

### Parts

| Ref | Part | LCSC |
|---|---|---|
| Y1 | **SiTime SiT9121AI-2B1-33E156.250000** (156.25 MHz LVDS, 3.3 V, ±20 ppm, 3225-6P) | C832635 |
| U1 | Microchip SY75602ATWL-TR | C3613417 |
| others | unchanged, see `JLC_BOM_*_noGPU.csv` | |

Y1 replaces the original Epson SG3225VEN 156.250000M-CJGA3 (C1988840), which was out of stock.
The pinout is identical (1 OE, 2 NC, 3 GND, 4 OUT+, 5 OUT−, 6 VDD; OE active high or open),
so the footprint is unchanged. The EasyEDA projects, `BOM_*.xlsx`, `PickAndPlace_*.csv` and
`JLC_BOM_*` now name the SiTime part (`tools/swap_y1.py`; DRC still 0 violations, Gerbers and
drill files geometrically identical, placement unchanged).

### Placement check — rotate U1 and Y1 by 180°

In JLC's component placement viewer (data sent from EasyEDA Pro), **U1 and Y1 both appeared
rotated by 180°**: the part's pin-1 marker sat opposite the pin-1 dot of the silkscreen.
Both were rotated 180° in the viewer before ordering. The LED (PWR_GD) was correct
(anode toward R6). Check this again on every order, and again on JLC's DFM placement image.

### Stencil

JLC does not combine an SMT stencil with PCBA in one quote (enabling one disables the other).
For hand-fitting the receptacles, order a top-side stencil separately: SMT Stencil, same Gerber
zip, "Top only", no framework.

## Cost of the first order

| Item | USD |
|---|---|
| PCB, 5 pcs, options above | 103.89 |
| Standard PCBA, 3 pcs (setup 25.75, stencil 8.27, parts 20.39, feeders 13.95, other 2.27) | 70.63 |
| DHL shipping to France | 22.58 |
| Coupon | −10.00 |
| **Paid, VAT included** | **≈ 197** |

Lead time quoted: 7–8 days PCB + 3–4 days assembly (+1 day for cleaning).
