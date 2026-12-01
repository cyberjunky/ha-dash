# Latest changes

## 0.1.21

### Changed
- The light has a tablet icon.
- Sensors removed: start URL, screen brightness, app version, screen on, device idle. Use the start URL text entity, the screen light, and the media player instead.
- Renamed: the permission sensors (admin, overlay, write settings) and the default password sensor, which now reads "changed (safe)" and is on when the password was changed.
- Off by default: the screen on and screen off buttons, the battery, power and charger sensors, memory and storage sensors, power save mode and speech ready.

### Breaking
- Automations that use the removed sensors must use the replacements above.

Full history: [docs/CHANGELOG-full.md](docs/CHANGELOG-full.md)
