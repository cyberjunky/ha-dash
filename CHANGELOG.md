# Latest changes

## 0.3.0

### New
- Camera entity for devices that report the camera capability (iOS DASH App): live picture and on/off control.
- Binary sensor "Motion in the room" for devices with a camera.
- Switch "Web interface" to turn the control page of the app on or off. The API keeps working.
- iOS sensors: thermal state, audio state, tilt, acceleration and last motion. Binary sensors: near the screen, screen kept awake and Ethernet connected.
- Diagnostic binary sensors "Page loaded", "App in foreground" and "On placeholder page". They report once the DASH App sends page status.

### Changed
- Device info shows the DASH App version for iOS devices, and the iOS version as hardware version.
- The IoT class is local push, because the status arrives over the WebSocket. The manifest has links to the documentation and the issue tracker.
- Diagnostics download for the config entry. Passwords, tokens, device IDs and addresses are redacted.
- Entities that only the Android app has are no longer created for iOS devices: the screenshot, the Open Android settings button, and the Android-only sensors and permission sensors.
- Remote buttons other than Load start URL, Screen On and Screen Off are in Configuration. Screen On and Screen Off are off by default, and so is Brightness for new installs.
### Fixed
- The WebSocket no longer loops when the app sends repeated Digest challenges.
- The camera entity starts correctly.
- The screenshot entity no longer fails on iOS devices.

### Breaking
- Authentication uses Digest (SHA-256) instead of sending the password in a header. Needs a DASH App with Digest support: DashPort 0.2.2 or later on Android, DASH iOS 0.1.1 or later. Older versions no longer connect.

## 0.2.0

### Changed
- The device takes the screen name set in the DashPort settings as its name in Home Assistant. Existing entity IDs stay the same.

Full history: [docs/CHANGELOG-full.md](docs/CHANGELOG-full.md)
