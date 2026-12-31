# ZeroG Allo Font

A standalone **ZeroG Extension** (`allo-font` v1.2.0, **Extensions API 1**, catalog format **10**) for **StarPilot** that replaces StarPilot's `Inter` and `DINish-Speed` UI fonts with [**Allo v1.2.5**](https://allo.joshpuckett.me/) (`SIL Open Font License 1.1`) and maximizes readability and glanceability on the **comma 4 (`536×240`)** OLED display.

## Install in Galaxy

1. Open **Galaxy → ZeroG → Sources**.
2. Choose **GitHub** and enter `moltenglue/ZeroG-Allo-Font`.
3. Open **Browse → Allo Readability Font**, review the requested **`python` + `display`** access, and install while parked.
4. Restart while parked when prompted.

> **Lightweight standalone extension:** `1.47 MiB` total (`1,537,631` bytes across 16 files; `extension/` = `1,065,068` bytes / `1.02 MiB`) — no SCons rebuild, no `base`/blob pins, no `driving` access, and no `konik` provider requirement. Zero StarPilot system files are modified.

## What Changes on Comma 4 (`536×240`) — v1.2.0

### Allo v1.2.5 Optical Tuning & Onroad Contrast (`AlloVariable.ttf`)
- **5 pre-baked BMFont atlases** calibrated to match StarPilot's `Inter` vertical metrics within 1 px (`H` height `121–122 px`, baseline `160`), with all 4 UI atlases kept at **`opsz <= 12`**, parked small text bodies at **`wght = 200`**, universal **`tnum`**, and **`calt` + `case`** contextual punctuation:
  - `Allo-Regular` (`opsz=9, wght=200, ROND=50`, `+4%` tracking, **`alpha_gamma=0.82` OLED lift**, `tnum`, `calt`+`case`, `ss02`, `ss03`) — all parked small text bodies on comma 4 (`NORMAL`, `MEDIUM`, `ROMAN`, `DISPLAY_REGULAR`)
  - `Allo-Medium` (`opsz=10, wght=350, ROND=50`, `+3%` tracking, `alpha_gamma=1.0`, `tnum`, `calt`+`case`, `ss02`, `ss03`) — `MEDIUM` on larger `BIG_UI` displays, and **onroad-only `BitmapFonts`** (`Inter-Medium.fnt`: alert subtitles, nav pill/card street labels, nav waiting banner) when **Onroad Contrast Boost** is enabled
  - `Allo-SemiBold` (`opsz=11, wght=520, ROND=50`, `+2%` tracking, `alpha_gamma=1.0`, `tnum`, `calt`+`case`, `ss02`, `ss03`) — labels, clock, weather, SLC headers
  - `Allo-Bold` (`opsz=12, wght=650, ROND=50`, `+2%` tracking, `alpha_gamma=1.0`, `tnum`, `calt`+`case`, `ss02`, `ss03`) — headings, tiles, alerts, model name
  - `Allo-Speed` (`opsz=30, wght=700, ROND=45`, `alpha_gamma=1.0`, `tnum`, `calt`, `case`, `ss03`) — tabular `103 px` speed & limit numerals (open `4/6/9`, disables compact `0.65 px` faux-bold blur)
- **OLED Alpha-Gamma Compensation (`alpha_gamma=0.82`)** — Applied solely to `Allo-Regular` so `wght=200` hairline strokes hold crisp visibility on dark OLED subpixels without bloating or fuzzing glyph outlines.
- **Opt-In Onroad Contrast Boost (`onroad_contrast_boost`, default `true`)** — Keeps parked menus (Home, Settings, Wi-Fi, Menu Rows) purely in airy `Allo-Regular` (`wght=200, opsz=9`) while exposing `Allo-Medium` (`wght=350, opsz=10`) exclusively to live camera overlays (alert subtitles, nav street labels, nav waiting banner). Toggle off to return to 4 unique atlases on comma 4.

