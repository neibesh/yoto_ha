# Yoto v2 (Home Assistant)

Async Home Assistant integration for Yoto players using **yoto-api 3.x** and MQTT status updates per [Yoto player status documentation](https://yoto.dev/players-mqtt/getting-player-status/).

This is a parallel integration (`yoto_v2` domain) to the legacy `yoto` integration. You can run both during testing; remove the old integration when you are satisfied.

## Install via HACS

1. Install [HACS](https://hacs.xyz/docs/use/download/download/).
2. **HACS → Integrations → ⋮ → Custom repositories**
   - Repository: `https://github.com/cdnninja/yoto_ha`
   - Category: **Integration**
3. **HACS → Integrations** → search **Yoto v2** → Download → Restart Home Assistant.
4. **Settings → Devices & services → Add integration → Yoto v2** → complete device-code login in your browser.

The integration is installed from `custom_components/yoto_v2/` at the repository root (kept in sync with this folder).

## Features

Same surface as the legacy integration:

- Media player: play/pause/stop, seek, volume, browse library
- Sensors: battery, temperature, illuminance (non-Mini), Wi‑Fi, diagnostics
- Binary sensors: online, charging, day mode, Bluetooth, sleep timer, night light
- Config: day/night times, brightness, max volume, ambient colours, alarms
- Service: `yoto_v2.update` to force a refresh

Telemetry uses MQTT `data/events` for playback and requests `command/status/request` so the player publishes `data/status` (battery, etc.), with a 5‑minute REST poll for offline detection.

## Debug logging

```yaml
logger:
  default: warning
  logs:
    custom_components.yoto_v2: debug
    yoto_api: debug
```

## Development

Canonical sources live in `yoto_ha2/custom_components/yoto_v2/`. After edits, sync to the repo root:

```bash
rsync -a yoto_ha2/custom_components/yoto_v2/ custom_components/yoto_v2/
```

Optional local library during development:

```bash
pip install -e ./yoto_api
```

## License

MIT
