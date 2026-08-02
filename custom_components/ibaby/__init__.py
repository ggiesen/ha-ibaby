# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The iBaby Monitor integration.

One config entry per account; one coordinator (and rtspd video bridge) per camera
on it.
"""

from __future__ import annotations

import asyncio
import logging

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady
from pyibaby import Camera, IBabyCloud

from .const import (
    CONF_CAMERAS,
    CONF_CAMID,
    CONF_CAMNAME,
    CONF_CAMTYPE,
    CONF_EMAIL,
    CONF_INIT_STRING,
    CONF_P2P_PASSWORD,
    CONF_P2P_PROVIDER,
    CONF_P2P_UID,
    CONF_PASSWORD,
    CONF_REMOTE_ACCESS,
    DEFAULT_REMOTE_ACCESS,
    REMOTE_OFF,
)
from .coordinator import IbabyConfigEntry, IbabyCoordinator

_LOGGER = logging.getLogger(__name__)

# Platforms are added here as they are implemented.
PLATFORMS: list[Platform] = [
    Platform.BUTTON,
    Platform.CAMERA,
    Platform.MEDIA_PLAYER,
    Platform.SENSOR,
    Platform.SWITCH,
]


def _camera(data: dict) -> Camera:
    """Rebuild a pyibaby Camera from a stored camera identity."""
    return Camera(
        camid=data[CONF_CAMID],
        camname=data.get(CONF_CAMNAME, ""),
        camtype=data.get(CONF_CAMTYPE, ""),
        p2p_uid=data[CONF_P2P_UID],
        p2p_provider=str(data.get(CONF_P2P_PROVIDER, "1")),
        p2p_password=data[CONF_P2P_PASSWORD],
        init_string=data.get(CONF_INIT_STRING, ""),
    )


async def _async_backfill_init_strings(hass: HomeAssistant, entry: IbabyConfigEntry) -> None:
    """Fetch the supernode init_string for cameras stored before remote access existed.

    Only runs when a remote mode is actually selected, so a LAN-only setup never
    makes a cloud call it does not need. A failure here is not fatal: the LAN
    path still works and the remote path will report the missing init_string.
    """
    cameras = entry.data[CONF_CAMERAS]
    if all(c.get(CONF_INIT_STRING) for c in cameras):
        return

    def _fetch() -> dict[str, str]:
        cloud = IBabyCloud()
        found = cloud.login(entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD])
        return {c.camid: c.init_string for c in found if c.init_string}

    try:
        by_camid = await hass.async_add_executor_job(_fetch)
    except Exception as err:  # noqa: BLE001 - best effort; remote access degrades, setup does not fail
        _LOGGER.warning("could not fetch init_string for remote access: %s", err)
        return
    updated = [
        {**c, CONF_INIT_STRING: by_camid.get(c[CONF_CAMID], c.get(CONF_INIT_STRING, ""))}
        for c in cameras
    ]
    if updated != cameras:
        hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_CAMERAS: updated})
        _LOGGER.debug(
            "backfilled init_string for %s camera(s)",
            sum(1 for c in updated if c[CONF_INIT_STRING]),
        )


async def async_setup_entry(hass: HomeAssistant, entry: IbabyConfigEntry) -> bool:
    """Set up an iBaby account: one coordinator per camera."""
    remote = entry.options.get(CONF_REMOTE_ACCESS, DEFAULT_REMOTE_ACCESS)
    if remote != REMOTE_OFF:
        await _async_backfill_init_strings(hass, entry)

    coordinators = [IbabyCoordinator(hass, entry, _camera(c)) for c in entry.data[CONF_CAMERAS]]

    # Refresh all cameras in parallel; don't block the whole account on one
    # unreachable camera, but do fail setup (and retry) if none are reachable.
    await asyncio.gather(*(c.async_refresh() for c in coordinators))
    if not any(c.last_update_success for c in coordinators):
        raise ConfigEntryNotReady(
            "no cameras reachable on the LAN" if remote == REMOTE_OFF else "no cameras reachable"
        )

    entry.runtime_data = coordinators
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_reload_entry(hass: HomeAssistant, entry: IbabyConfigEntry) -> None:
    """Changing the remote-access option changes how every session connects."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: IbabyConfigEntry) -> bool:
    """Unload the account entry, stopping every camera's bridge and session."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        for coordinator in entry.runtime_data:
            await coordinator.async_shutdown()
    return unload_ok
