"""Runtime typography loader and comma 4 readability refinements for Allo v1.2.5.

Uses StarPilot's native BMFont atlas format (.png + .txt descriptor). Temporary
.fnt aliases live strictly inside a short-lived TemporaryDirectory outside the
read-only ZeroG boot slot and are removed immediately after Raylib loads them.
"""

from __future__ import annotations

from functools import lru_cache
import os
from pathlib import Path
import re
import shutil
import tempfile

FONTS_DIR = Path(__file__).resolve().parent / "fonts"
_CHAR_ID_RE = re.compile(r"^char id=(\d+)\b", re.MULTILINE)
_SPEED_FONT_HANDLE = None
_ONROAD_MEDIUM_HANDLE = None
_GUI_PATCHED = False
_HOME_PATCHED = False
_UMBRA_PATCHED = False


def _preset(settings: dict) -> str:
  value = settings.get("readability_preset", "Large & Airy")
  return value if value in ("Large & Airy", "Balanced", "Allo Font Only") else "Large & Airy"


def _min_size(settings: dict) -> int:
  raw = settings.get("min_compact_size", 20)
  try:
    return max(16, min(24, int(raw)))
  except (TypeError, ValueError):
    return 20


def _reduce_density(settings: dict) -> bool:
  return bool(settings.get("reduce_density", True))


def _onroad_boost(settings: dict) -> bool:
  return bool(settings.get("onroad_contrast_boost", True))


def optical_lift(size: float, preset: str) -> float:
  """Smooth small-text lift on comma 4: full boost <=24px, tapering to 1.0x at >=36px."""
  if preset == "Allo Font Only":
    return 1.0
  peak = 1.07 if preset == "Large & Airy" else 1.04
  if size <= 24:
    return peak
  if size >= 36:
    return 1.0
  t = (36.0 - float(size)) / 12.0
  return 1.0 + (peak - 1.0) * t


def parse_covered_codepoints(stem: str) -> set[str]:
  txt_path = FONTS_DIR / f"{stem}.txt"
  text = txt_path.read_text(encoding="utf-8")
  return {chr(int(m.group(1))) for m in _CHAR_ID_RE.finditer(text)}


def load_allo_bmfont(rl, stem: str):
  """Load a bundled Allo BMFont (.txt + .png) via a transient temp directory."""
  txt_path = FONTS_DIR / f"{stem}.txt"
  png_path = FONTS_DIR / f"{stem}.png"
  if not txt_path.is_file() or not png_path.is_file():
    raise FileNotFoundError(f"Missing Allo bitmap font assets for {stem}")

  default_tex = rl.get_font_default().texture.id
  with tempfile.TemporaryDirectory(prefix="zerog-allo-") as tmp:
    tmp_dir = Path(tmp)
    fnt_alias = tmp_dir / f"{stem}.fnt"
    png_alias = tmp_dir / f"{stem}.png"
    fnt_alias.write_bytes(txt_path.read_bytes())
    try:
      os.symlink(png_path, png_alias)
    except OSError:
      shutil.copy2(png_path, png_alias)
    font = rl.load_font(str(fnt_alias))

  if font.texture.id in (0, default_tex) or font.glyphCount <= 0:
    raise RuntimeError(f"Unable to load Allo BMFont {stem}")
  rl.gen_texture_mipmaps(font.texture)
  rl.set_texture_filter(font.texture, rl.TextureFilter.TEXTURE_FILTER_TRILINEAR)
  rl.release_font_glyph_images(font)
  return font


def _weight_stem_map(FontWeight, big_ui: bool) -> dict:
  # On comma 4 (BIG_UI=False), StarPilot aliases FontWeight.NORMAL == FontWeight.MEDIUM
  # ("Inter-Medium.ttf") across Umbra small text bodies and menu_rows.lines().
  # Map both to Allo-Regular (wght=200, opsz=9) on compact displays so every small body
  # stays <=200 weight, measurement matches drawing, and comma 4 saves 1 VRAM atlas.
  medium_stem = "Allo-Medium" if big_ui else "Allo-Regular"
  return {
    FontWeight.NORMAL: "Allo-Regular",
    FontWeight.MEDIUM: medium_stem,
    FontWeight.SEMI_BOLD: "Allo-SemiBold",
    FontWeight.BOLD: "Allo-Bold",
    FontWeight.ROMAN: "Allo-Regular",
    FontWeight.DISPLAY_REGULAR: "Allo-Regular",
    FontWeight.DISPLAY: "Allo-Bold",
  }


def install_gui_fonts(settings: dict) -> None:
  """Patch GuiApplication font loading, unloading, and compact text measurement."""
  global _GUI_PATCHED
  if _GUI_PATCHED or not settings.get("enabled", True):
    return
  _GUI_PATCHED = True

  from openpilot.system.ui.lib import application
  from openpilot.system.ui.lib import text_measure

  gui_cls = application.GuiApplication
  orig_load = gui_cls._load_fonts
  orig_unload = gui_cls.unload_assets
  orig_patch = gui_cls._patch_text_functions
  orig_measure = text_measure.measure_text_cached
  preset = _preset(settings)

  def allo_load_fonts(self):
    global _SPEED_FONT_HANDLE, _ONROAD_MEDIUM_HANDLE
    orig_load(self)
    rl = application.rl
    mapping = _weight_stem_map(application.FontWeight, bool(application.BIG_UI))
    loaded_by_stem = {}
    old_fonts = dict(self._fonts)
    covered: set[str] | None = None
    try:
      for weight, stem in mapping.items():
        if stem not in loaded_by_stem:
          loaded_by_stem[stem] = load_allo_bmfont(rl, stem)
          chars = parse_covered_codepoints(stem)
          covered = chars if covered is None else (covered & chars)
      # Replace Inter handles with Allo, releasing replaced stock textures safely.
      replaced_tex_ids = set()
      for weight, stem in mapping.items():
        prev = old_fonts.get(weight)
        if prev is not None and prev.texture.id not in replaced_tex_ids:
          replaced_tex_ids.add(prev.texture.id)
          rl.unload_font(prev)
        self._fonts[weight] = loaded_by_stem[stem]
      if covered:
        self._font_chars = covered
      # Update language fallback state, ignoring the 3 unrendered symbols absent from both Allo and Inter bitmaps.
      lang = application.multilang.language
      base_missing = set(application._BASE_FONT_CHARS) - self._font_chars
      self._language_needs_fallback = (
        lang not in application.FONT_FALLBACK_LANGUAGES
        and not ((application._po_chars(lang) - base_missing) <= self._font_chars)
      )
      if settings.get("allo_speed_numerals", True):
        if _SPEED_FONT_HANDLE is not None:
          rl.unload_font(_SPEED_FONT_HANDLE)
        _SPEED_FONT_HANDLE = load_allo_bmfont(rl, "Allo-Speed")
      if not application.BIG_UI and _onroad_boost(settings):
        if _ONROAD_MEDIUM_HANDLE is not None:
          rl.unload_font(_ONROAD_MEDIUM_HANDLE)
        _ONROAD_MEDIUM_HANDLE = load_allo_bmfont(rl, "Allo-Medium")
      elif _ONROAD_MEDIUM_HANDLE is not None:
        rl.unload_font(_ONROAD_MEDIUM_HANDLE)
        _ONROAD_MEDIUM_HANDLE = None
    except Exception:
      # Fail soft to stock Inter handles if any texture upload fails.
      for font in loaded_by_stem.values():
        try:
          rl.unload_font(font)
        except Exception:
          pass
      self._fonts = old_fonts

  def allo_unload_assets(self):
    global _SPEED_FONT_HANDLE, _ONROAD_MEDIUM_HANDLE
    rl = application.rl
    # Avoid double-unloading shared Allo font handles stored under multiple weights.
    seen = set()
    unique_fonts = {}
    for k, font in self._fonts.items():
      if font.texture.id not in seen:
        seen.add(font.texture.id)
        unique_fonts[k] = font
    self._fonts = unique_fonts
    for handle_name in ("_SPEED_FONT_HANDLE", "_ONROAD_MEDIUM_HANDLE"):
      handle = globals()[handle_name]
      if handle is not None:
        try:
          if handle.texture.id not in seen:
            seen.add(handle.texture.id)
            rl.unload_font(handle)
        finally:
          globals()[handle_name] = None
    return orig_unload(self)

  def allo_patch_text(self):
    orig_patch(self)
    if application.BIG_UI or preset == "Allo Font Only":
      return
    rl = application.rl
    base_draw = rl.draw_text_ex

    def draw_lifted(font, text, position, font_size, spacing, tint):
      return base_draw(font, text, position, font_size * optical_lift(font_size, preset), spacing, tint)

    vars(rl).update(draw_text_ex=draw_lifted)

  def measure_lifted(font, text, font_size, spacing=0):
    if not application.BIG_UI and preset != "Allo Font Only":
      font_size = font_size * optical_lift(font_size, preset)
    return orig_measure(font, text, font_size, spacing)

  import sys

  gui_cls._load_fonts = allo_load_fonts
  gui_cls.unload_assets = allo_unload_assets
  gui_cls._patch_text_functions = allo_patch_text
  text_measure.measure_text_cached = measure_lifted
  if hasattr(text_measure, "_cache"):
    text_measure._cache.clear()
  for name, mod in tuple(sys.modules.items()):
    if name.startswith("openpilot.") and mod is not None and getattr(mod, "measure_text_cached", None) is orig_measure:
      mod.measure_text_cached = measure_lifted


