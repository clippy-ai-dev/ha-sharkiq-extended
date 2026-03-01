"""Select entities for Shark IQ Extended (flow mode)."""

from __future__ import annotations

from typing import Any

from sharkiq import SharkIqVacuum

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, FLOW_MODE_NAMES, LOGGER
from .coordinator import SharkIqExtUpdateCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Shark IQ Extended select entities."""
    coordinator: SharkIqExtUpdateCoordinator = hass.data[DOMAIN][
        config_entry.entry_id
    ]

    entities = []
    for dsn, vac in coordinator.shark_vacs.items():
        ext_vac = coordinator.extended_vacs[dsn]
        # Only add flow mode selector if mop is available
        mop_attached = ext_vac.get_mop_plate_attached()
        entities.append(
            SharkFlowModeSelect(vac, ext_vac, coordinator)
        )

    async_add_entities(entities)


class SharkFlowModeSelect(
    CoordinatorEntity[SharkIqExtUpdateCoordinator], SelectEntity
):
    """Select entity for water flow mode."""

    _attr_has_entity_name = True
    _attr_name = "Water Flow"
    _attr_icon = "mdi:water"
    _attr_options = list(FLOW_MODE_NAMES.values())

    def __init__(
        self,
        sharkiq: SharkIqVacuum,
        ext_vac: Any,
        coordinator: SharkIqExtUpdateCoordinator,
    ) -> None:
        """Initialize the select entity."""
        super().__init__(coordinator)
        self.sharkiq = sharkiq
        self.ext_vac = ext_vac
        self._attr_unique_id = f"{sharkiq.serial_number}_flow_mode"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, sharkiq.serial_number)},
        )

    @property
    def current_option(self) -> str | None:
        """Return the current flow mode."""
        # Try to read from properties
        val = self.sharkiq.properties_full.get("Flow_Mode", {}).get("value")
        if val is not None:
            return FLOW_MODE_NAMES.get(int(val), "Off")
        return "Off"

    async def async_select_option(self, option: str) -> None:
        """Set the flow mode."""
        # Reverse lookup
        level = next(
            (k for k, v in FLOW_MODE_NAMES.items() if v == option),
            0,
        )
        LOGGER.info("Setting flow mode to %s (%d)", option, level)
        await self.ext_vac.async_set_flow_mode(level)
        await self.coordinator.async_refresh()
