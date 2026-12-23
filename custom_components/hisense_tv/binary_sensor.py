"""Binary sensor for the Hisense TV integration: is the audio receiver on."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, SIGNAL_RECEIVER_POWER


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the binary sensor for a config entry."""
    async_add_entities([HisenseTVReceiverPowerSensor(hass, entry)])


class HisenseTVReceiverPowerSensor(BinarySensorEntity):
    """Whether the HDMI-CEC audio receiver is on.

    Inferred from messages the receiver sends, so it stays unknown until the
    TV has heard one.
    """

    _attr_has_entity_name = True
    _attr_should_poll = False
    _attr_name = "Receiver Power"
    _attr_device_class = BinarySensorDeviceClass.POWER

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry
        self._attr_unique_id = f"{DOMAIN}_{entry.entry_id}_receiver_power"

    @property
    def device_info(self) -> DeviceInfo:
        """Return the TV this sensor belongs to."""
        data = self.hass.data.get(DOMAIN, {}).get(self._entry.entry_id, {})
        info = data.get("airplay_info")
        return DeviceInfo(
            identifiers={(DOMAIN, self._entry.entry_id)},
            name=self._entry.title,
            manufacturer="Hisense",
            model=info.model if info else "Hisense TV",
        )

    async def async_added_to_hass(self) -> None:
        """Listen for the receiver state read by the media player's ADB poll."""
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass,
                SIGNAL_RECEIVER_POWER.format(self._entry.entry_id),
                self._handle_power,
            )
        )

    @callback
    def _handle_power(self, is_on: bool) -> None:
        self._attr_is_on = is_on
        self.async_write_ha_state()
