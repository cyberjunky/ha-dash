# Latest changes

## 0.1.20

### New
- Websocket connection to the app on port 8080 (`/ws`). The app pushes changes, so the integration no longer polls.
- Media player: volume level, volume steps and mute.

### Changed
- The status is no longer polled every 30 seconds. Entities update as soon as the app reports a change.

Full history: [docs/CHANGELOG-full.md](docs/CHANGELOG-full.md)
