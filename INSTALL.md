# Installing Yoto v2 in Home Assistant

Everything required to run this integration lives under **`yoto_ha2/`**. You do not need files from other folders in this repository (except the PyPI package `yoto-api`, installed automatically by Home Assistant).

## What is in this folder

```
yoto_ha2/
├── LICENSE
├── README.md
├── hacs.json                          # HACS metadata (standalone repo or monorepo)
├── custom_components/yoto_v2/         # The integration (copy this into HA)
│   ├── manifest.json                  # domain, dependencies, version
│   ├── __init__.py, config_flow.py, coordinator.py, …
│   ├── services.yaml
│   ├── strings.json, translations/
│   └── icons.json, quality_scale.yaml
└── scripts/
    ├── install_to_ha_config.sh          # Manual install helper
    ├── sync_to_repo_root.sh             # Monorepo: publish to root for HACS
    └── verify_status.py               # Dev: MQTT status check
```

## Option A — Manual install (from `yoto_ha2` only)

```bash
# From a clone of this repository:
./yoto_ha2/scripts/install_to_ha_config.sh /config
# Or copy yourself:
cp -r yoto_ha2/custom_components/yoto_v2 /path/to/ha/config/custom_components/
```

Restart Home Assistant → **Settings → Devices & services → Add integration → Yoto v2**.

## Option B — HACS (this monorepo)

HACS expects `custom_components/yoto_v2/` at the **repository root**. Canonical sources are in `yoto_ha2/`; maintainers sync before release/CI:

```bash
./yoto_ha2/scripts/sync_to_repo_root.sh
```

Then in HACS:

1. **Custom repository:** `https://github.com/cdnninja/yoto_ha` (category: Integration)
2. Install **Yoto v2** → restart HA → add integration.

## Option C — HACS (standalone `yoto_ha2` repository)

If this directory is published as its own Git repository (root = `yoto_ha2/`), HACS uses `hacs.json` and `custom_components/yoto_v2/` in this folder directly—no sync step.

## Dependency

Home Assistant installs **`yoto-api>=3.1.5`** from PyPI (see `manifest.json`). For local development against the bundled library:

```bash
pip install -e /path/to/yoto_ha/yoto_api
```

## After install

Enable debug logging if needed (see [README.md](README.md)).

## Troubleshooting: "Invalid handler specified"

This usually means Home Assistant could not load `config_flow.py`. Check **Settings → System → Logs** for a line like:

`Error occurred loading flow for integration yoto_v2: ...`

Common fixes:

1. **Correct folder** — must be `config/custom_components/yoto_v2/` (not nested under `yoto_ha2/`).
2. **Full restart** — restart HA after copying or HACS download (not just reload).
3. **Dependencies** — confirm `yoto-api>=3.1.5` installed (Settings → System → Repairs / logs). Delete `config/deps` only if logs show a broken dependency, then restart.
4. **Add "Yoto v2"** — not legacy "Yoto" (`yoto` domain is a different integration).
5. Re-copy from this repo: `./scripts/install_to_ha_config.sh /config`
