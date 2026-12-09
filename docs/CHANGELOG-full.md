# Changelog (full history)

All notable changes to the DASH Home Assistant integration (`custom_components/dash`).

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

## 0.1.22

### Changed
- The password sensor is now named Default password changed and has the safety class: it shows safe once the password is changed.
- The Android settings the app needs are named Setting ... so they sort together. They have the problem class and show OK when set correctly.

## 0.1.21

### Changed
- The light has a tablet icon.
- Sensors removed: start URL, screen brightness, app version, screen on, device idle. Use the start URL text entity, the screen light, and the media player instead.
- Renamed: the permission sensors (admin, overlay, write settings) and the default password sensor, which now reads "changed (safe)" and is on when the password was changed.
- Off by default: the screen on and screen off buttons, the battery, power and charger sensors, memory and storage sensors, power save mode and speech ready.

### Breaking
- Automations that use the removed sensors must use the replacements above.

## 0.1.20

### New
- Websocket connection to the app on port 8080 (`/ws`). The app pushes changes, so the integration no longer polls.
- Media player: volume level, volume steps and mute.

### Changed
- The status is no longer polled every 30 seconds. Entities update as soon as the app reports a change.

## 0.1.19

### New
- Media player entity: shows a web address on the screen (play), goes back to the start address (stop), and turns the screen on and off. Volume and audio streams are not supported yet.
- The media browser lists the start address, so it can be played again.

## 0.1.18

### Breaking
- The Sleep and Wake buttons and the `screen_sleep` and `screen_wake` commands are removed. Use the screen light entity to turn the screen on and off, or the Screen On and Screen Off buttons.

## 0.1.17

### New
- Screen light entity: turns the screen of the device on and off, and sets its brightness. Works with Adaptive Lighting.

## 0.1.16

### New
- Update entity for the app on the device: shows the installed app version and starts an update from Home Assistant. Not released yet; on branch `feature/update-entity`.

## 0.1.15

### New
- Screen hardware in the device info: processor, core count, CPU ABI and Android version.

### Changed
- The device MAC address is only linked when the app reports a real address, not the placeholder Android 6 uses.

## 0.1.14

### New
- Static device facts (manufacturer, model, Android version, serial number, configuration URL) are kept in the device registry.

## Earlier

### New
- DASH Home Assistant integration: sensors, binary sensors, buttons, number and text entities, services for remote commands, messages, speech and brightness.
- Screenshot entity. It takes a picture on request, keeps it for five minutes, and refreshes every five minutes only while it is in use (requested in the last 15 minutes).

## Breaking

- None so far.
