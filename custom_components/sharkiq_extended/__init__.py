"""Shark IQ Extended integration for Home Assistant."""

from __future__ import annotations

from sharkiq import AylaApi, SharkIqVacuum

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from .const import CONF_EUROPE, DOMAIN, LOGGER, PLATFORMS
from .coordinator import SharkIqExtUpdateCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Shark IQ Extended from a config entry."""
    username = entry.data[CONF_USERNAME]
    password = entry.data[CONF_PASSWORD]
    europe = entry.data.get(CONF_EUROPE, True)

    ayla_api = AylaApi(
        username=username,
        password=password,
        europe=europe,
    )

    LOGGER.debug("Signing in to Ayla Networks API")
    await ayla_api.async_sign_in()

    LOGGER.debug("Fetching device list")
    device_list = await ayla_api.async_get_devices(update=True)
    shark_vacs: dict[str, SharkIqVacuum] = {
        vac.serial_number: vac for vac in device_list
    }

    device_names = [v.name for v in shark_vacs.values()]
    LOGGER.debug(
        "Found %d Shark IQ device(s): %s",
        len(device_names),
        ", ".join(device_names),
    )

    coordinator = SharkIqExtUpdateCoordinator(
        hass, entry, ayla_api, shark_vacs
    )

    # Load room maps on startup
    await coordinator.async_load_room_maps()

    # Do initial data fetch
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)

    if unload_ok:
        coordinator: SharkIqExtUpdateCoordinator = hass.data[DOMAIN].pop(
            entry.entry_id
        )
        await coordinator.ayla_api.async_sign_out()

    return unload_ok
