# A1278 Caps Lock placeholder

Flush plug for the missing Caps Lock key of a MacBook Pro 13" Mid 2010 (A1278).
Non-functional, decorative: cuneiform **𒁾𒊬 DUB.SAR** ("scribe", lit. "tablet-writer") engraved on top.

## Measurements (by hand, calipers)
- Opening: 31.0 × 15.63 mm, depth to bottom ~3 mm from flush
- Corner radius not measured → two variants (1.0 / 1.5 mm); larger radius always fits

## Design (see `build_plug.py`, parameters at the top)
- 0.10 mm clearance/side, hollow shell (1.2 mm top, 1.0 mm walls) so it doesn't press the dome
- 6 crush ribs (0.15 mm proud, lower 2 mm only), 0.3 mm top chamfer
- Glyph: Noto Sans Cuneiform (installed system font), 27 × 9.1 mm, 0.6 mm deep
- STLs are flipped: engraved face on the bed

## Build
`freecad.cmd build_plug.py` (snap FreeCAD; script must live in a non-hidden dir)

## Files
- `capslock_plug_dubsar_r1p0.stl` ← print this first; `_r1p5` if corners catch
- `glyph_check.png` — printability map for a 0.4 mm line (grey ok, red fills in, blue ribs vanish); ~85% of engraving resolves
- `capslock_plug_r1p0/r1p5.stl` — older hand-drawn DINGIR star version
- `capslock_plug_dubsar.FCStd`

## Print notes
PLA, black matte, smooth/satin PEI, 0.1–0.15 mm layers, elephant foot compensation 0.1–0.15 mm (PrusaSlicer: Expert → Print Settings → Advanced → Slicing).

## Status (2026-12-07)
Modelled, not yet printed. Open: confirm nozzle size (0.4 vs 0.15/0.2?), test fit, adjust clearance if needed.
Prusa MCP added to `../.mcp.json` for slicing/printing via EasyPrint + Prusa Connect.