def attach_speed_font(shared: dict) -> dict:
  if _SPEED_FONT_HANDLE is not None and isinstance(shared, dict):
    shared["DINish-Speed.fnt"] = _SPEED_FONT_HANDLE
  return shared


def attach_onroad_medium_font(shared: dict) -> dict:
  """Expose Allo-Medium (wght=350) exclusively to onroad BitmapFonts via Inter-Medium.fnt."""
  if _ONROAD_MEDIUM_HANDLE is not None and isinstance(shared, dict):
    shared["Inter-Medium.fnt"] = _ONROAD_MEDIUM_HANDLE
  return shared


def adjust_optical_style(result, self, role, fallback=False):
  """Disable faux-bold double-draw offset when using true bold Allo-Speed numerals."""
  from openpilot.starpilot.ui.presentation import FontRole, Profile

  if not fallback and self.profile == Profile.COMPACT and role == FontRole.SET_SPEED:
    return (1.0, 0.0)
  return result


def short_clause(value: str) -> str:
  text = " ".join(str(value).split())
  return re.split(r"\s+[·•]\s+|(?<=[a-zA-Z0-9])\. (?=\D)", text, maxsplit=1)[0]


def clamp_lines(lines_fn, text: str, size: int, bold: bool, width: float, max_lines: int) -> tuple[str, ...]:
  rows = list(lines_fn(text, size, bold, width))
  if len(rows) <= max_lines:
    return tuple(rows)
  trimmed = rows[:max_lines]
  last = trimmed[-1].rstrip()
  while last and len(lines_fn(last + "…", size, bold, width)) > 1:
    last = last[:-1].rstrip()
  trimmed[-1] = (last + "…") if last else "…"
  return tuple(trimmed)


def wrap_ssid(lines_fn, ssid: str, size: int, width: float, max_lines: int = 2) -> tuple[str, ...]:
  """Wrap Wi-Fi SSIDs cleanly at _, -, ., or space boundaries before splitting mid-token."""
  tokens = re.findall(r"[^_\-. ]+[_\-. ]*", str(ssid))
  if len(tokens) <= 1:
    return clamp_lines(lines_fn, ssid, size, True, width, max_lines)
  rows: list[str] = []
  cur = ""
  for tok in tokens:
    cand = cur + tok
    if not cur or len(lines_fn(cand, size, True, width)) == 1:
      cur = cand
      continue
    rows.append(cur.rstrip())
    if len(rows) == max_lines:
      last = rows[-1].rstrip("_- .")
      while last and len(lines_fn(last + "…", size, True, width)) > 1:
        last = last[:-1].rstrip("_- .")
      rows[-1] = (last + "…") if last else "…"
      return tuple(rows)
    cur = tok
  if cur.strip():
    rows.append(cur.rstrip())
  if len(rows) > max_lines:
    last = rows[max_lines - 1].rstrip("_- .")
    while last and len(lines_fn(last + "…", size, True, width)) > 1:
      last = last[:-1].rstrip("_- .")
    rows = [*rows[: max_lines - 1], (last + "…") if last else "…"]
  return tuple(rows)


def patch_home_compact(settings: dict) -> None:
  """Improve comma 4 Home legibility: >=min_compact_size floor, lighter date, optional SHA drop."""
  global _HOME_PATCHED
  if _HOME_PATCHED or _preset(settings) == "Allo Font Only":
    return
  _HOME_PATCHED = True

  from openpilot.starpilot.ui.home import HomeView
  from openpilot.starpilot.ui.presentation import FontRole
  from openpilot.starpilot.ui.raylib import rl
  from openpilot.starpilot.ui.umbra.menu_theme import INK, SECONDARY, skin
  from openpilot.starpilot.ui.umbra.umbra_home import DIVIDER, ICON_PURPLE
  from openpilot.starpilot.ui.umbra.umbra_motion import END, layers
  from openpilot.system.ui.lib.application import gui_app

  min_sz = _min_size(settings)
  trim = _reduce_density(settings)
  meta_ink = rl.Color(226, 218, 244, 255)

  def compact_allo(self, state):
    def image(tex, x, y, w, h, tint):
      rl.draw_texture_pro(tex, rl.Rectangle(0, 0, tex.width, tex.height), rl.Rectangle(x, y, w, h), rl.Vector2(0, 0), 0, tint)

    base, icons, logo = layers(getattr(self, "umbra_elapsed", END))
    if logo == 255:
      rl.draw_texture_ex(skin("umbra-rest"), rl.Vector2(0, 0), 0, 1, rl.WHITE)
    else:
      rl.draw_rectangle(0, 0, 536, 240, rl.BLACK)
      if logo:
        drift = 12 * (1 - logo / 255)
        image(skin("flash-eclipse"), 267.5 + drift, -87.5, 455, 227.5, rl.Color(255, 255, 255, logo))

    def fit_size(text, size, width, role=FontRole.MEDIUM, floor=min_sz):
      while size > floor and self._measure(text, role, size).width > width:
        size -= 1
      if self._measure(text, role, size).width > width:
        while text and self._measure(text + "…", role, size).width > width:
          text = text[:-1]
        text += "…"
      return text, size

    def fit(text, size, width, x, y, role=FontRole.MEDIUM, color=INK):
      text, size = fit_size(text, size, width, role)
      self._text(text, role, size, x, y, color)
      return self._measure(text, role, size).width

    brand_y = 7
    self._text("StarPilot", FontRole.BRAND, 26, 22, brand_y, ICON_PURPLE)
    branch = state.branch.lower() if state.branch.lower() in ("testing", "stable") else state.branch
    version = " · ".join(value for value in (state.version, branch) if value)
    if version:
      version, size = fit_size(version, 24, 215, FontRole.ROMAN)
      baseline = brand_y + self.fonts.vertical_ink("SP", FontRole.BRAND, 26)[1]
      version_y = baseline - self.fonts.vertical_ink("17", FontRole.ROMAN, size)[1]
      self._text(version, FontRole.ROMAN, size, 180, version_y, INK)

    def chevron(x, y):
      tip = rl.Vector2(x + 5, y)
      rl.draw_line_ex(rl.Vector2(x, y - 5), tip, 2, ICON_PURPLE)
      rl.draw_line_ex(tip, rl.Vector2(x, y + 5), 2, ICON_PURPLE)

    if state.model_label:
      width = fit(state.model_label, 38, 340, 21, 46, FontRole.BOLD)
      chevron(30 + round(width), 68)
    width = fit(state.drive_label, 24, 174, 23, 94, FontRole.ROMAN)
    if state.drive_menu_available:
      chevron(32 + round(width), 107)

    # Lighter-weight date without noisy 7-char SHA when density reduction is active.
    if trim:
      metadata = state.commit_date or (state.commit[:7] if state.commit else "")
    else:
      short_commit = state.commit[:7] if state.commit else ""
      metadata = " · ".join(value for value in (state.commit_date, short_commit) if value)
    if metadata:
      metadata, size = fit_size(metadata, 22, 185, FontRole.ROMAN)
      parked_baseline = 94 + self.fonts.vertical_ink("P", FontRole.ROMAN, 24)[1]
      y = parked_baseline - self.fonts.vertical_ink("D12", FontRole.ROMAN, size)[1]
      top, bottom = self.fonts.vertical_ink(metadata, FontRole.ROMAN, size)
      center = y + (top + bottom) / 2
      rl.draw_line_ex(rl.Vector2(194, center - 9), rl.Vector2(194, center + 9), 1, DIVIDER)
      self._text(metadata, FontRole.ROMAN, size, 208, y, meta_ink)

    for x, title, tint, asset in (
      (8, "Settings", ICON_PURPLE, "icons_mici/settings.png"),
      (272, "Updates", SECONDARY, "icons_mici/settings/device/update.png"),
    ):
      image(gui_app.texture(asset, 30, 30), x + 17, 145, 30, 30, tint)
      self._text(title, FontRole.BOLD, 26, x + 60, 142, INK)

    if base < 255:
      rl.draw_rectangle(0, 0, 536, 240, rl.Color(0, 0, 0, 255 - base))
    if not icons:
      return
    rl.rl_push_matrix()
    rl.rl_translatef(-62, 0, 0)
    try:
      self._compact_status_icons(state)
    finally:
      rl.rl_pop_matrix()
    if icons < 255:
      rl.draw_rectangle(0, 186, 536, 54, rl.Color(0, 0, 0, 255 - icons))

  HomeView._compact = compact_allo


