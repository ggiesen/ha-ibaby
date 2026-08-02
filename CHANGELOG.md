# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed

- `iot_class` corrected from `local_push` to `local_polling`. The integration
  reads the camera on a 30-second interval rather than being notified when state
  changes, which is what `local_polling` describes. Cosmetic - it is metadata
  shown on the integration page, not behaviour.
- Corrected the README's description of what talks to the iBaby cloud. It said
  the cloud was contacted "only at setup", which was never true of the music
  catalogue (fetched on demand, re-authenticating after its ten-minute cache
  expires) and is not true of remote access. It also did not mention that
  playing a built-in sound has the camera fetch the audio from iBaby's storage
  itself.

## [0.3.1] - 2026-08-02

### Changed

- Talk-back now opens its connection to the camera when a card negotiates the
  microphone path, rather than when you first speak. Remotely that connection
  takes 10-15 seconds to establish, so the old behaviour swallowed the start of
  every sentence and did it again after each pause. The connection is held for
  as long as a card has the microphone open.

### Fixed

- Documented remote access in the README, which 0.3.0 shipped without.

## [0.3.0] - 2026-08-02

### Added

- Remote access: reach a camera that is not on Home Assistant's network. Off by
  default, with two opt-in modes - a direct connection brokered by ThroughTek's
  servers, and a relay fallback for connections the direct path cannot solve.
  The local broadcast is always tried first, so a camera on your own network is
  unaffected. Sensors, controls, video, and talk-back all work over both modes.

### Fixed

- An unusable volume reading from the camera no longer takes down the whole
  media player - browse and transport included - instead of just leaving the
  volume slider unknown.

<!-- Releases 0.1.0 through 0.2.9 predate this changelog; see the Git history
     and the GitHub releases for what changed in them. -->
