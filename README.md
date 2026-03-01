# ha-sharkiq-extended

Extended [Shark IQ](https://www.home-assistant.io/integrations/sharkiq/) integration for [Home Assistant](https://www.home-assistant.io/) — room-level cleaning via the V3 API, mop/flow control, and map rendering.

## Why?

The built-in `sharkiq` integration works well for basic control, but newer Shark robots (RV28xx series with LiDAR) use a different API for room cleaning (`SET_AreasToClean_V3` with JSON payloads) and support mopping with flow control. This custom component adds:

- 🗺️ **Room map** — downloads and parses `Mobile_App_Room_Definition` (JSON with room polygons)
- 🧹 **Mop & Vacuum+Mop modes** — exposes `OperatingModes.MOP` (7) and `VACUUM_AND_MOP` (8)
- 💧 **Flow control** — `SET_Flow_Mode` for water level during mopping
- 🏠 **Room cleaning V3** — JSON-based `SET_AreasToClean_V3` with room IDs, floor ID, clean type, and pass count
- 📊 **Extended attributes** — mop plate attached, dock sensor data, cleaning parameters, tank levels

## Compatibility

Tested with:
- Shark RV2820AWFB-EU (LiDAR, mop support)

Should work with other Shark robots using the Ayla Networks cloud API. Older models that use the legacy `Areas_To_Clean` property may work with reduced functionality.

## Installation

### HACS (recommended)

1. Open HACS → Integrations → ⋮ → Custom repositories
2. Add `clippy-ai-dev/ha-sharkiq-extended` as an Integration
3. Install **Shark IQ Extended**
4. Restart Home Assistant
5. Add the integration via Settings → Devices & Services

### Manual

1. Copy `custom_components/sharkiq_extended/` to your `config/custom_components/` directory
2. Restart Home Assistant
3. Add the integration via Settings → Devices & Services

## Configuration

Add via the UI: **Settings → Devices & Services → Add Integration → Shark IQ Extended**

You'll need your SharkClean app credentials (email + password).

> **Note:** If you have the built-in `sharkiq` integration enabled, disable it first to avoid conflicts.

## Services

### `sharkiq_extended.clean_rooms`

Clean specific rooms with V3 API support.

```yaml
action: sharkiq_extended.clean_rooms
data:
  rooms:
    - "Hallway"
    - "Kitchen"
  clean_type: "dry"    # "dry" or "wet"
  passes: 1            # number of cleaning passes
target:
  entity_id: vacuum.sharkira
```

### `sharkiq_extended.set_flow_mode`

Set the water flow level for mopping.

```yaml
action: sharkiq_extended.set_flow_mode
data:
  flow_level: 1  # 0 = off, 1 = low, 2 = medium, 3 = high
target:
  entity_id: vacuum.sharkira
```

## Architecture

```
SharkClean app credentials
    → Auth0 (logineu.sharkninja.com) → OAuth tokens
    → Ayla Networks sign-in → Ayla access token
    → Device properties API (ads-eu.aylanetworks.com)
        ├── GET_* properties → device state (battery, mode, errors)
        ├── SET_* properties → control (operating mode, power, flow, rooms)
        └── File properties → maps (room definitions, floor images, zones)
```

## Development

```bash
# Clone
git clone https://github.com/clippy-ai-dev/ha-sharkiq-extended.git
cd ha-sharkiq-extended

# Set up dev environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements_dev.txt
```

## Credits

Built on top of the excellent work by:
- [@ajmarks](https://github.com/ajmarks/sharkiq) — original sharkiq SDK
- [@JeffResc](https://github.com/sharkiqlibs/sharkiq) — maintained fork used by HA core
- Home Assistant [sharkiq integration](https://github.com/home-assistant/core/tree/dev/homeassistant/components/sharkiq) maintainers

## License

MIT
