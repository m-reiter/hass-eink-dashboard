# Copyright 2026 Andreas Schneider
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
# implied. See the License for the specific language governing
# permissions and limitations under the License.

"""Tests for per-type waste icons and row icon styles."""

from __future__ import annotations

import datetime as dt
from unittest.mock import MagicMock, patch

from custom_components.eink_dashboard.svg_render import render_widget_svg
from custom_components.eink_dashboard.waste_icons import (
    inject_waste_icons,
)
from tests.helpers import make_config, render_to_image
from tests.test_render_waste_schedule import (
    _PATCH_NOW,
    _TODAY,
    MOCK_WASTE_SCHEDULE_STATES,
)

_WIDGET_DEFAULTS: dict[str, object] = {
    "type": "waste_schedule",
    "entity": "sensor.waste_collection",
    "entries": [
        {"attribute": "Restmuell", "label": "Restmüll"},
        {"attribute": "Biotonne", "label": "Bio"},
    ],
    "x": 0,
    "y": 0,
    "w": 400,
    "h": 112,
}

# Icon map as the render entry points would inject it (alias and
# raw keys; Papier intentionally absent → trash-can fallback).
_WASTE_ICONS = {
    "sensor.waste_collection": {
        "Restmuell": "mdi:newspaper-variant-outline",
        "Biotonne": "mdi:leaf",
    }
}


class TestWasteCustomIcons:
    """use_custom_icons pulls per-type icons from the render config."""

    def _widget(self, **overrides: object) -> dict[str, object]:
        base = dict(_WIDGET_DEFAULTS)
        base.update(overrides)
        return base

    def _render(
        self,
        *,
        with_icons: bool = True,
        **widget_overrides: object,
    ):
        """Render with/without the injected icon map."""
        config = make_config(
            {
                "width": 400,
                "height": 300,
                "states": MOCK_WASTE_SCHEDULE_STATES,
            }
        )
        if with_icons:
            config["waste_icons"] = _WASTE_ICONS
        widget = self._widget(**widget_overrides)
        with patch(_PATCH_NOW, wraps=dt.date) as mock_dt:
            mock_dt.today.return_value = _TODAY
            return render_to_image([widget], config)

    def test_custom_icons_change_row_icons(self) -> None:
        # With the checkbox on and icons injected, the rendered
        # image differs from the generic trash-can render.
        plain = self._render(use_custom_icons=True)
        trash_only = self._render(use_custom_icons=True, with_icons=False)
        assert plain != trash_only

    def test_use_custom_icons_off_keeps_trash_can(self) -> None:
        # Without the checkbox, injected icons are ignored: the
        # render is byte-identical to a render without any icon
        # map.
        with_icons = self._render()
        without = self._render(with_icons=False)
        assert with_icons == without

    def test_types_without_icon_keep_trash_can(self) -> None:
        # The third entry's type has no customize entry in the
        # injected map: its icon region renders identically to the
        # generic trash-can render, while the first row's icon
        # region differs.
        three_entries = [
            {"attribute": "Restmuell", "label": "Restmüll"},
            {"attribute": "Biotonne", "label": "Bio"},
            {"attribute": "Papier", "label": "Papier"},
        ]
        with_icons = self._render(
            use_custom_icons=True,
            entries=list(three_entries),
            h=168,
        )
        generic = self._render(
            use_custom_icons=True,
            with_icons=False,
            entries=list(three_entries),
            h=168,
        )
        assert with_icons.crop((0, 112, 60, 168)).tobytes() == (
            generic.crop((0, 112, 60, 168)).tobytes()
        )
        assert with_icons.crop((0, 0, 60, 56)).tobytes() != (
            generic.crop((0, 0, 60, 56)).tobytes()
        )


