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

"""Per-type waste icons from the waste_collection_schedule integration.

The integration stores one icon per waste type in the config
entry's ``customize`` options (keyed by the raw source type
name).  This module copies those icons into the render config so
the waste-schedule widget can draw each row's type icon without
knowing the integration's internals.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .const import WidgetType

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant


def inject_waste_icons(
    hass: HomeAssistant,
    widget_list: list[dict[str, Any]],
    config: dict[str, Any],
) -> None:
    """Copy per-type icons from the integration into the render config.

    For every waste_schedule widget with ``use_custom_icons`` set,
    resolves the sensor's config entry via the entity registry and
    reads its ``customize`` options (a mapping of raw source type
    name to ``{alias, icon, show, ...}``).  Builds
    ``config["waste_icons"] = {entity_id: {alias-or-type: icon}}``
    so the widget can pick each row's icon at render time.  Both
    the alias and the raw type name are registered under the first
    customize entry claiming them.

    Sensors without a config entry (YAML-configured integration)
    and types without an icon are skipped — the widget keeps its
    generic trash-can fallback.  Runs synchronously: registry and
    config-entry reads are safe on the event loop, and the render
    itself happens later in an executor job.

    Args:
        hass: Home Assistant instance.
        widget_list: Widget config dicts to scan.
        config: Display config dict to inject into (mutated).
    """
    from homeassistant.helpers import entity_registry as er

    icons: dict[str, dict[str, str]] = {}
    for widget in widget_list:
        if widget.get("type") != WidgetType.WASTE_SCHEDULE:
            continue
        if not widget.get("use_custom_icons"):
            continue
        entity_id = str(widget.get("entity") or "")
        if not entity_id or entity_id in icons:
            continue
        registry = er.async_get(hass)
        entry = registry.async_get(entity_id)
        if entry is None or not entry.config_entry_id:
            continue
        config_entry = hass.config_entries.async_get_entry(
            entry.config_entry_id
        )
        if config_entry is None:
            continue
        customize = (config_entry.options or {}).get("customize") or {}
        if not isinstance(customize, dict):
            continue
        type_icons: dict[str, str] = {}
        for raw_type, cfg in customize.items():
            if not isinstance(cfg, dict):
                continue
            icon = cfg.get("icon")
            if not icon:
                continue
            alias = str(cfg.get("alias") or raw_type)
            type_icons.setdefault(alias, str(icon))
            type_icons.setdefault(str(raw_type), str(icon))
        if type_icons:
            icons[entity_id] = type_icons
    if icons:
        config["waste_icons"] = icons
