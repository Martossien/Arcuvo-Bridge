# Arcuvo Bridge — 3-slot and 4-slot derivative of Open NVHS Bridge

**This repository is a fork.** It adds **Arcuvo 3S / 4S**: the Open NVHS Bridge Rev 2A layout
stretched to 60.96 mm and 81.28 mm connector pitch for GA102 cards (RTX 3090, RTX A5000/A6000).
Everything new is in [`arcuvo/`](arcuvo) — read [`arcuvo/README.md`](arcuvo/README.md).

| | Original (below) | Arcuvo 3S | Arcuvo 4S |
|---|---|---|---|
| Connector pitch | 40.64 mm | 60.96 mm | 81.28 mm |
| Board | 49.33 × 48.09 mm | 49.33 × 68.41 mm | 49.33 × 88.73 mm |
| Bottom silkscreen | artwork + branding | text only | text only |
| Status | simulated, sold assembled | **not fabricated, not tested** | **prototype ordered (Dec 2026), not tested** |

Routing, stackup, footprints, clock circuit and BOM are unchanged; each pair gains the same
length (+20.62 / +41.25 mm). EasyEDA Pro DRC passes with 0 violations, like the original.

Not affiliated with NVIDIA or XROSSLINK LABS. The original project README follows, unchanged.

---

# Open NVHS Bridge

A 2-slot NVLink 3.0 bridge for the NVIDIA A100 PCIe, with every design file published.

<p>
  <a href="https://xrosslinklabs.com/products/open-nvhs-bridge"><img src="https://img.shields.io/badge/Buy_assembled-single-00a7b5?style=for-the-badge" alt="Buy assembled: single"></a>
  <a href="https://xrosslinklabs.com/products/open-nvhs-bridge-3-pack"><img src="https://img.shields.io/badge/Buy_assembled-3--pack-00a7b5?style=for-the-badge" alt="Buy assembled: 3-pack"></a>
  <a href="https://ko-fi.com/dalzy"><img src="https://img.shields.io/badge/Ko--fi-support_development-ff5e5b?style=for-the-badge&logo=ko-fi&logoColor=white" alt="Support on Ko-fi"></a>
  <a href="https://buymeacoffee.com/dalzy"><img src="https://img.shields.io/badge/Buy_me_a_coffee-support-ffdd00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy me a coffee"></a>
</p>

<img src="images/hero.jpg" alt="Open NVHS Bridge, assembled" width="720">

NVLink bridges for the A100 PCIe are hard to find and expensive. The A100 also runs NVLink at 50 Gb/s per lane, nearly twice the rate of an RTX 3090, so a bridge for it has a lot less room for sloppiness.

My first attempt, a 4-layer board, made that point for me. It linked up fine at 25 Gb/s and fell over at 50. This revision came out of going back and redesigning the whole board from first principles.

## Specs

| | |
|---|---|
| GPUs | A100 PCIe. Also GA102 cards with NVLink (RTX 3090, RTX A5000, RTX A6000), theoretically |
| Spacing | 2-slot (`40.64 mm` connector pitch) |
| Lanes | 32 differential pairs (16 TX + 16 RX), so four x4 NVLink links |
| Lane rate | 50 Gb/s NRZ |
| Bandwidth | 100 GB/s per direction per bridge |
| Reference clock | 156.25 MHz oscillator and 85 Ω HCSL buffer, powered by the GPU |
| Board | 6 layers, 1.2 mm thick, `49.33 × 48.09 mm` |

Each A100 has three NVLink connectors, so you need three bridges for the full 600 GB/s between two cards. All three are the same board. Only the A100's middle connector supplies power and expects a reference clock, so the clock circuit on the other two bridges stays off.

<p>
  <img src="images/top.jpg" alt="Top side" width="400">
  <img src="images/bottom.jpg" alt="Bottom side" width="400">
</p>

## Why it works at 50 Gb/s

At 25 GHz, most of the damage happens where a signal leaves a pad or changes layer, so that's where most of the effort went.

- Signal vias sit inside the connector pads (filled and capped). The unused inner-layer pads are removed, and the ground planes are cut back under the pads. Each of those is a small capacitor on its own, and at 25 GHz small capacitors add up.
- The RX lanes enter their connector pads from the outer end. Feed a pad from the other end and the rest of the pad, plus the solder joint, hangs off the line as a stub.
- The pairs run as shallow 10° zig-zags instead of straight lines. FR-4 is woven glass, and a pair that runs along the weave can end up with one leg over glass and the other over resin, which skews the pair.
- There are 2,274 vias on a board smaller than a coaster, nearly all of them ground stitching. They stop the gaps between planes from resonating below 25 GHz.
- The impedance is solved against JLCPCB's actual pressed stackup (`JLC06121H-3313`), not nominal numbers.

## Simulated performance

These numbers are from simulation: 3D full-wave models of the connector breakouts, plus a 2D field solve of the routed traces, inside a modelled A100-to-A100 channel.

| 50 Gb/s NRZ, BER 1e-12 | RX lanes | TX lanes |
|---|---:|---:|
| Bridge loss at 25 GHz | 5.2 dB | 4.0 dB |
| COM, typical / worst case | 7.1 / 5.7 dB | 7.2 / 5.3 dB |
| Eye height, typical / worst case | 68 / 30 mV | 61 / 32 mV |

COM is the margin left over after the receiver equalises the channel. 3 dB is the usual pass line. Plots and the full method are in [docs/SIGNAL_INTEGRITY.md](docs/SIGNAL_INTEGRITY.md).

## Building your own

- [`hardware/`](hardware) has the EasyEDA Pro project and a schematic PDF.
- [`fab/`](fab) has the Gerbers, BOM, pick-and-place file and a STEP model. These are also attached to each [release](../../releases).

Read [`fab/FABRICATION.md`](fab/FABRICATION.md) before you order. At 50 Gb/s the stackup and via process are part of the design, and a fab's default settings will quietly undo most of the list above.

If you'd rather not deal with via-in-pad and CAM checks, you can [buy one assembled](https://xrosslinklabs.com/products/open-nvhs-bridge).

## License

The hardware is licensed under [CERN-OHL-S-2.0](LICENSE). You can build it and sell it, but if you modify it, your version has to be open too. Docs and images are [CC-BY-4.0](LICENSE-docs).

Anything built from this design, modified or not, has to say so on its silkscreen, in text at least 0.8 mm tall:

> Based on Open NVHS Bridge by XROSSLINK LABS
> github.com/xrosslink-labs/Open-NVHS-Bridge

The exact terms are in [NOTICE](NOTICE). The name, logo and back-side artwork aren't covered by the license, so please rebrand if you sell your own (see [TRADEMARKS.md](TRADEMARKS.md)).

## Support

If this saved you some money or a headache and you'd like to chip in toward the next revision and more permutations:

<a href="https://ko-fi.com/dalzy" target="_blank"><img src="https://storage.ko-fi.com/cdn/kofi2.png?v=3" alt="Support me on Ko-fi" height="60"></a>
&nbsp;&nbsp;&nbsp;
<a href="https://buymeacoffee.com/dalzy"><img src="https://cdn.buymeacoffee.com/buttons/v2/default-yellow.png" alt="Buy me a coffee" height="60"></a>

## Disclaimer

This project is not affiliated with or endorsed by NVIDIA. NVIDIA, NVLink, A100 and GeForce RTX are trademarks of NVIDIA Corporation. The design comes with no warranty, so use it at your own risk (see [LICENSE](LICENSE) §6).
