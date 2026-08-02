# iBaby Monitor (Home Assistant)

A Home Assistant custom integration for iBaby M7 / M7T baby monitors. It talks to
the camera over its native P2P (PPPP/PPCS) protocol - the same protocol the
official app uses - via the [`pyibaby`](https://gitlab.com/ggiesen/pyibaby)
library.

Out of the box everything live is local: video, audio, sensors, and control go
straight to the camera on your own network, with no cloud in that path. What
does leave your network:

- **Signing in.** Your iBaby credentials go to the iBaby cloud when you add the
  account, to enumerate the cameras on it. They are stored in the config entry
  and re-sent on the calls below.
- **The built-in music catalogue.** Fetched from the iBaby cloud on demand when
  you browse or play a built-in sound, and cached for ten minutes; each fetch
  after the cache expires signs in again.
- **Playing a built-in sound.** The camera is handed an HTTP URL and fetches the
  audio from iBaby's storage itself, so the camera makes that request even
  though Home Assistant does not.
- **[Remote access](#remote-access)**, if you turn it on. It is off by default,
  and reaching a camera off-network necessarily goes through ThroughTek's
  servers - in relay mode your video passes through them.

Nothing above applies to the live stream, the sensors, or the controls on a
local camera with remote access off, which is the default configuration.

> This repo is developed on
> [GitLab](https://gitlab.com/ggiesen/ha-ibaby) and mirrored to
> [GitHub](https://github.com/ggiesen/ha-ibaby) for HACS. File issues on
> [GitLab](https://gitlab.com/ggiesen/ha-ibaby/-/issues).

## Features

- **Camera** - live 1080p H.264 + audio, served through Home Assistant's bundled
  go2rtc (WebRTC / HLS), with snapshots.
- **Two-way audio (talk-back)** - speak to the room through the camera (see the
  caveats below; this is the most setup-sensitive feature).
- **Environment sensors** - temperature, humidity, eCO2, and TVOC, pushed by the
  camera roughly every 5 seconds.
- **Pan / tilt** - up / down / left / right as button entities.
- **Music** - play the built-in lullabies / songs / nature / stories / white
  noise as a `media_player`, with media browsing and volume control.
- **Lights / privacy** - moonlight, music-light, and privacy mode as switches.
- **Remote access** (optional, off by default) - reach a camera that is not on
  Home Assistant's network; see [Remote access](#remote-access) for the
  trade-offs.

## Requirements

- Home Assistant OS (HAOS) or Supervised, with the bundled **go2rtc** (HA
  2024.11+). The integration hands go2rtc a local RTSP URL it produces itself,
  because the HAOS-bundled go2rtc cannot exec arbitrary programs.
- An iBaby account (email + password) with at least one M7 / M7T camera.
- The cameras must be reachable on the same L2 network as Home Assistant (the
  integration discovers them by LAN broadcast).

## Installation

### HACS (recommended)

1. In HACS, add this repository as a custom repository (category: *Integration*):
   `https://github.com/ggiesen/ha-ibaby`.
2. Install **iBaby Monitor**, then restart Home Assistant.
3. Go to *Settings -> Devices & Services -> Add Integration -> iBaby Monitor* and
   sign in with your iBaby email and password.

### Manual

Copy `custom_components/ibaby/` into your Home Assistant `config/custom_components/`
directory and restart.

## How the video path works

The HAOS-bundled go2rtc is locked to `exec: allow_paths: [ffmpeg]`, so it cannot
run a Python producer directly. Instead the integration starts a small
`pyibaby.rtspd` subprocess per camera that holds one P2P session and serves it as
`rtsp://127.0.0.1:<port>/cam`; the camera entity hands that URL to go2rtc, which
ingests it and fans it out to WebRTC / HLS consumers. The control and sensor path
uses a second, lightweight P2P session, so video and control run side by side.

## Remote access

By default the integration only talks to cameras on Home Assistant's own
network: it finds them with a local broadcast, and nothing about the live path
leaves your LAN.

If Home Assistant is not on the camera's network, **a VPN into that network
(WireGuard, Tailscale) is the best answer** - the local path then works
unchanged, nothing depends on iBaby's or ThroughTek's servers staying up, and
your video never leaves infrastructure you control.

Where that is not an option, the integration can reach a camera the way the
official app does. Configure it in the integration's options:

| Mode | What it does |
| --- | --- |
| **Local network only** (default) | Broadcast discovery, nothing else. |
| **Direct connection** | Falls back to a direct path brokered by ThroughTek's servers. Media still flows straight from the camera to Home Assistant. |
| **Direct connection, with relay fallback** | Adds a ThroughTek relay for cases the direct path cannot solve. |

The local broadcast is always tried first and is cheap, so a camera on your own
network never pays for any of this.

Two things worth understanding before turning it on:

- **The direct connection does not always work.** It needs a predictable public
  address on both ends, and many home internet connections - carrier-grade NAT
  especially - do not provide one. When that is the case the camera simply stays
  unavailable unless you also enable the relay.
- **The relay carries your video through ThroughTek's servers.** That is why it
  is a separate choice rather than an automatic fallback. It is the only option
  that works when the direct path cannot be established, but if privacy is the
  reason you chose a local-first integration, use the VPN route instead.

Sensors, controls, video, and talk-back all work over both remote modes.
Connecting takes longer than on the LAN - expect around 10-15 seconds rather
than one or two.

## Two-way audio (talk-back)

Talk-back rides go2rtc's WebRTC audio backchannel. The camera speaks G.711 A-law
(PCMA) natively, and the `pyibaby.rtspd` bridge advertises an ONVIF backchannel
on its local RTSP stream, so go2rtc negotiates the return audio path
automatically - nothing to configure on the integration side.

Two things are outside the integration's control and you have to set them up:

- **HTTPS.** Browsers only grant microphone access on a secure origin, so Home
  Assistant must be reached over `https://` (your own TLS, or Nabu Casa Cloud).
- **A card with a microphone.** Home Assistant's built-in camera/WebRTC card does
  not capture the microphone yet (native two-way audio is still unmerged upstream
  as of mid-2026). Use a WebRTC card that does, such as the
  [Advanced Camera Card](https://card.camera/) or
  [AlexxIT/WebRTC](https://github.com/AlexxIT/WebRTC), set to include the
  microphone (for example `media: video,audio,microphone`). Press its
  talk/microphone button and speak; it plays out of the camera.

Treat it as experimental and test in a desktop browser first. When native
two-way audio lands in Home Assistant it should work through the standard card
with no change here.

Talk-back works over [remote access](#remote-access) too, including at the same
time as the video stream. Note that it holds a second connection to the camera
for as long as a card has the microphone path open, because establishing that
connection remotely takes 10-15 seconds and doing it when you press talk would
swallow your first few words.

## Branching

`master` is the primary branch.

## Licence

[MPL-2.0](LICENSE).
