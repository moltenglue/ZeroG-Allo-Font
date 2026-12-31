"""ZeroG extension hook entry points for Allo Readability Font.

Keep module import completely side-effect free; all runtime patching happens
lazily inside the declared callback functions when enabled.
"""


def on_ui_main(next_call, settings, *args, **kwargs):
  from . import allo_runtime

  allo_runtime.install_gui_fonts(settings)
  return next_call(*args, **kwargs)


def on_shared_gui_fonts(next_call, settings, *args, **kwargs):
  shared = next_call(*args, **kwargs)
  if settings.get("enabled", True):
    from . import allo_runtime

    if settings.get("allo_speed_numerals", True):
      allo_runtime.attach_speed_font(shared)
    if settings.get("onroad_contrast_boost", True):
      allo_runtime.attach_onroad_medium_font(shared)
  return shared


def on_optical_style(next_call, settings, *args, **kwargs):
  result = next_call(*args, **kwargs)
  if settings.get("enabled", True) and settings.get("allo_speed_numerals", True):
    from . import allo_runtime

    return allo_runtime.adjust_optical_style(result, *args, **kwargs)
  return result


def on_install_home(next_call, settings, *args, **kwargs):
  result = next_call(*args, **kwargs)
  if settings.get("enabled", True):
    from . import allo_runtime

    allo_runtime.patch_home_compact(settings)
  return result


def on_install_umbra(next_call, settings, *args, **kwargs):
  result = next_call(*args, **kwargs)
  if settings.get("enabled", True):
    from . import allo_runtime

    allo_runtime.patch_umbra_screens(settings)
  return result


def on_render_weather(next_call, settings, *args, **kwargs):
  if settings.get("enabled", True) and settings.get("readability_preset", "Large & Airy") != "Allo Font Only":
    from . import allo_runtime

    if allo_runtime.render_compact_weather(settings, *args, **kwargs):
      return None
  return next_call(*args, **kwargs)


def on_compact_alert(next_call, settings, *args, **kwargs):
  if settings.get("enabled", True) and (
    settings.get("mixed_case_alerts", True) or settings.get("readability_preset", "Large & Airy") != "Allo Font Only"
  ):
    from . import allo_runtime

    if allo_runtime.render_compact_alert(settings, *args, **kwargs):
      return None
  return next_call(*args, **kwargs)


def on_nav_render(next_call, settings, *args, **kwargs):
  if settings.get("enabled", True) and settings.get("readability_preset", "Large & Airy") != "Allo Font Only":
    from . import allo_runtime

    if allo_runtime.render_nav_waiting(settings, *args, **kwargs):
      return None
  return next_call(*args, **kwargs)


def on_nav_pill(next_call, settings, *args, **kwargs):
  if settings.get("enabled", True) and settings.get("readability_preset", "Large & Airy") != "Allo Font Only":
    from . import allo_runtime

    if allo_runtime.render_nav_pill(settings, *args, **kwargs):
      return None
  return next_call(*args, **kwargs)


def on_nav_card(next_call, settings, *args, **kwargs):
  if settings.get("enabled", True) and settings.get("readability_preset", "Large & Airy") != "Allo Font Only":
    from . import allo_runtime

    if allo_runtime.render_nav_card(settings, *args, **kwargs):
      return None
  return next_call(*args, **kwargs)


def on_driving_mode(next_call, settings, *args, **kwargs):
  if settings.get("enabled", True) and settings.get("readability_preset", "Large & Airy") != "Allo Font Only":
    from . import allo_runtime

    if allo_runtime.render_compact_driving_mode(settings, *args, **kwargs):
      return None
  return next_call(*args, **kwargs)


def on_clock(next_call, settings, *args, **kwargs):
  if settings.get("enabled", True) and settings.get("readability_preset", "Large & Airy") != "Allo Font Only":
    from . import allo_runtime

    if allo_runtime.render_compact_clock(settings, *args, **kwargs):
      return None
  return next_call(*args, **kwargs)


def on_stopped_timer(next_call, settings, *args, **kwargs):
  if settings.get("enabled", True) and settings.get("readability_preset", "Large & Airy") != "Allo Font Only":
    from . import allo_runtime

    if allo_runtime.render_compact_stopped_timer(settings, *args, **kwargs):
      return None
  return next_call(*args, **kwargs)


def on_now_playing_seek(next_call, settings, *args, **kwargs):
  if settings.get("enabled", True) and settings.get("readability_preset", "Large & Airy") != "Allo Font Only":
    from . import allo_runtime

    if allo_runtime.render_now_playing_seek(settings, *args, **kwargs):
      return None
  return next_call(*args, **kwargs)


def on_now_playing_elsewhere(next_call, settings, *args, **kwargs):
  if settings.get("enabled", True) and settings.get("readability_preset", "Large & Airy") != "Allo Font Only":
    from . import allo_runtime

    if allo_runtime.render_now_playing_elsewhere(settings, *args, **kwargs):
      return None
  return next_call(*args, **kwargs)
