# ZeroG Allo Font

A standalone **ZeroG Extension** (`allo-font` v1.1.0, **Extensions API 1**, catalog format **10**) for **StarPilot** that replaces StarPilot's `Inter` and `DINish-Speed` UI fonts with [**Allo v1.2.5**](https://allo.joshpuckett.me/) (`SIL Open Font License 1.1`) and maximizes readability on the **comma 4 (`536×240`)** OLED display.

## Install in Galaxy

1. Open **Galaxy → ZeroG → Sources**.
2. Choose **GitHub** and enter `moltenglue/ZeroG-Allo-Font`.
3. Open **Browse → Allo Readability Font**, review the requested **`python` + `display`** access, and install while parked.
4. Restart while parked when prompted.

> **Lightweight standalone extension:** `1.45 MiB` total (`1,522,911` bytes across 16 files) — no SCons rebuild, no `base`/blob pins, no `driving` access, and no `konik` provider requirement. Zero StarPilot system files are modified.

## What Changes on Comma 4 (`536×240`) — v1.1.0

- **Allo v1.2.5 Optical Tuning (`AlloVariable.ttf`)** — 5 pre-baked BMFont atlases calibrated to match StarPilot's `Inter` vertical metrics within 1 px (`H` height `121–122 px`, baseline `160`), with all 4 UI atlases kept at **`opsz <= 12`**, small text bodies at **`wght = 200`**, universal **`tnum`**, and **`calt` + `case`** contextual punctuation:
  - `Allo-Regular` (`opsz=9, wght=200, ROND=50`, `+4%` tracking, `tnum`, `calt`+`case`, `ss02`, `ss03`) — all small text bodies on comma 4 (`NORMAL`, `MEDIUM`, `ROMAN`, `DISPLAY_REGULAR`)
  - `Allo-Medium` (`opsz=10, wght=350, ROND=50`, `+3%` tracking, `tnum`, `calt`+`case`, `ss02`, `ss03`) — `MEDIUM` on larger `BIG_UI` displays *(comma 4 saves 1 VRAM atlas by sharing `Allo-Regular`, matching StarPilot's `FontWeight.NORMAL == FontWeight.MEDIUM` alias)*
  - `Allo-SemiBold` (`opsz=11, wght=520, ROND=50`, `+2%` tracking, `tnum`, `calt`+`case`, `ss02`, `ss03`) — labels, clock, weather, SLC headers
  - `Allo-Bold` (`opsz=12, wght=650, ROND=50`, `+2%` tracking, `tnum`, `calt`+`case`, `ss02`, `ss03`) — headings, tiles, alerts, model name
  - `Allo-Speed` (`opsz=30, wght=700, ROND=45`, `tnum`, `calt`, `case`, `ss03`) — tabular `103 px` speed & limit numerals (open `4/6/9`, disables compact `0.65 px` faux-bold blur)
- **Universal Tabular Figures (`tnum`)** — Verified identical ASCII `0–9` advance width across **all 5 atlases** (`105–108 px` in UI atlases, `103 px` in `Allo-Speed` at `bitmap_base=200`), eliminating horizontal jitter in clocks, speed readouts, voltages, temperatures, and ETAs.
- **Contextual Alternates (`calt` + `case`)** — Raises colons (`yoffset=56–57` in UI atlases) to center vertically on figures (e.g., `8:42 AM`) and balances brackets, dashes, and math symbols (`( ) [ ] { } – — + − × ÷ = @ ¡ ¿`). `ss02` gives footed `1`, serifed `I`, tailed `l`, and slashed `0`; `·`, `—`, and `…` are baked natively into every UI atlas.
- **Unscrunched Spacing & Clearer Contrast**:
  - Positive tracking across atlases (`+2%` to `+4%`) and driving alerts (`+1.5%` title / `+2.5%` subtitle — no negative tracking).
  - Generous vertical leading: Deep Settings (`size+3/4 px`, `>=6 px` title-to-value gap), Menu Rows (`size+4 px`, `+4 px` title-to-body gap, body wrapped at `400 px` for toggle clearance), Onroad Alerts (`+6 px` title-to-subtitle gap, subtitle alpha `0.90`).
  - Delimiter-aware Wi-Fi SSID wrapping (breaks cleanly at `_`, `-`, `.`, or spaces instead of mid-token) with `>=8 px` status clearance.
  - Brightened secondary metadata tints (`(226, 218, 244)` on Home, `(238, 232, 252)` on Nav pill) so `wght=200` remains crisp on dark OLED backgrounds.
- **Reduced Micro-Text & Density**:
  - Weather credit (`8 px` `"Open-Meteo"`) removed when *Reduce Screen Density* is on → temperature grows `24 → 30 px` and centers.
  - Driving alerts preserve natural mixed-case wording with a `26 px` minimum title floor (paginates cleanly instead of shrinking to `12 px`).
  - Wi-Fi SSID floor raised `13 → 20 px`; Home & Deep Settings raised `15 → 20 px`; Menu rows & Nav pill raised `16 → 20 px`; Mode label raised `18 → 21–22 px`; Clock raised `20 → 23 px`.
  - Home screen trims the 7-char commit SHA and renders secondary metadata in airy `Allo-Regular`.
- **Clean Runtime Lifecycle** — Temporary `.fnt` aliases live only inside a short-lived `TemporaryDirectory` outside the read-only ZeroG slot and are deleted immediately after Raylib uploads the textures (only 4 unique Allo textures loaded on comma 4). CJK/Cyrillic locales continue falling back cleanly to `Noto`/`Inter`/`unifont`.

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

- **Browse listing:** Categories `Themes`, `Utilities` · `experimental: true` · `testedOn: ["7.1.5"]` · Report bugs via [GitHub Issues](https://github.com/moltenglue/ZeroG-Allo-Font/issues) (**Galaxy → ZeroG → Installed → Report a problem**).
- **Author hardware-tested:** Confirmed working on physical **comma 4** running **StarPilot `7.1.5`** (`"testedOn": ["7.1.5"]`).
- **Offline checks passed** against `StarPilotHQ/StarPilot` (`testing`, commit `67d50b7e093dfe3d748fd52921f99de4e072d919`):
  - `python3 -B catalog.py --starpilot /path/to/StarPilot` (`format: 10`, `allo-font 1.1.0 passed local checks`)
  - `python3 -B catalog.py --check --featured --only allo-font` (exit `0`, public GitHub Issues verified)
  - `python3 -B zerog.py test allo-font --starpilot /path/to/StarPilot` (`"ok": true`, `11/11` bindings resolved, `skipped: []`)
  - `6/6` offline unit & integration tests passed (`test_allo_plugin.py`): manifest/policy validators (`testedOn`, `categories`, no legacy `issues` flag), BMFont/PNG limits, `wght <= 200` / `opsz <= 12` constraints, universal `tnum` uniform digit widths across all 5 atlases, raised contextual colon (`yoffset <= 60`), compact `FontWeight.NORMAL == FontWeight.MEDIUM` alias mapping (4 unique atlases loaded on comma 4, `Allo-Medium` retained for `BIG_UI`), delimiter-aware `wrap_ssid`, positive alert spacing & `>=6 px` gap, zero-side-effect imports, disabled pass-through, temp cleanup, fallback flags, optical lift parity, and single-unload texture cleanup.
- **Note:** Comparison screenshots in `docs/screenshots/` are deterministic Pillow BMFont composites (not live OpenGL ES device captures). Because `Allo-Regular` uses `wght=200` hairline strokes, evaluate daylight-glare legibility on your device; switch `readability_preset` or disable in Galaxy anytime while parked.

## License & Credits

- **Allo** typeface by Josh Puckett ([`joshpuckett/allo`](https://github.com/joshpuckett/allo) v1.2.5) — licensed under **SIL Open Font License 1.1** (included at [`modules/allo-font/files/extension/OFL.txt`](modules/allo-font/files/extension/OFL.txt)).
- Built on the **ZeroG** module specification and tooling from [`firestar5683/ZeroG`](https://github.com/firestar5683/ZeroG).