class TestWasteIconStyles:
    """icon_style_normal / icon_style_urgent row circle styles."""

    def _render(self, **widget_overrides: object):
        widget = {
            "type": "waste_schedule",
            "entity": "sensor.waste_collection",
            "entries": list(_WIDGET_DEFAULTS["entries"]),
            "x": 0,
            "y": 0,
            "w": 400,
            "h": 112,
            **widget_overrides,
        }
        config = {
            "width": 400,
            "height": 300,
            "states": MOCK_WASTE_SCHEDULE_STATES,
        }
        with patch(_PATCH_NOW, wraps=dt.date) as mock_dt:
            mock_dt.today.return_value = _TODAY
            return render_to_image([widget], config)

    def test_defaults_match_legacy_behavior(self) -> None:
        # Defaults (urgent filled, normal outlined) reproduce the
        # pre-option rendering: the rendered SVG is identical to a
        # widget without the style fields.
        legacy = {
            "type": "waste_schedule",
            "entity": "sensor.waste_collection",
            "entries": list(_WIDGET_DEFAULTS["entries"]),
            "x": 0,
            "y": 0,
            "w": 400,
            "h": 112,
        }
        styled = {
            **legacy,
            "icon_style_normal": "outlined",
            "icon_style_urgent": "filled",
        }
        with patch(_PATCH_NOW, wraps=dt.date) as mock_dt:
            mock_dt.today.return_value = _TODAY
            svg_plain = render_widget_svg(
                legacy,
                {
                    "width": 400,
                    "height": 300,
                    "states": MOCK_WASTE_SCHEDULE_STATES,
                },
            )
            svg_styled = render_widget_svg(
                styled,
                {
                    "width": 400,
                    "height": 300,
                    "states": MOCK_WASTE_SCHEDULE_STATES,
                },
            )
        assert svg_plain == svg_styled

    def test_none_style_changes_icon_rendering(self) -> None:
        # icon_style "none" on both styles: no circle behind the
        # glyphs; the render differs from the default.
        both_none = self._render(
            icon_style_normal="none",
            icon_style_urgent="none",
        )
        default = self._render()
        assert both_none.tobytes() != default.tobytes()

    def test_normal_style_urgent_default(self) -> None:
        # icon_style_normal alone: the URGENT row keeps its
        # default filled circle, the normal row switches — the
        # render differs from the default and from both-none.
        normal_none = self._render(icon_style_normal="none")
        default = self._render()
        assert normal_none.tobytes() != default.tobytes()


class TestInjectWasteIcons:
    """inject_waste_icons copies customize icons into the config."""

    def _run(
        self,
        customize: object,
        *,
        use_custom_icons: bool = True,
        config_entry_id: str | None = "cfg1",
    ) -> dict:
        """Run the injection with a faked registry/config entry."""
        hass = MagicMock()
        entry = MagicMock()
        entry.config_entry_id = config_entry_id
        registry = MagicMock()
        registry.async_get.return_value = entry
        config_entry = MagicMock()
        config_entry.options = {"customize": customize}
        hass.config_entries.async_get_entry.return_value = config_entry
        widgets = [
            {
                "type": "waste_schedule",
                "entity": "sensor.waste",
                **({"use_custom_icons": True} if use_custom_icons else {}),
            }
        ]
        config: dict = {}
        with patch(
            "homeassistant.helpers.entity_registry.async_get",
            return_value=registry,
        ):
            inject_waste_icons(hass, widgets, config)
        return config

    def test_builds_alias_and_raw_keys(self) -> None:
        config = self._run(
            {
                "Altpapier-Abholung": {
                    "alias": "Altpapier",
                    "icon": "mdi:newspaper",
                }
            }
        )
        assert config["waste_icons"]["sensor.waste"] == {
            "Altpapier": "mdi:newspaper",
            "Altpapier-Abholung": "mdi:newspaper",
        }

    def test_first_customize_entry_wins_alias_collision(self) -> None:
        config = self._run(
            {
                "TypeA": {"alias": "Same", "icon": "mdi:a"},
                "TypeB": {"alias": "Same", "icon": "mdi:b"},
            }
        )
        icons = config["waste_icons"]["sensor.waste"]
        assert icons["Same"] == "mdi:a"  # first hit wins
        assert icons["TypeA"] == "mdi:a"
        assert icons["TypeB"] == "mdi:b"  # raw key keeps own icon

    def test_skips_types_without_icon(self) -> None:
        config = self._run({"Biotonne": {"alias": "Bio"}})
        assert "waste_icons" not in config

    def test_skips_without_checkbox(self) -> None:
        config = self._run(
            {"Biotonne": {"icon": "mdi:leaf"}},
            use_custom_icons=False,
        )
        assert "waste_icons" not in config

    def test_skips_yaml_sensors_without_config_entry(self) -> None:
        config = self._run(
            {"Biotonne": {"icon": "mdi:leaf"}},
            config_entry_id=None,
        )
        assert "waste_icons" not in config
