"""Shark IQ Extended vacuum entity."""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any

from sharkiq import OperatingModes, PowerModes, Properties, SharkIqVacuum

from homeassistant.components.vacuum import (
    StateVacuumEntity,
    VacuumActivity,
    VacuumEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import (
    AddConfigEntryEntitiesCallback,
    async_get_current_platform,
)
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .ayla_api_ext import SharkExtendedMixin
from .const import (
    ATTR_CLEANING_PARAMS,
    ATTR_DOCK_SENSORS,
    ATTR_FLOW_MODE,
    ATTR_MOP_ATTACHED,
    ATTR_ROOM_MAP,
    ATTR_ROOMS,
    CLEAN_TYPE_DRY,
    DOMAIN,
    FLOW_MODE_NAMES,
    LOGGER,
    OPERATING_MODE_MOP,
    OPERATING_MODE_VACUUM_AND_MOP,
)
from .coordinator import SharkIqExtUpdateCoordinator

OPERATING_STATE_MAP = {
    OperatingModes.PAUSE: VacuumActivity.PAUSED,
    OperatingModes.START: VacuumActivity.CLEANING,
    OperatingModes.STOP: VacuumActivity.IDLE,
    OperatingModes.RETURN: VacuumActivity.RETURNING,
}

# Include mop modes in the state map
try:
    OPERATING_STATE_MAP[OperatingModes.MOP] = VacuumActivity.CLEANING
    OPERATING_STATE_MAP[OperatingModes.VACCUM_AND_MOP] = VacuumActivity.CLEANING
except AttributeError:
    pass

FAN_SPEEDS_MAP = {
    "Eco": PowerModes.ECO,
    "Normal": PowerModes.NORMAL,
    "Max": PowerModes.MAX,
}

ATTR_ERROR_CODE = "last_error_code"
ATTR_ERROR_MSG = "last_error_message"
ATTR_RECHARGE_RESUME = "recharge_and_resume"


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the Shark IQ Extended vacuum."""
    coordinator: SharkIqExtUpdateCoordinator = hass.data[DOMAIN][
        config_entry.entry_id
    ]

    entities = []
    for dsn, vac in coordinator.shark_vacs.items():
        ext_vac = coordinator.extended_vacs[dsn]
        entities.append(SharkExtVacuumEntity(vac, ext_vac, coordinator))

    async_add_entities(entities)

    # Register custom services
    platform = async_get_current_platform()

    platform.async_register_entity_service(
        "clean_rooms",
        {
            "rooms": [str],
            "clean_type": str,
            "passes": int,
        },
        "async_clean_rooms_v3",
    )

    platform.async_register_entity_service(
        "set_flow_mode",
        {
            "flow_level": int,
        },
        "async_set_flow_mode_service",
    )


class SharkExtVacuumEntity(
    CoordinatorEntity[SharkIqExtUpdateCoordinator], StateVacuumEntity
):
    """Extended Shark IQ vacuum entity with V3 API support."""

    _attr_fan_speed_list = list(FAN_SPEEDS_MAP)
    _attr_has_entity_name = True
    _attr_name = None
    _attr_supported_features = (
        VacuumEntityFeature.BATTERY
        | VacuumEntityFeature.FAN_SPEED
        | VacuumEntityFeature.PAUSE
        | VacuumEntityFeature.RETURN_HOME
        | VacuumEntityFeature.START
        | VacuumEntityFeature.STATE
        | VacuumEntityFeature.STOP
        | VacuumEntityFeature.LOCATE
    )
    _unrecorded_attributes = frozenset(
        {ATTR_ROOMS, ATTR_ROOM_MAP, ATTR_DOCK_SENSORS, ATTR_CLEANING_PARAMS}
    )

    def __init__(
        self,
        sharkiq: SharkIqVacuum,
        ext_vac: SharkExtendedMixin,
        coordinator: SharkIqExtUpdateCoordinator,
    ) -> None:
        """Create a new SharkExtVacuumEntity."""
        super().__init__(coordinator)
        self.sharkiq = sharkiq
        self.ext_vac = ext_vac
        self._attr_unique_id = sharkiq.serial_number
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, sharkiq.serial_number)},
            manufacturer="Shark",
            model=self.model,
            name=sharkiq.name,
            sw_version=sharkiq.get_property_value(
                Properties.ROBOT_FIRMWARE_VERSION
            ),
        )

    @property
    def model(self) -> str:
        """Vacuum model number."""
        if self.sharkiq.vac_model_number:
            return self.sharkiq.vac_model_number
        return self.sharkiq.oem_model_number

    @property
    def is_online(self) -> bool:
        """Tell us if the device is online."""
        return self.coordinator.device_is_online(self.sharkiq.serial_number)

    @property
    def available(self) -> bool:
        """Determine if the sensor is available."""
        return self.coordinator.last_update_success and self.is_online

    @property
    def activity(self) -> VacuumActivity | None:
        """Get the current vacuum state."""
        if self.sharkiq.get_property_value(Properties.CHARGING_STATUS):
            return VacuumActivity.DOCKED
        op_mode = self.sharkiq.get_property_value(Properties.OPERATING_MODE)
        return OPERATING_STATE_MAP.get(op_mode)

    @property
    def battery_level(self) -> int | None:
        """Get the current battery level."""
        return self.sharkiq.get_property_value(Properties.BATTERY_CAPACITY)

    @property
    def fan_speed(self) -> str | None:
        """Return the current fan speed."""
        speed_level = self.sharkiq.get_property_value(Properties.POWER_MODE)
        for name, val in FAN_SPEEDS_MAP.items():
            if val == speed_level:
                return name
        return None

    # --- Standard vacuum actions ---

    async def async_start(self) -> None:
        """Start the device."""
        await self.sharkiq.async_set_operating_mode(OperatingModes.START)
        await self.coordinator.async_refresh()

    async def async_pause(self) -> None:
        """Pause the cleaning task."""
        await self.sharkiq.async_set_operating_mode(OperatingModes.PAUSE)
        await self.coordinator.async_refresh()

    async def async_stop(self, **kwargs: Any) -> None:
        """Stop the device."""
        await self.sharkiq.async_set_operating_mode(OperatingModes.STOP)
        await self.coordinator.async_refresh()

    async def async_return_to_base(self, **kwargs: Any) -> None:
        """Have the device return to base."""
        await self.sharkiq.async_set_operating_mode(OperatingModes.RETURN)
        await self.coordinator.async_refresh()

    async def async_locate(self, **kwargs: Any) -> None:
        """Cause the device to generate a loud chirp."""
        await self.sharkiq.async_find_device()

    async def async_set_fan_speed(self, fan_speed: str, **kwargs: Any) -> None:
        """Set the fan speed."""
        await self.sharkiq.async_set_property_value(
            Properties.POWER_MODE, FAN_SPEEDS_MAP.get(fan_speed.capitalize())
        )
        await self.coordinator.async_refresh()

    # --- Extended actions (V3) ---

    async def async_clean_rooms_v3(
        self,
        rooms: list[str],
        clean_type: str = CLEAN_TYPE_DRY,
        passes: int = 1,
    ) -> None:
        """Clean specific rooms using V3 API."""
        available = self.ext_vac.get_available_rooms()
        for room in rooms:
            if room not in available:
                raise ServiceValidationError(
                    translation_domain=DOMAIN,
                    translation_key="invalid_room",
                    translation_placeholders={
                        "room": room,
                        "available": ", ".join(available),
                    },
                )

        LOGGER.info(
            "Starting V3 room clean: rooms=%s, type=%s, passes=%d",
            rooms,
            clean_type,
            passes,
        )
        await self.ext_vac.async_clean_rooms_v3(rooms, clean_type, passes)
        await self.coordinator.async_refresh()

    async def async_set_flow_mode_service(self, flow_level: int) -> None:
        """Set the water flow level."""
        LOGGER.info("Setting flow mode to %d", flow_level)
        await self.ext_vac.async_set_flow_mode(flow_level)
        await self.coordinator.async_refresh()

    # --- State attributes ---

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return device state attributes."""
        attrs: dict[str, Any] = {
            ATTR_ERROR_CODE: self.sharkiq.error_code,
            ATTR_ERROR_MSG: self.sharkiq.error_text,
            ATTR_RECHARGE_RESUME: self.sharkiq.get_property_value(
                Properties.RECHARGE_RESUME
            ),
            ATTR_ROOMS: self.ext_vac.get_available_rooms(),
        }

        # Extended attributes
        mop = self.ext_vac.get_mop_plate_attached()
        if mop is not None:
            attrs[ATTR_MOP_ATTACHED] = mop

        clean_params = self.ext_vac.get_cleaning_parameters()
        if clean_params:
            attrs[ATTR_CLEANING_PARAMS] = clean_params

        dock_data = self.ext_vac.get_dock_sensor_data()
        if dock_data:
            attrs[ATTR_DOCK_SENSORS] = dock_data

        # Room map summary (names + sizes, not full polygons)
        if self.ext_vac.room_map:
            attrs[ATTR_ROOM_MAP] = {
                name: {
                    "id": info["robot_room_name"],
                    "size_m2": round(info["area_size"], 1),
                }
                for name, info in self.ext_vac.room_map.items()
            }

        return attrs
