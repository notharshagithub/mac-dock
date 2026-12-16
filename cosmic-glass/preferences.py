"""Editable fields shared by the control window and supervisor."""

# Numeric fields map to (minimum, maximum, step, initial value).
NUMBERS = {
    "icon_size": (32, 128, 2, 48),
    "zoom_percent": (1, 4, .1, 2.1),
    "transparency": (.15, 1, .05, 1.0),
    "additional_distance_from_edge": (0, 100, 1, 0),
    "dock_alignment": (0, 1, .05, .5),
    "hide_delay_ms": (0, 5000, 50, 500),
    "unhide_delay_ms": (0, 5000, 50, 0),
    "hide_time_ms": (0, 2000, 25, 250),
}

SWITCHES = {
    "zoom_enabled": True,
    "pinned_only": False,
    "extend_to_edges": False,
    "show_recent_apps": False,
    "tooltips_enabled": True,
    "lock_icons": False,
    "current_workspace_only": False,
    "active_display": False,
    "show_window_count_numbers": False,
    "window_preview_thumbnails_enabled": False,
}

CHOICES = {
    "position": {
        "bottom": "Bottom", "top": "Top", "left": "Left", "right": "Right",
    },
    "hide_mode": {
        "autohide": "Slide away when idle",
        "always-on-top": "Always visible",
        "none": "Reserve space",
        "dodge-active": "Hide behind the focused window",
        "window-dodge": "Hide behind overlapping windows",
        "dodge-maximized": "Hide behind maximized windows",
    },
    "left_click_action": {
        "toggle": "Focus or minimize",
        "preview": "Choose a window if several are open",
        "cycle": "Cycle through windows",
        "most-recent": "Focus the most recent window",
    },
    "middle_click_action": {
        "new-window": "Open a new window",
        "minimize": "Minimize",
        "close-focused": "Close the focused window",
    },
}


def validate(changes):
    if not isinstance(changes, dict):
        raise ValueError("Expected a set of dock preferences.")
    for key, value in changes.items():
        if key in NUMBERS:
            lo, hi, _, _ = NUMBERS[key]
            valid = type(value) in (int, float) and lo <= value <= hi
        elif key in SWITCHES:
            valid = type(value) is bool
        elif key in CHOICES:
            valid = isinstance(value, str) and value in CHOICES[key]
        elif key == "monitor_index":
            valid = type(value) is int and value >= -1
        elif key == "monitor_connector":
            valid = value is None
        elif key == "theme":
            valid = isinstance(value, str) and 0 < len(value) < 100 and "/" not in value
        elif key == "pinned":
            valid = isinstance(value, list) and all(
                isinstance(item, str) or (
                    isinstance(item, dict) and isinstance(item.get("kind"), str)
                    and isinstance(item.get("target"), str)
                )
                for item in value
            )
        else:
            valid = False
        if not valid:
            raise ValueError(f"Invalid preference: {key}")
    return changes