### Glanceability & Micro-Text Improvements (v1.2.0)
- **Navigation Street Abbreviation** — When *Reduce Screen Density* is on, `render_nav_pill` and `render_nav_card` strip verbose prefixes (e.g., `"Continue onto "`, `"Head north on "`), shorten `"Interstate N"` → `"I-N"`, and abbreviate common suffixes (`Street→St`, `Avenue→Ave`, `Boulevard→Blvd`, `Parkway→Pkwy`, etc.).
- **Larger Compact Nav Chip & Waiting Banner** — Bumps compact `nav_card` `_cue`/`_then` chips from `20 → 22` (`16 → 18 px` labels) and adds a compact `NavigationCard.render` waiting-banner hook for legible onroad reminders.
- **Tabular Compact Stopped Timer** — When *Reduce Screen Density* is on, replaces multi-word duration prose (`"2 minutes / 14 seconds"`) with `"STOPPED"` + large tabular **`M:SS`** (e.g., **`2:14`**) using `tnum` digits and the raised `calt` colon.
- **Raised Unpatched Micro-Text Floors**:
  - **Wi-Fi (`umbra_wifi.text`)**: floor raised to `min_sz - 2` (`18 px` default; stock secondary values hit `15 px`), nudging `y-2` when `size<=16`.
  - **Bluetooth (`umbra_bluetooth.txt`)**: floor raised to `min_sz - 1` (`19 px` default; stock status hits `17–18 px`), nudging `y-1` when `size<=17`.
  - **Now Playing (`_seek_bar`, `_elsewhere`)**: timestamps (`16 px`) and small elsewhere subtitle (`18 px`) raised to `max(20, min_sz)`.

### Core Readability Foundations (from v1.0.0–v1.1.0)
- **Universal Tabular Figures (`tnum`)** — Identical ASCII `0–9` advance width across all 5 atlases (`105–108 px` UI, `103 px` `Allo-Speed` at `bitmap_base=200`).
- **Contextual Alternates (`calt` + `case`)** — Raises colons (`yoffset=56–57` in UI atlases) to center on figures (`8:42 AM`) and balances brackets, dashes, and math operators (`( ) [ ] { } – — + − × ÷ = @ ¡ ¿`). `ss02` disambiguates `1/I/l/0`; `·`, `—`, and `…` are baked natively.
- **Unscrunched Spacing & Density Reduction** — Positive tracking (`+2%`–`+4%` atlases, `+1.5%`/`+2.5%` alerts), generous leading (`size+3/4 px`), `400 px` toggle clearance, delimiter-aware Wi-Fi SSID wrapping, weather credit (`8 px` `"Open-Meteo"`) trimmed so temp grows `24 → 30 px`, mixed-case alerts with `26 px` title floor (exact stock orange gradient fade preserved), Home 7-char SHA trimmed.
- **Clean Runtime Lifecycle** — Transient `.fnt` aliases live only inside a short-lived `TemporaryDirectory` outside the read-only ZeroG slot and are removed immediately after Raylib uploads the textures (`5` unique Allo textures on comma 4 with Onroad Contrast Boost ON, `4` when OFF). CJK/Cyrillic locales continue falling back cleanly to `Noto`/`Inter`/`unifont`.

## Before & After Screenshots

Renders below are deterministic `536×240` native comma 4 composites (shown at `2×` nearest-neighbor upscale) using StarPilot's Umbra assets, `Inter-*.fnt` (with `Inter-*.ttf` fallback for `·`/`—`/`…`), `DINish-Speed.fnt`, and the baked `Allo-*.png`/`.txt` atlases.

