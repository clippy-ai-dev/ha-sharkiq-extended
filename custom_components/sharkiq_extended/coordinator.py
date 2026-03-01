"""DataUpdateCoordinator for Shark IQ Extended."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from sharkiq import AylaApi, SharkIqVacuum

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .ayla_api_ext import SharkExtendedMixin
from .const import DOMAIN, LOGGER, UPDATE_INTERVAL


class SharkIqExtUpdateCoordinator(DataUpdateCoordinator[bool]):
    """Coordinator for Shark IQ Extended data updates."""

    def __init__(
        self,
        hass: HomeAssistant,
        config_entry: ConfigEntry,
        ayla_api: AylaApi,
        shark_vacs: dict[str, SharkIqVacuum],
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=UPDATE_INTERVAL),
        )
        self.ayla_api = ayla_api
        self.shark_vacs = shark_vacs
        self.config_entry = config_entry

        # Wrap each vacuum with extended capabilities
        self.extended_vacs: dict[str, SharkExtendedMixin] = {
            dsn: SharkExtendedMixin(vac) for dsn, vac in shark_vacs.items()
        }

        self._online_dsns: set[str] = set()

    def device_is_online(self, dsn: str) -> bool:
        """Check if a device is online."""
        return dsn in self._online_dsns

    async def _async_update_data(self) -> bool:
        """Fetch data from the Ayla API."""
        try:
            # Re-authenticate if needed
            if not self.ayla_api.token_expired:
                pass
            else:
                LOGGER.debug("Token expired, re-authenticating")
                await self.ayla_api.async_sign_in()

            # Get list of online devices
            devices = await self.ayla_api.async_list_devices()
            self._online_dsns = {
                d["dsn"] for d in devices if d.get("connection_status") == "Online"
            }

            # Update each vacuum's properties
            for dsn, vac in self.shark_vacs.items():
                try:
                    await vac.async_update()
                except Exception as err:
                    LOGGER.warning(
                        "Error updating vacuum %s: %s", vac.name, err
                    )

            return True

        except Exception as err:
            raise UpdateFailed(f"Error communicating with Ayla API: {err}") from err

    async def async_load_room_maps(self) -> None:
        """Load room maps for all vacuums."""
        for dsn, ext_vac in self.extended_vacs.items():
            try:
                await ext_vac.async_load_room_map()
            except Exception as err:
                LOGGER.warning(
                    "Failed to load room map for %s: %s",
                    ext_vac.vacuum.name,
                    err,
                )