def patch_umbra_screens(settings: dict) -> None:
  """Raise small-text floors and lighten secondary copy across Umbra C4 screens."""
  global _UMBRA_PATCHED
  if _UMBRA_PATCHED or _preset(settings) == "Allo Font Only":
    return
  _UMBRA_PATCHED = True

  min_sz = _min_size(settings)
  trim = _reduce_density(settings)
  from openpilot.starpilot.ui.raylib import rl
  from openpilot.system.ui.lib.application import FontWeight, gui_app
  from openpilot.starpilot.ui.umbra import menu_rows, umbra_bluetooth, umbra_deep_settings, umbra_dialogs, umbra_library, umbra_wifi
  from openpilot.starpilot.ui.umbra.menu_icons import draw_label
  from openpilot.starpilot.ui.umbra.menu_theme import ICON_PURPLE, INK, LOW, MUTED, PRESSED, SECONDARY, SURFACE, card, sized_card

  # 1. Deep settings: higher floor, bolder titles, lighter Allo-Regular values
  @lru_cache(512)
  def deep_fit(text, width, size, height):
    cur = size
    while cur > min_sz:
      wrapped = menu_rows.lines(text, cur, True, width)
      if len(wrapped) * (cur + 2) <= height:
        return wrapped, cur
      cur -= 1
    return menu_rows.lines(text, cur, True, width), cur

  def paint_guide_allo(self, _):
    r = _
    name = "pressed" if self.guide.is_pressed else "cyan" if self.page.cool else "violet"
    rl.draw_texture_ex(sized_card(name, 160, 216), rl.Vector2(round(r.x), round(r.y)), 0, 1, rl.WHITE)
    color = SECONDARY if self.page.cool else ICON_PURPLE
    draw_label(self.page.title, r.x + 15, r.y + 15, 37, color)
    words, size = deep_fit(self.page.title, 132, 28, 114)
    top = r.y + 64
    for j, s in enumerate(words):
      umbra_deep_settings.write(s, r.x + 15, top + j * (size + 4), size, bold=True)
    umbra_deep_settings.write("Index", r.x + 15, r.y + r.height - 42, max(20, min_sz), color)
    rl.draw_line_ex(rl.Vector2(r.x + 82, r.y + r.height - 34), rl.Vector2(r.x + 88, r.y + r.height - 29), 2, color)
    rl.draw_line_ex(rl.Vector2(r.x + 88, r.y + r.height - 29), rl.Vector2(r.x + 82, r.y + r.height - 24), 2, color)

  def paint_entry_allo(self, r, title, button, step=False):
    from openpilot.selfdrive.ui.mici.widgets.button import GreyBigButton
    from openpilot.starpilot.ui.umbra.umbra_controls import binary_state, draw_state

    available = button.enabled
    passive = isinstance(button, GreyBigButton)
    color = ICON_PURPLE if available else MUTED
    rl.draw_rectangle_rounded(r, 0.24, 8, PRESSED if button.is_pressed else LOW if passive else SURFACE)
    draw_label(title, r.x + 12, r.y + 12, 24, color)
    value = short_clause(str(button.value)) if trim else str(button.value)
    title_width = int(r.width) - (112 if step else 0) - 60
    words, size = deep_fit(title, title_width, 23 if value else 26, 52 if value else 84)
    title_top = r.y + 9
    for j, s in enumerate(words):
      umbra_deep_settings.write(s, r.x + 44, title_top + j * (size + 3), size, INK, bold=True)
    title_bottom = title_top + len(words) * (size + 3)
    if value:
      state = binary_state(button)
      onoff = state is not None and not step
      if onoff:
        draw_state(state, r.x + 10, r.y + r.height - 39, available and not passive, 32)
        value = value.capitalize()
      if trim and len(value) > 42:
        value = value[:39].rsplit(" ", 1)[0] + "…"
      v_width = int(r.width) - (112 if step else 0) - (58 if onoff else 28)
      v_size = max(20, min_sz)
      vlines = clamp_lines(menu_rows.lines, value, v_size, False, v_width, 1 if trim else 2)
      v_font = gui_app.font(FontWeight.ROMAN)
      v_ink = SECONDARY if available and not passive else MUTED
      base_vy = max(title_bottom + 6, r.y + r.height - 10 - len(vlines) * (v_size + 3))
      for j, s in enumerate(vlines):
        vy = base_vy + j * (v_size + 3)
        rl.draw_text_ex(v_font, s, rl.Vector2(round(r.x + (44 if onoff else 13)), round(vy)), v_size, 0, v_ink)
    if not passive and not step:
      cx, cy = r.x + r.width - 16, r.y + r.height / 2
      rl.draw_line_ex(rl.Vector2(cx - 3, cy - 5), rl.Vector2(cx + 2, cy), 2, color)
      rl.draw_line_ex(rl.Vector2(cx + 2, cy), rl.Vector2(cx - 3, cy + 5), 2, color)

  umbra_deep_settings.fit = deep_fit
  umbra_deep_settings.SectionSpread.paint_guide = paint_guide_allo
  umbra_deep_settings.SectionSpread.paint_entry = paint_entry_allo

  # 2. Menu rows: lighter Allo-Regular (wght=200, opsz=9) body, generous toggle clearance & leading
  def row_allo(item):
    from openpilot.selfdrive.ui.mici.widgets.button import BigButton, BigMultiToggle, BigToggle, GreyBigButton
    from openpilot.starpilot.ui.umbra.umbra_controls import binary_state, draw_state

    if getattr(item, "trial_row", False) or not isinstance(item, BigButton):
      return
    if type(item)._render not in (BigButton._render, GreyBigButton._render):
      return
    if type(item)._draw_content not in (BigButton._draw_content, BigToggle._draw_content, BigMultiToggle._draw_content):
      return
    if type(item)._draw_subtitle is not BigButton._draw_subtitle:
      return
    is_action = not isinstance(item, GreyBigButton)
    switch = binary_state(item) is not None
    item.trial_row = True
    key = None
    body_size = max(20, min_sz)

    def layout():
      nonlocal key, title, value, h, body_size
      if key == (item.text, item.value):
        return
      key = (item.text, item.value)
      text = " ".join(str(getattr(item, "trial_title", item.text)).split())
      decorated = not getattr(item, "model_card", False) and bool(text)
      title = menu_rows.lines(text[:1].upper() + text[1:], 29, True, (400 if switch else 452) - (45 if decorated else 0))
      raw_val = short_clause(str(item.value)) if trim and item.value else str(item.value)
      body_size = max(20, min_sz)
      body_width = 400 if switch else 452
      if raw_val:
        value = clamp_lines(menu_rows.lines, raw_val, body_size, False, body_width, 2 if trim else 3)
      else:
        value = ()
      h = max(100, 18 + len(title) * 30 + len(value) * (body_size + 4) + (6 if value else 0))
      item.set_rect(rl.Rectangle(item.rect.x, item.rect.y, 516, h))

    def render(_):
      layout()
      x, y = round(item.rect.x), round(item.rect.y)
      card(rl.Rectangle(x, y, 516, h), secondary=not is_action, pressed=item.is_pressed)
      pos = y + 9 if value else y + (h - len(title) * 30) / 2
      if getattr(item, "family", None):
        from openpilot.starpilot.ui.umbra.model_family import paint

        paint(item, x, y)
        pos = y + 40
      else:
        lead = 0
        if not getattr(item, "model_card", False) and item.text:
          if hasattr(item, "vehicle_mark"):
            rl.draw_rectangle_rounded_lines_ex(rl.Rectangle(x + 12, y + 11, 42, 28), 0.25, 6, 1, ICON_PURPLE)
            rl.draw_text_ex(gui_app.font(FontWeight.BOLD), item.vehicle_mark, rl.Vector2(x + 15, y + 15), 18, 0, ICON_PURPLE)
            lead = 50
          else:
            draw_label(item.text, x + 14, y + 10, 32, ICON_PURPLE if item.enabled else MUTED)
            lead = 44
        for s in title:
          rl.draw_text_ex(gui_app.font(FontWeight.BOLD), s, rl.Vector2(x + 16 + lead, pos), 29, 0, INK if item.enabled else MUTED)
          pos += 30
      if value:
        pos += 4
        body_font = gui_app.font(FontWeight.ROMAN)
        for s in value:
          rl.draw_text_ex(body_font, s, rl.Vector2(x + 16, pos), body_size, 0, SECONDARY)
          pos += body_size + 4
      if switch:
        draw_state(binary_state(item), x + 451, y + h / 2 - 20, item.enabled and is_action)
      elif is_action and item.enabled:
        for ya, yb, xa, xb in ((-5, 0, 0, 5), (0, 5, 5, 0)):
          rl.draw_line_ex(rl.Vector2(x + 487 + xa, y + h / 2 + ya), rl.Vector2(x + 487 + xb, y + h / 2 + yb), 2, ICON_PURPLE)

    title = value = ()
    h = 0
    layout()
    item._render = render

  menu_rows.row = row_allo

  # 3. Wi-Fi cards: delimiter-aware SSID wrapping, >=min_compact_size floor, >=8px status gap
  @lru_cache(128)
  def wifi_title_allo(ssid):
    sizes = tuple(s for s in (24, 22, 20, 18, 16) if s >= min_sz) or (min_sz,)
    for sz in sizes:
      wrapped = wrap_ssid(menu_rows.lines, ssid, sz, 174, max_lines=2)
      if len(wrapped) * (sz + 2) <= 52 and not any(line.endswith("…") for line in wrapped):
        return sz, wrapped
    sz = sizes[-1]
    return sz, wrap_ssid(menu_rows.lines, ssid, sz, 174, max_lines=2)

  def paint_network_allo(self, _):
    x, y = self.rect.x, self.rect.y
    w = self.rect.width
    active = self._is_connected or self._is_connecting
    card(self.rect, secondary=active, pressed=self.is_pressed)
    self._wifi_icon.render(rl.Rectangle(x + 10, y + 14, 53, 41))
    size, title = wifi_title_allo(self.text)
    block_h = len(title) * (size + 2)
    top = y + 7 + max(0, (54 - block_h) / 2)
    for i, line in enumerate(title):
      umbra_wifi.text(line, x + 71, top + i * (size + 2), size, INK if self.enabled or active else MUTED, FontWeight.BOLD)
    tint = SECONDARY if active else ICON_PURPLE if self.enabled else MUTED
    status_y = max(top + block_h + 8, y + 73)
    umbra_wifi.text(self.value.capitalize(), x + 71, status_y, max(19, min_sz), tint, FontWeight.ROMAN)
    if self._show_forget_btn:
      self._forget_btn.render(rl.Rectangle(x + w - 55, y + 55, 53, 47))

  def paint_scan_allo(self, _):
    r = self.rect
    rl.draw_rectangle_rounded(r, 0.2, 8, LOW)
    self._loading_animation.set_position(r.x + 13, r.y + 32)
    self._loading_animation.render()
    umbra_wifi.text("Searching", r.x + 92, r.y + 20, 26, INK, FontWeight.BOLD)
    umbra_wifi.text("for networks", r.x + 92, r.y + 56, max(19, min_sz), MUTED, FontWeight.ROMAN)

  orig_wifi_text = umbra_wifi.text

  def wifi_text_allo(label, x, y, size, color, weight=FontWeight.MEDIUM):
    floor = max(16, min_sz - 2)
    adj_y = y - 2 if size <= 16 and floor > size else y
    return orig_wifi_text(label, x, adj_y, max(size, floor), color, weight)

  umbra_wifi.text = wifi_text_allo
  umbra_wifi.network_title = wifi_title_allo
  umbra_wifi.paint_network = paint_network_allo
  umbra_wifi.paint_scan = paint_scan_allo

  # 4. Bluetooth & Dialogs & Library floors
  @lru_cache(256)
  def bt_fit_allo(s, maxsize, maxwidth, maxheight):
    floor = min(maxsize, min_sz)
    for sz in range(maxsize, floor - 1, -1):
      parts = menu_rows.lines(s, sz, True, maxwidth)
      if len(parts) * (sz + 2) <= maxheight:
        return sz, parts
    return floor, clamp_lines(menu_rows.lines, s, floor, True, maxwidth, max(1, maxheight // (floor + 2)))

  @lru_cache(64)
  def bt_subtitle_allo(s, width):
    return menu_rows.lines(s, max(20, min_sz), False, width)

  orig_bt_txt = umbra_bluetooth.txt

  def bt_txt_allo(s, x, y, size, tint=INK, weight=FontWeight.BOLD):
    floor = max(17, min_sz - 1)
    adj_y = y - 1 if size <= 17 and floor > size else y
    return orig_bt_txt(s, x, adj_y, max(size, floor), tint, weight)

  umbra_bluetooth.txt = bt_txt_allo
  umbra_bluetooth.fit = bt_fit_allo
  umbra_bluetooth.subtitle = bt_subtitle_allo

  def dialog_title_allo(title, max_width, max_height):
    sizes = tuple(s for s in (36, 33, 30, 27, 24, 21, 19) if s >= min_sz) or (min_sz,)
    for sz in sizes:
      chunks = menu_rows.lines(title, sz, True, max_width)
      if all(umbra_dialogs.width(word, sz, True) <= max_width for word in title.split()) and len(chunks) * (sz + 3) <= max_height:
        return sz, chunks
    sz = sizes[-1]
    return sz, clamp_lines(menu_rows.lines, title, sz, True, max_width, max(1, max_height // (sz + 3)))

  umbra_dialogs.title_layout = dialog_title_allo

  orig_lib_write = umbra_library.write

  def lib_write_allo(text, x, y, size, weight, ink):
    return orig_lib_write(text, x, y, max(size, min_sz - 1), weight, ink)

  umbra_library.write = lib_write_allo

  # 5. Model family card: use Allo TTF/atlas via gui_app instead of PIL Inter-Bold.ttf
  from openpilot.starpilot.ui.umbra import model_family

  def paint_model_allo(item, x, y):
    from openpilot.starpilot.ui.umbra.menu_theme import skin

    kind = item.family
    if kind == "polaris" and getattr(item, "family_detail", False):
      surface = skin("polaris")
      rl.draw_texture_pro(surface, rl.Rectangle(0, 0, 516, 100), item.rect, rl.Vector2(0, 0), 0, rl.WHITE)
    label = str(item.family_label)
    size = 30
    while size > min_sz and menu_rows.lines(label, size, True, 473)[0] != label:
      size -= 1
    rl.draw_text_ex(gui_app.font(FontWeight.BOLD), label, rl.Vector2(x + 16, y + 10), size, 0, INK)
    text, tint, _, fill, edge = model_family.BADGES[kind]
    color = rl.Color(*(tuple(bytes.fromhex(tint)) + (255,)))
    badge_font = gui_app.font(FontWeight.ROMAN)
    badge_size = max(19, min_sz)
    from openpilot.system.ui.lib import text_measure

    badge_w = round(text_measure.measure_text_cached(badge_font, text, badge_size, 0).x) + 18
    badge = rl.Rectangle(x + 15, y + 64, badge_w, 28)
    rl.draw_rectangle_rounded(badge, 0.65, 8, rl.Color(*fill))
    rl.draw_rectangle_rounded_lines_ex(badge, 0.65, 8, 1, rl.Color(*edge))
    rl.draw_text_ex(badge_font, text, rl.Vector2(x + 24, y + 67), badge_size, 0, color)

  model_family.paint = paint_model_allo


def render_compact_weather(settings: dict, fonts, state, client, center_shift=0) -> bool:
  from openpilot.starpilot.ui.onroad_customization import placement, rgba, widget_size
  from openpilot.starpilot.ui.onroad_weather import draw_weather_icon
  from openpilot.starpilot.ui.onroad_widget_style import draw_widget_frame
  from openpilot.starpilot.ui.presentation import FontRole, Profile
  from openpilot.starpilot.ui.raylib import rl

  if fonts.profile != Profile.COMPACT:
    return False
  position = placement(state.customization, fonts.profile, "weather")
  width, height = widget_size(state.customization, fonts.profile, "weather")
  x, y = position["x"] + center_shift, position["y"]
  reading = state.weather or client.observe(state.weather_location)
  draw_widget_frame(rl.Rectangle(x, y, width, height), state.customization, fonts.profile, "weather")
  icon_size = height * 0.76
  draw_weather_icon(
    x + height * 0.09,
    y + height * 0.12,
    icon_size,
    reading.code if reading else None,
    reading.is_day if reading else True,
  )
  text = "No data" if reading is None else f"{reading.temperature_c if state.metric else reading.temperature_c * 1.8 + 32:.0f}°"
  if reading is not None:
    text += "C" if state.metric else "F"
  color = rl.Color(*rgba(state.customization, "text", fonts.profile, "weather"))
  if _reduce_density(settings):
    size = 30 if reading is not None else 21
    top, bottom = fonts.vertical_ink(text, FontRole.SEMI_BOLD, size)
    ty = y + (height - (bottom - top)) / 2 - top
    fonts.draw(text, FontRole.SEMI_BOLD, size, x + height * 0.96, ty, color)
  else:
    fonts.draw(text, FontRole.SEMI_BOLD, 24 if reading else 18, x + height, y + height * 0.06, color)
    fonts.draw("Open-Meteo" if reading else "Weather", FontRole.ROMAN, 14, x + height, y + height * 0.62,
               rl.Color(199, 174, 247, min(color.a, 220)))
  return True


def _format_alert_case(raw: str, mixed_case: bool) -> str:
  if not mixed_case:
    return raw.lower()
  text = raw.strip()
  if text.isupper() and len(text) > 5:
    return text.title()
  return text


def render_compact_alert(settings: dict, self, rect, alert, animated_y: float) -> bool:
  from openpilot.starpilot.ui.presentation import FontRole
  from openpilot.starpilot.ui.raylib import rl
  from openpilot.system.ui.lib.multilang import tr_display as tr

  background_alpha = int(255 * 0.9 * self._alpha.x)
  title_color = rl.Color(255, 255, 255, background_alpha)
  subtitle_color = rl.Color(255, 255, 255, int(255 * 0.90 * self._alpha.x))
  color = (
    rl.Color(255, 0, 21, background_alpha)
    if alert.critical
    else rl.Color(255, 115, 0, background_alpha)
    if alert.user_prompt
    else rl.Color(0, 0, 0, background_alpha)
  )
  event_name = alert.alert_type.split("/", 1)[0]
  height = rect.height
  solid_height = round(height * 0.25)
  shade_width = self.background_width or int(rect.width)
  rl.draw_rectangle(int(rect.x), int(rect.y), shade_width, solid_height, color)
  rl.draw_rectangle_gradient_v(
    int(rect.x),
    int(rect.y + solid_height),
    shade_width,
    int(height - solid_height),
    color,
    rl.Color(color.r, color.g, color.b, 0),
  )

  mixed = bool(settings.get("mixed_case_alerts", True))
  subtitle_role = FontRole.MEDIUM if _onroad_boost(settings) else FontRole.ROMAN
  text = _format_alert_case(str(tr(alert.text1)), mixed)
  subtitle = _format_alert_case(str(tr(alert.text2)), mixed)
  if event_name == "personalityChanged" and text.lower().startswith("driving personality: "):
    text = text.split(": ", 1)[1]
    subtitle = "Driving personality" if mixed else "driving personality"

  min_title = max(24, _min_size(settings) + 6) if mixed else max(20, _min_size(settings))
  subtitle_size = max(24, min(32, _min_size(settings) + 8))
  top = 4 if alert.size.value == "full" else 20
  width, box_h = rect.width - 48, rect.height - top - 12
  key = (text, subtitle, width, box_h, min_title, subtitle_size, mixed, subtitle_role)
  if key != self._compact_layout_key:
    self._compact_pages = _layout_alert_rows(
      self.fonts, text, subtitle, width, box_h, min_title, subtitle_size, subtitle_role=subtitle_role
    )
    self._compact_layout_key = key
    self._page_started = rl.get_time() if len(self._compact_pages) > 1 else 0.0
  page = 0
  if len(self._compact_pages) > 1:
    page = int(max(0.0, rl.get_time() - self._page_started) / 4) % len(self._compact_pages)
  for line, role, size, spacing, y in self._compact_pages[page]:
    ink = title_color if role == FontRole.DISPLAY else subtitle_color
    self.fonts.draw(line, role, size, rect.x + 24, animated_y + top + y, ink, spacing=spacing)
  return True


def _layout_alert_rows(
  fonts, title: str, subtitle: str, width: float, height: float, min_title: int, subtitle_size: int, subtitle_role=None
):
  from openpilot.starpilot.ui.onroad_alerts import _wrap_display
  from openpilot.starpilot.ui.presentation import FontRole
  from openpilot.system.ui.lib.display_translation import DisplayText

  sub_role = FontRole.ROMAN if subtitle_role is None else subtitle_role
  title_size = 76 if len(title) <= 12 else 62 if len(title) <= 18 else 46
  title_size = max(min_title, title_size)
  while True:
    rows = []
    bottom = 0.0
    for idx, (text, role, size, spacing) in enumerate((
      (title, FontRole.DISPLAY, title_size, 0.015 * title_size),
      (subtitle, sub_role, subtitle_size, 0.025 * subtitle_size),
    )):
      if not text:
        continue

      def measure(line, r=role, s=size, sp=spacing):
        return fonts.measure(line, r, s, spacing=sp)

      y = 0.0 if idx == 0 else bottom + 6.0
      for paragraph in text.split("\n"):
        lines = _wrap_display(paragraph, lambda line: measure(line).width, width) or [DisplayText("")]
        for line in lines:
          rows.append((line, role, size, spacing, y))
          bottom = y + measure(line or " ").height
          y = bottom
    if bottom <= height:
      return [rows]
    if title_size <= min_title:
      pages, page, offset = [], [], 0.0
      title_rows = [row for row in rows if row[1] == FontRole.DISPLAY]
      for line, role, size, spacing, y in rows:
        row_h = fonts.measure(line or " ", role, size, spacing=spacing).height
        if page and y - offset + row_h > height:
          pages.append(page)
          pin = title_rows if role == sub_role and title_rows and rows[len(title_rows)][4] + row_h <= height else []
          page = pin.copy()
          offset = y - (rows[len(title_rows)][4] if pin else 0.0)
        page.append((line, role, size, spacing, y - offset))
      return [*pages, page]
    title_size = max(min_title, title_size - 2)


_NAV_PREFIX_RE = re.compile(
  r"^(?:Continue onto|Head (?:north|south|east|west|northeast|northwest|southeast|southwest) on|Keep (?:left|right) onto|Merge onto|Turn (?:left|right) onto)\s+",
  re.IGNORECASE,
)
_NAV_INTERSTATE_RE = re.compile(r"\bInterstate\s+(\d+)\b", re.IGNORECASE)
_NAV_SUFFIXES = (
  ("Boulevard", "Blvd"),
  ("Parkway", "Pkwy"),
  ("Expressway", "Expy"),
  ("Freeway", "Fwy"),
  ("Turnpike", "Tpke"),
  ("Highway", "Hwy"),
  ("Avenue", "Ave"),
  ("Street", "St"),
  ("Terrace", "Ter"),
  ("Circle", "Cir"),
  ("Court", "Ct"),
  ("Drive", "Dr"),
  ("Place", "Pl"),
  ("Square", "Sq"),
  ("Road", "Rd"),
  ("Lane", "Ln"),
)
_NAV_SUFFIX_RES = tuple((re.compile(rf"\b{full}\b", re.IGNORECASE), abbr) for full, abbr in _NAV_SUFFIXES)


def compact_street_name(text: str) -> str:
  """Shorten verbose navigation prefixes and road suffixes so key names fit on comma 4."""
  raw = str(text).strip()
  if not raw:
    return raw
  stripped = _NAV_PREFIX_RE.sub("", raw, count=1).strip()
  out = stripped or raw
  out = _NAV_INTERSTATE_RE.sub(r"I-\1", out)
  for pat, abbr in _NAV_SUFFIX_RES:
    out = pat.sub(abbr, out)
  return out


def render_nav_waiting(settings: dict, self, state) -> bool:
  from openpilot.starpilot.ui.onroad_navigation import _source_mark
  from openpilot.starpilot.ui.presentation import FontRole, Profile
  from openpilot.starpilot.ui.raylib import rl

  nav = getattr(state, "navigation", None)
  if self.fonts.profile != Profile.COMPACT or nav is None or not nav.waiting:
    return False
  rect = self.bounds(state)
  if rect is None:
    self.cancel()
    return True
  if nav.reminder and nav.key != self._reminded[0]:
    self._reminded = (nav.key, self.monotonic())
  rl.draw_rectangle_rounded(rect, 0.4, 8, rl.Color(15, 13, 23, 235))
  role = FontRole.MEDIUM if _onroad_boost(settings) else FontRole.ROMAN
  lines = nav.text.split("\n")
  floor = max(20, _min_size(settings))
  size = min(rect.height * 0.52, floor) if len(lines) == 1 else min(rect.height * 0.38, floor)
  while size > 16:
    step = size * 1.25
    total_h = size + step * (len(lines) - 1)
    max_w = max((self.fonts.measure(line, role, size).width for line in lines), default=0.0)
    if max_w <= rect.width - size - 24 and total_h <= rect.height - 6:
      break
    size -= 1
  step = size * 1.25
  top = rect.y + (rect.height - size - step * (len(lines) - 1)) / 2
  _source_mark(True, rect.x + 10, rect.y + (rect.height - size) / 2, size)
  for index, line in enumerate(lines):
    self.fonts.draw(line, role, size, rect.x + size + 16, top + index * step, rl.WHITE)
  return True


def render_nav_pill(settings: dict, self, state, rect, chip, eased) -> bool:
  from openpilot.starpilot.ui.navigation_state import distance_text, maneuver_text
  from openpilot.starpilot.ui.onroad_navigation import CHIP_SIZE, GLASS, GLASS_EDGE, GLASS_SHINE, SHADOW
  from openpilot.starpilot.ui.presentation import FontRole, Profile
  from openpilot.starpilot.ui.raylib import rl

  if self.fonts.profile != Profile.COMPACT:
    return False
  if chip is None and eased <= 0:
    return True
  nav = state.navigation
  self._alpha = 1.0 if chip is not None else eased
  width = CHIP_SIZE + (rect.width - CHIP_SIZE) * eased
  left = rect.x if chip is None or rect.x == chip.x else rect.x + rect.width - width
  pill = rl.Rectangle(left, rect.y, width, rect.height)
  if eased <= 0:
    self._render_chip(state, pill)
    return True
  roundness = 1.0
  rl.draw_rectangle_rounded(rl.Rectangle(pill.x - 1, pill.y + 3, pill.width + 2, pill.height), roundness, 16, self._fade(SHADOW))
  rl.draw_rectangle_rounded(pill, roundness, 16, self._fade(GLASS))
  rl.draw_rectangle_gradient_v(
    int(pill.x + 24), int(pill.y + 2), max(1, int(pill.width - 48)), int(pill.height * 0.45),
    self._fade(GLASS_SHINE), self._fade(rl.Color(0, 0, 0, 0)),
  )
  rl.draw_rectangle_rounded_lines_ex(pill, roundness, 16, 1.5, self._fade(GLASS_EDGE))
  icon = self._maneuver_icon(nav)
  icon_sz = 42
  if icon is not None:
    rl.draw_texture_pro(
      icon, rl.Rectangle(0, 0, icon.width, icon.height),
      rl.Rectangle(pill.x + 14, pill.y + (pill.height - icon_sz) / 2, icon_sz, icon_sz), rl.Vector2(0, 0), 0, self._fade(rl.WHITE),
    )
  if eased < 0.7:
    return True
  alpha, self._alpha = self._alpha, self._alpha * (eased - 0.7) / 0.3
  x = pill.x + 66
  room = pill.x + pill.width - 18 - x
  distance = (
    "Arrived"
    if nav.arrived
    else distance_text(nav.distance_m, state.metric)
    if nav.distance_known
    else maneuver_text(nav.maneuver_type, nav.modifier)
  )
  dist_sz = 30
  street_sz = max(20, _min_size(settings))
  street_role = FontRole.MEDIUM if _onroad_boost(settings) else FontRole.ROMAN
  nav_text = compact_street_name(nav.text) if _reduce_density(settings) else nav.text
  self.fonts.draw(distance, FontRole.BOLD, dist_sz, x, pill.y + 5, self._fade(rl.WHITE))
  side = nav.signal_side
  line = f"Signal {side}" if side else self._lines(nav_text, room, street_sz, max_lines=1)[0]
  self.fonts.draw(line, street_role, street_sz, x, pill.y + 37, self._fade(rl.Color(238, 232, 252, 255)))
  self._alpha = alpha
  return True


def render_nav_card(settings: dict, self, state, rect) -> bool:
  from openpilot.starpilot.ui.navigation_state import distance_text, maneuver_text
  from openpilot.starpilot.ui.onroad_navigation import (
    AUTO_TURNS, CUES, FAR_TURN_M, GLASS, GLASS_EDGE, GLASS_SHINE, LANES_SHOW_M, PHONE_SOURCE_PREFIX, SHADOW, _source_mark, arrival_time,
  )
  from openpilot.starpilot.ui.presentation import FontRole, Profile
  from openpilot.starpilot.ui.raylib import rl

  if self.fonts.profile != Profile.COMPACT:
    return False
  nav = state.navigation
  cue = CUES.get(nav.cue)
  if self._glass:
    rl.draw_rectangle_rounded(rl.Rectangle(rect.x - 1, rect.y + 3, rect.width + 2, rect.height + 2), 0.2, 8, self._fade(SHADOW))
    rl.draw_rectangle_rounded(rect, 0.2, 8, self._fade(GLASS))
    shine = rl.Rectangle(rect.x + 2, rect.y + 2, rect.width - 4, rect.height * 0.45)
    rl.draw_rectangle_gradient_v(
      int(shine.x + 14), int(shine.y), int(shine.width - 28), int(shine.height),
      self._fade(GLASS_SHINE), self._fade(rl.Color(0, 0, 0, 0)),
    )
    rl.draw_rectangle_rounded_lines_ex(rect, 0.2, 8, 1.5, self._fade(GLASS_EDGE))
  else:
    rl.draw_rectangle_rounded(rect, 0.2, 8, self._fade(rl.Color(15, 13, 23, 255)))
    rl.draw_rectangle_rounded_lines_ex(
      rect, 0.2, 8, 4 if cue else 2, self._fade(rl.Color(*cue[1], 255) if cue else rl.Color(160, 126, 220, 190)),
    )
  icon = self._maneuver_icon(nav)
  if self.collapsed:
    if icon is not None:
      sz = 64
      rl.draw_texture_pro(
        icon, rl.Rectangle(0, 0, icon.width, icon.height),
        rl.Rectangle(rect.x + (rect.width - sz) / 2, rect.y + (rect.height - sz) / 2, sz, sz), rl.Vector2(0, 0), 0, self._fade(rl.WHITE),
      )
    return True
  self._total = max(self._total, nav.remaining_distance_m)
  padding = 16
  lanes = () if nav.arrived or nav.distance_m > LANES_SHOW_M else nav.lanes
  header = rect.height * (0.52 if lanes else 0.64)
  icon_sz = min(84, header - 6)
  if not lanes and icon is not None:
    rl.draw_texture_pro(
      icon, rl.Rectangle(0, 0, icon.width, icon.height),
      rl.Rectangle(rect.x + padding, rect.y + (header - icon_sz) / 2, icon_sz, icon_sz), rl.Vector2(0, 0), 0, self._fade(rl.WHITE),
    )
  beside = not lanes and icon is not None
  x = rect.x + padding * (2 if beside else 1) + (icon_sz if beside else 0)
  width = rect.x + rect.width - padding - x
  distance_size = 34
  text_size = max(22, _min_size(settings) + 2)
  distance = (
    "Arrived"
    if nav.arrived
    else distance_text(nav.distance_m, state.metric)
    if nav.distance_known
    else maneuver_text(nav.maneuver_type, nav.modifier)
  )
  far = not nav.arrived and nav.distance_m > FAR_TURN_M
  y = rect.y + 7
  self.fonts.draw(distance, FontRole.BOLD, distance_size, x, y, self._fade(rl.WHITE))
  mark = 18
  mark_x, mark_y = rect.x + rect.width - padding - mark, y + (distance_size - mark) / 2
  if x + self.fonts.measure(distance, FontRole.BOLD, distance_size).width + mark / 2 < mark_x:
    _source_mark(nav.key[0].startswith(PHONE_SOURCE_PREFIX), mark_x, mark_y, mark)
  y += distance_size + 2
  street_role = FontRole.MEDIUM if _onroad_boost(settings) else FontRole.ROMAN
  nav_text = compact_street_name(nav.text) if _reduce_density(settings) else nav.text
  lines = self._lines(nav_text, width, text_size, max_lines=1 if far or lanes else 2)
  for i, line_txt in enumerate(lines):
    self.fonts.draw(line_txt, street_role, text_size, x, y + i * (text_size + 2), self._fade(rl.Color(232, 226, 248, 255)))
  if nav.arrived:
    return True
  top = rect.y + header
  now = self.clock() if nav.totals_known else None
  eta = f"ETA {arrival_time(nav.remaining_seconds, now)}" if now is not None else ""
  right = rect.x + rect.width - padding
  bar_center = rect.y + rect.height - 12
  eta_size = max(21, _min_size(settings) + 1)
  bar_right = right
  side = nav.signal_side
  if side:
    prompt = f"Turn {side} — signal" if nav.cue in AUTO_TURNS else f"Move {side} — signal"
    self.fonts.draw(prompt, FontRole.SEMI_BOLD, eta_size, rect.x + padding, bar_center - eta_size * 0.6, self._fade(rl.WHITE))
  elif eta:
    eta_width = self.fonts.measure(eta, FontRole.SEMI_BOLD, eta_size).width
    self.fonts.draw(eta, FontRole.SEMI_BOLD, eta_size, right - eta_width, bar_center - eta_size * 0.56, self._fade(rl.Color(235, 225, 255, 255)))
    bar_right -= eta_width + 12
  chip = 22
  if lanes:
    lane_top = top + 6
    lane_height = bar_center - 8 - 6 - lane_top
    lane_left = rect.x + padding
    if cue:
      lane_left += self._cue(cue, lane_left, lane_top + (lane_height - chip) / 2, chip) + 8
    self._lane_strip(lanes, lane_left, lane_top, right, lane_height)
  else:
    if cue:
      self._cue(cue, rect.x + padding, top + 7, chip)
    else:
      self._then(nav, rect.x + padding, top + 7, chip)
  if nav.totals_known and self._total > 0 and not side:
    thick = 5
    bar = rl.Rectangle(rect.x + padding, bar_center - thick / 2, bar_right - (rect.x + padding), thick)
    rl.draw_rectangle_rounded(bar, 1.0, 4, self._fade(rl.Color(160, 126, 220, 60)))
    done = min(1.0, max(0.0, 1 - nav.remaining_distance_m / self._total))
    if done > 0:
      rl.draw_rectangle_rounded(
        rl.Rectangle(bar.x, bar.y, max(thick, bar.width * done), thick), 1.0, 4, self._fade(rl.Color(178, 150, 255, 255)),
      )
  return True


def _concise_mode(label: str) -> str:
  replacements = {
    "Experimental Mode": "Exp Mode",
    "Chill Mode": "Chill",
    "Standard Mode": "Standard",
    "Aggressive Mode": "Aggressive",
  }
  return replacements.get(label, label)


def render_compact_driving_mode(settings: dict, self, state, center_shift: float = 0) -> bool:
  from openpilot.starpilot.ui.appearance_preferences import CameraViewChoice
  from openpilot.starpilot.ui.onroad import driving_mode_description
  from openpilot.starpilot.ui.onroad_customization import MODE_WIDGET, placement, rgba, widget_size
  from openpilot.starpilot.ui.onroad_state import AlertSize, slc_action_occludes
  from openpilot.starpilot.ui.presentation import FontRole, Profile
  from openpilot.starpilot.ui.raylib import rl

  profile = self.fonts.profile
  if profile != Profile.COMPACT:
    return False
  position = placement(state.customization, profile, MODE_WIDGET)
  if (
    not position["enabled"]
    or state.alert.size != AlertSize.NONE
    or state.appearance.camera_view == CameraViewChoice.DRIVER
    or state.reverse_driver_camera
  ):
    return True
  width, height = widget_size(state.customization, profile, MODE_WIDGET)
  x, y = position["x"] + center_shift, position["y"]
  if (x, y) == (154, 6) and self.rail_motion and self.rail_motion.floating and self.rail_motion.origin[0] >= 450:
    x += 30 * self.rail_motion.pair / 64
  left = x
  if slc_action_occludes(profile, state, (x, y, x + width, y + height)):
    return True
  size = max(21, _min_size(settings) + 1)
  role = FontRole.SEMI_BOLD
  mode_text = driving_mode_description(state)
  if _reduce_density(settings):
    mode_text = _concise_mode(mode_text)
  lines = [""]
  for word in mode_text.split():
    candidate = f"{lines[-1]} {word}".strip()
    if lines[-1] and self.fonts.measure(candidate, role, size).width > width - 4:
      lines.append(word)
    else:
      lines[-1] = candidate
  line_height = self.fonts.measure(lines[0], role, size).height * 1.15
  top = y + (height - len(lines) * line_height) / 2
  color = rl.Color(*rgba(state.customization, "text", profile, MODE_WIDGET))
  shadow = rl.Color(0, 0, 0, min(color.a, 180))
  for index, text in enumerate(lines):
    tx = left + (width - self.fonts.measure(text, role, size).width) / 2
    ink_top, ink_bottom = self.fonts.vertical_ink(text, role, size)
    ty = top + index * line_height + (line_height - ink_bottom + ink_top) / 2 - ink_top
    self.fonts.draw(text, role, size, tx + 1, ty + 1, shadow)
    self.fonts.draw(text, role, size, tx, ty, color)
  return True


def render_compact_clock(settings: dict, self, state, center_shift: float = 0) -> bool:
  from openpilot.starpilot.ui.appearance_preferences import CameraViewChoice
  from openpilot.starpilot.ui.onroad import clock_text
  from openpilot.starpilot.ui.onroad_customization import CLOCK_WIDGET, placement, rgba, widget_size
  from openpilot.starpilot.ui.onroad_state import AlertSize, slc_action_occludes
  from openpilot.starpilot.ui.presentation import FontRole, Profile
  from openpilot.starpilot.ui.raylib import rl

  profile = self.fonts.profile
  if profile != Profile.COMPACT:
    return False
  position = placement(state.customization, profile, CLOCK_WIDGET)
  if (
    not position["enabled"]
    or state.alert.size != AlertSize.NONE
    or state.appearance.camera_view == CameraViewChoice.DRIVER
    or state.reverse_driver_camera
  ):
    return True
  width, height = widget_size(state.customization, profile, CLOCK_WIDGET)
  size = max(23, _min_size(settings) + 3)
  role = FontRole.SEMI_BOLD
  now = self.wall_clock()
  if now is None:
    return True
  text = clock_text(now, use_24_hour=state.customization.get("clock24Hour", False))
  measured = self.fonts.measure(text, role, size)
  x = position["x"] + center_shift + (width - measured.width) / 2
  y = position["y"] + (height - measured.height) / 2
  left, right = self.fonts.horizontal_ink(text, role, size)
  top, bottom = self.fonts.vertical_ink(text, role, size)
  if slc_action_occludes(profile, state, (x + left, y + top, x + right, y + bottom)):
    return True
  color = rl.Color(*rgba(state.customization, "text", profile, CLOCK_WIDGET))
  self.fonts.draw(text, role, size, x + 1, y + 1, rl.Color(0, 0, 0, min(color.a, 180)))
  self.fonts.draw(text, role, size, x, y, color)
  return True


def render_compact_stopped_timer(settings: dict, self, state, seconds: int) -> bool:
  from openpilot.starpilot.ui.onroad_customization import STOPPED_TIMER_WIDGET
  from openpilot.starpilot.ui.onroad_state import slc_action_occludes
  from openpilot.starpilot.ui.onroad_stopped_timer import duration_color, timer_size
  from openpilot.starpilot.ui.presentation import FontRole, Profile
  from openpilot.starpilot.ui.raylib import rl

  if self.fonts.profile != Profile.COMPACT or not _reduce_density(settings):
    return False
  position = state.customization["layouts"]["compact"].get(STOPPED_TIMER_WIDGET)
  if position is None or not position["enabled"]:
    return True
  width, height = timer_size("compact")
  if slc_action_occludes(self.fonts.profile, state, (position["x"], position["y"], position["x"] + width, position["y"] + height)):
    return True

  secs = max(0, int(seconds))
  timer_txt = f"{secs // 60}:{secs % 60:02d}"
  label_txt = "STOPPED"
  label_sz = max(19, _min_size(settings) - 1)
  timer_sz = 76
  while timer_sz > 44 and self.fonts.measure(timer_txt, FontRole.BOLD, timer_sz).width > width - 16:
    timer_sz -= 2

  l_top, l_bot = self.fonts.vertical_ink(label_txt, FontRole.SEMI_BOLD, label_sz)
  t_top, t_bot = self.fonts.vertical_ink(timer_txt, FontRole.BOLD, timer_sz)
  gap = 6
  total_h = (l_bot - l_top) + gap + (t_bot - t_top)
  start_y = position["y"] + (height - total_h) / 2

  l_w = self.fonts.measure(label_txt, FontRole.SEMI_BOLD, label_sz).width
  lx = position["x"] + (width - l_w) / 2
  ly = start_y - l_top
  shadow = rl.Color(0, 0, 0, 170)
  self.fonts.draw(label_txt, FontRole.SEMI_BOLD, label_sz, lx + 2, ly + 2, shadow)
  self.fonts.draw(label_txt, FontRole.SEMI_BOLD, label_sz, lx, ly, rl.Color(255, 255, 255, 215))

  t_w = self.fonts.measure(timer_txt, FontRole.BOLD, timer_sz).width
  tx = position["x"] + (width - t_w) / 2
  ty = start_y + (l_bot - l_top) + gap - t_top
  color = rl.Color(*duration_color(secs), 255)
  self.fonts.draw(timer_txt, FontRole.BOLD, timer_sz, tx + 2, ty + 2, shadow)
  self.fonts.draw(timer_txt, FontRole.BOLD, timer_sz, tx, ty, color)
  return True


def render_now_playing_seek(settings: dict, self, rect, track) -> bool:
  from openpilot.starpilot.soloist.now_playing import elapsed_ms
  from openpilot.starpilot.ui.onroad_now_playing import PAD, TEXT, TIMES, clock_text
  from openpilot.starpilot.ui.presentation import FontRole
  from openpilot.starpilot.ui.raylib import rl

  left, right, y = rect.x + PAD, rect.x + rect.width - PAD, rect.y + 112
  rl.draw_rectangle_rounded(rl.Rectangle(left, y, right - left, 10), 1.0, 8, rl.Color(255, 255, 255, 46))
  duration = track.get("durationMs")
  if not duration:
    return True
  elapsed = min(duration, elapsed_ms(track, self.clock() * 1000) if track.get("position") else 0)
  done = (right - left) * elapsed / duration
  if done > 0:
    rl.draw_rectangle_rounded(rl.Rectangle(left, y, max(10, done), 10), 1.0, 8, TEXT)
  ts_size = max(20, _min_size(settings))
  total = clock_text(duration)
  self.fonts.draw(clock_text(elapsed), FontRole.NORMAL, ts_size, left, y + 14, TIMES)
  self.fonts.draw(total, FontRole.NORMAL, ts_size, right - self.fonts.measure(total, FontRole.NORMAL, ts_size).width, y + 14, TIMES)
  return True


def render_now_playing_elsewhere(settings: dict, self, rect, button, track, opacity, now, big) -> bool:
  from openpilot.starpilot.ui.onroad_now_playing import INK, MUTED, PLAY_R, TEXT, _speaker, _spinner, nfc
  from openpilot.starpilot.ui.presentation import FontRole
  from openpilot.starpilot.ui.raylib import rl

  if big:
    return False
  name = nfc(track.get("device") or "StarPilot")
  busy = self._busy(track, now)
  pressed = self._pressed("play_here", now)
  h = rect.height
  self._background(rect, h / 2, opacity, None)
  if pressed > 0:
    rl.draw_rectangle_rounded(rect, 1.0, 24, rl.Color(255, 255, 255, round(40 * pressed)))
  disc = rl.Vector2(rect.x + h / 2, rect.y + h / 2)
  rl.draw_circle_v(disc, PLAY_R, TEXT)
  if busy:
    _spinner(disc, 1, now, INK)
  else:
    _speaker(disc, 1.1, INK)
  width = rect.x + rect.width - 24 - (rect.x + h + 4)
  sub_size = max(20, _min_size(settings))
  self._line("Spotify is on another device", FontRole.SEMI_BOLD, 24, rect.x + h + 4, rect.y + 34, width, TEXT, "title")
  self._line(f"Tap to play on {name}", FontRole.NORMAL, sub_size, rect.x + h + 4, rect.y + 62, width, MUTED, "artist")
  return True