### v1.2.0 Glanceability Updates (Nav Card, `Then` Chip & Stopped Timer)
![Comma 4 v1.2.0 Glanceability Comparison](docs/screenshots/08_c4_glance_v12_comparison.png)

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
| `onroad_contrast_boost` | Toggle | `true` | Use `Allo-Medium` (`wght=350`) on live camera overlays (alert subtitles, nav labels, waiting banner) while keeping `wght=200` on parked menus. |
| `reduce_density` | Toggle | `true` | Trim `8 px` weather credit, `7`-char Home commit hash, verbose clauses, nav street suffixes, and stopped timer words (`STOPPED` + `M:SS`). |
| `allo_speed_numerals` | Toggle | `true` | Use tabular `Allo-Speed` numerals on MAX/SLC without faux-bold double draw. |
| `mixed_case_alerts` | Toggle | `true` | Keep natural mixed-case text and a `26 px` minimum title floor on comma 4 alerts. |
| `min_compact_size` | Slider (`16–24`) | `20` | Minimum allowed font size (px) on comma 4 screens when readability presets are active. |

## Undo / Restore Stock Fonts

Open **Galaxy → ZeroG → Installed → Allo Readability Font**, disable or uninstall while parked, and restart.

## Validation & Status

- **Browse listing:** Categories `Themes`, `Utilities` · `experimental: true` · Report bugs via [GitHub Issues](https://github.com/moltenglue/ZeroG-Allo-Font/issues) (**Galaxy → ZeroG → Installed → Report a problem**).
- **Hardware testing status:** `v1.1.0` was author-confirmed working on physical **comma 4** running **StarPilot `7.1.5`**. Per ZeroG manifest conventions, **`testedOn` is omitted on `v1.2.0`** until the new `v1.2.0` payload is re-tested on hardware.
- **Offline checks passed** against `StarPilotHQ/StarPilot` (`testing`, commit `67d50b7e093dfe3d748fd52921f99de4e072d919`):
  - `python3 -B catalog.py --starpilot /path/to/StarPilot` (`format: 10`, `allo-font 1.2.0 passed local checks`)
  - `python3 -B zerog.py test allo-font --starpilot /path/to/StarPilot` (`"ok": true`, `15/15` bindings resolved, `skipped: []`)
  - `python3 -B zerog.py install allo-font --output .../allo-font-upload.zip` (`SHA-256: f8e2af7234becc33cffb54bd3acf569109c7d827488dc351a18126a2f1d5cce2`)
  - `gh api repos/moltenglue/ZeroG-Allo-Font` (`private: false`, `has_issues: true`)
  - `6/6` offline unit & integration tests passed (`test_allo_plugin.py`): manifest/policy validators (`version=1.2.0`, no `testedOn`, `categories`, no legacy `issues` flag, `15/15` bindings), BMFont/PNG limits (`alpha_gamma=0.82` on `Allo-Regular`, `1.0` on other 4), `wght <= 200` / `opsz <= 12` constraints, universal `tnum`, raised contextual colon (`yoffset <= 60`), compact `FontWeight.NORMAL == FontWeight.MEDIUM` alias mapping (`5` unique atlases with Onroad Contrast Boost ON, `4` when OFF), `compact_street_name` abbreviations, tabular `render_compact_stopped_timer` (`134` s → `"STOPPED"` + `"2:14"`), delimiter-aware `wrap_ssid`, positive alert spacing & `>=6 px` gap, zero-side-effect imports, disabled pass-through for all 14 hook handlers, temp cleanup, fallback flags, optical lift parity, and single-unload texture cleanup.
- **Note:** Comparison screenshots in `docs/screenshots/` are deterministic Pillow BMFont composites (not live OpenGL ES device captures). Because `Allo-Regular` uses `wght=200` hairline strokes (now lifted with `alpha_gamma=0.82`), evaluate daylight-glare legibility on your device; adjust `readability_preset` / `onroad_contrast_boost` or disable in Galaxy anytime while parked.

## License & Credits

- **Allo** typeface by Josh Puckett ([`joshpuckett/allo`](https://github.com/joshpuckett/allo) v1.2.5) — licensed under **SIL Open Font License 1.1** (included at [`modules/allo-font/files/extension/OFL.txt`](modules/allo-font/files/extension/OFL.txt)).
- Built on the **ZeroG** module specification and tooling from [`firestar5683/ZeroG`](https://github.com/firestar5683/ZeroG).
