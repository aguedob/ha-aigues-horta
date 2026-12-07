"""Aigües de l'Horta integration."""
import logging
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .api import fetch
from .const import DOMAIN, UPDATE_INTERVAL

PLATFORMS = [Platform.SENSOR]

async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    async def update():
        try:
            return await fetch(entry.data[CONF_USERNAME], entry.data[CONF_PASSWORD])
        except Exception as err:
            raise UpdateFailed(f"No se pudieron consultar las lecturas: {type(err).__name__}") from err
    coordinator = DataUpdateCoordinator(hass, logging.getLogger(__name__), name=DOMAIN, update_method=update, update_interval=UPDATE_INTERVAL)
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id, None)
        return True
    return False
