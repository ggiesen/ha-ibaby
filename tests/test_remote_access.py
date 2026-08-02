"""Remote access: the options flow, and the mode reaching every session."""

from unittest.mock import MagicMock, patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pyibaby import Camera

from custom_components.ibaby.bridge import CameraBridge
from custom_components.ibaby.const import (
    CONF_CAMERAS,
    CONF_EMAIL,
    CONF_INIT_STRING,
    CONF_PASSWORD,
    CONF_REMOTE_ACCESS,
    DOMAIN,
    REMOTE_HOLEPUNCH,
    REMOTE_OFF,
    REMOTE_RELAY,
)

CAM = Camera(
    camid="712Qacwg",
    camname="Nursery",
    camtype="M7",
    p2p_uid="FCARE-044194-DBJFD",
    p2p_provider="1",
    p2p_password="dev",
    init_string="FCARE-init",
)


async def _entry(hass: HomeAssistant) -> config_entries.ConfigEntry:
    with patch("custom_components.ibaby.config_flow.IBabyCloud") as cloud:
        cloud.return_value.login.return_value = [CAM]
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_EMAIL: "a@b.c", CONF_PASSWORD: "pw"}
        )
    return hass.config_entries.async_entries(DOMAIN)[0]


async def test_init_string_is_stored_at_config_time(hass: HomeAssistant) -> None:
    # Needed for the WAN path; capturing it at sign-in avoids a cloud round-trip
    # later, and avoids asking the user to re-add the account.
    entry = await _entry(hass)
    assert entry.data[CONF_CAMERAS][0][CONF_INIT_STRING] == "FCARE-init"


async def test_remote_access_defaults_to_local_only(hass: HomeAssistant) -> None:
    entry = await _entry(hass)
    assert entry.options.get(CONF_REMOTE_ACCESS, REMOTE_OFF) == REMOTE_OFF


async def test_options_flow_sets_the_mode(hass: HomeAssistant) -> None:
    entry = await _entry(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_REMOTE_ACCESS: REMOTE_RELAY}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_REMOTE_ACCESS] == REMOTE_RELAY


def test_bridge_passes_remote_mode_and_init_string_to_rtspd() -> None:
    # The video subprocess has to be able to follow the control session
    # off-network, or remote access would give sensors but a dead camera feed.
    bridge = CameraBridge(
        MagicMock(),
        camid=CAM.camid,
        p2p_uid=CAM.p2p_uid,
        p2p_password=CAM.p2p_password,
        init_string=CAM.init_string,
        remote=REMOTE_HOLEPUNCH,
    )
    assert bridge._remote == REMOTE_HOLEPUNCH
    assert bridge._init_string == "FCARE-init"


def test_bridge_defaults_to_local_only() -> None:
    bridge = CameraBridge(MagicMock(), camid="c", p2p_uid="u", p2p_password="p")
    assert bridge._remote == REMOTE_OFF
    assert bridge._init_string == ""
