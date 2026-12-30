# ZeroG Allo Font

A standalone **ZeroG Extension** (`allo-font` v1.0.0, **Extensions API 1**, catalog format **10**) for **StarPilot** that replaces StarPilot's `Inter` and `DINish-Speed` UI fonts with [**Allo v1.2.5**](https://allo.joshpuckett.me/) (`SIL Open Font License 1.1`) and improves readability on the **comma 4 (`536×240`)** OLED display.

## Install in Galaxy

1. Open **Galaxy → ZeroG → Sources**.
2. Choose **GitHub** and enter `moltenglue/ZeroG-Allo-Font`.
3. Open **Browse → Allo Readability Font**, review the requested **`python` + `display`** access, and install while parked.
4. Restart while parked when prompted.

> **Lightweight standalone extension:** `1.46 MiB` total (16 files) — no SCons rebuild, no `base`/blob pins, no `driving` access, and no `konik` provider requirement. Zero StarPilot system files are modified.

## What Changes on Comma 4 (`536×240`)

- **Allo v1.2.5 Optical Tuning (`AlloVariable.ttf`)** — 5 pre-baked BMFont atlases calibrated to match StarPilot's `Inter` vertical metrics within 1 px (`H` height `121–122 px`, baseline `160`):
  - `Allo-Regular` (`opsz=10, wght=430, ROND=50`, `ss02`, `ss03`) — lighter secondary metadata & descriptions
  - `Allo-Medium` (`opsz=10, wght=520, ROND=50`, `ss02`, `ss03`) — primary comma 4 body (`NORMAL`)
  - `Allo-SemiBold` (`opsz=12, wght=620, ROND=50`, `ss02`, `ss03`, `tnum`) — labels, clock, weather, SLC headers
  - `Allo-Bold` (`opsz=16, wght=720, ROND=50`, `ss02`, `ss03`) — headings, tiles, alerts, model name
  - `Allo-Speed` (`opsz=30, wght=720, ROND=45`, `tnum`, `ss03`) — tabular `103 px` speed & limit numerals (open `4/6/9`, disables compact `0.65 px` faux-bold blur)
- **Clearer Glyph Shapes** — `ss02` gives footed `1`, serifed `I`, tailed `l`, and slashed `0` (great for Wi-Fi SSIDs and version tags); `·`, `—`, and `…` are baked natively into every UI atlas.
- **Reduced Micro-Text & Density**:
  - Weather credit (`8 px` `"Open-Meteo"`) removed when *Reduce Screen Density* is on → temperature grows `24 → 30 px` and centers.
  - Driving alerts preserve natural mixed-case wording with a `26 px` minimum title floor (paginates cleanly instead of shrinking to `12 px`).
  - Wi-Fi SSID floor raised `13 → 20 px`; Home & Deep Settings raised `15 → 20 px`; Menu rows & Nav pill raised `16 → 20 px` with toggle clearance; Mode label raised `18 → 21–22 px`; Clock raised `20 → 23 px`.
  - Home screen trims the 7-char commit SHA and renders date/version metadata in lighter `Allo-Regular`.
- **Clean Runtime Lifecycle** — Temporary `.fnt` aliases live only inside a short-lived `TemporaryDirectory` outside the read-only ZeroG slot and are deleted immediately after Raylib uploads the textures. CJK/Cyrillic locales continue falling back cleanly to `Noto`/`Inter`/`unifont`.

## Before & After Screenshots

Renders below are deterministic `536×240` native comma 4 composites (shown at `2×` nearest-neighbor upscale) using StarPilot's Umbra assets, `Inter-*.fnt` (with `Inter-*.ttf` fallback for `·`/`—`/`…`), `DINish-Speed.fnt`, and the baked `Allo-*.png`/`.txt` atlases.

### Typography Specimen & Pixel-Size Matrix
![Allo v1.2.5 vs Inter and DINish Typography Specimen](docs/screenshots/07_allo_vs_inter_specimen.png)

### Home Screen (Umbra)
![Comma 4 Home Screen Comparison](docs/screenshots/01_c4_home_comparison.png)

### Deep Settings (Display & Screen)
![Comma 4 Deep Settings Comparison](docs/screenshots/02_c4_deep_settings_comparison.png)

### Menu Rows & Toggles
![Comma 4 Menu Rows Comparison](docs/screenshots/03_c4_menu_rows_comparison.png)

### Wi-Fi & Connections
![Comma 4 Wi-Fi Comparison](docs/screenshots/04_c4_wifi_connections_comparison.png)

### Onroad HUD (Driving View)
![Comma 4 Onroad HUD Comparison](docs/screenshots/05_c4_onroad_hud_comparison.png)

### Onroad Alerts (Critical Prompt)
![Comma 4 Onroad Alerts Comparison](docs/screenshots/06_c4_onroad_alerts_comparison.png)

## Settings

Open **Galaxy → ZeroG → Installed → Allo Readability Font → Settings**:

| Setting | Type | Default | Description |
| --- | --- | --- | --- |
| `enabled` | Toggle | `true` | Turn Allo font and readability refinements on/off (off = exact stock pass-through). |
| `readability_preset` | Select | `Large & Airy` | `Large & Airy` (`+7%` lift ≤24 px), `Balanced` (`+4%` lift ≤24 px), or `Allo Font Only` (`1.0×`). |
| `reduce_density` | Toggle | `true` | Trim `8 px` weather credit, `7`-char Home commit SHA, and verbose secondary clauses. |
| `allo_speed_numerals` | Toggle | `true` | Use tabular `Allo-Speed` numerals on MAX/SLC without faux-bold double draw. |
| `mixed_case_alerts` | Toggle | `true` | Keep natural mixed-case text and a `26 px` minimum title floor on comma 4 alerts. |
| `min_compact_size` | Slider (`16–24`) | `20` | Minimum allowed font size (px) on comma 4 screens when readability presets are active. |

## Undo / Restore Stock Fonts

Open **Galaxy → ZeroG → Installed → Allo Readability Font**, disable or uninstall while parked, and restart.

## Validation & Status

- **Offline checks passed** against `StarPilotHQ/StarPilot` (`testing`):
  - `python3 -B catalog.py --starpilot /path/to/StarPilot` (`format: 10`, zero errors/warnings)
  - `python3 -B zerog.py test allo-font --starpilot /path/to/StarPilot` (`11/11` bindings resolved, `skipped: []`)
  - Unit & integration checks for payload policy, BMFont/PNG limits, tabular digit widths, zero-side-effect imports, disabled pass-through, temp cleanup, fallback flags, optical lift parity, and single-unload texture cleanup.
- **Not yet hardware-tested:** `testedOn` is intentionally omitted from `module.json` because this package has not yet been verified on a physical comma 4 device. Confirm legibility, GPU VRAM usage, and frame timing on a parked comma 4 before driving.

## License & Credits

- **Allo** typeface by Josh Puckett ([`joshpuckett/allo`](https://github.com/joshpuckett/allo) v1.2.5) — licensed under **SIL Open Font License 1.1** (included at [`modules/allo-font/files/extension/OFL.txt`](modules/allo-font/files/extension/OFL.txt)).
- Built on the **ZeroG** module specification and tooling from [`firestar5683/ZeroG`](https://github.com/firestar5683/ZeroG).
