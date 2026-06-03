#!/usr/bin/env python3
"""Verify MQTT status push (Yoto docs flow) using yoto-api 3.x.

Usage:
  export YOTO_REFRESH_TOKEN=...
  python yoto_ha2/scripts/verify_status.py
"""

from __future__ import annotations

import asyncio
import os
import sys

# Allow running from repo root without installing yoto_api
_REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, os.path.join(_REPO_ROOT, "yoto_api"))

from yoto_api import YotoClient  # noqa: E402

CLIENT_ID = "KFLTf5PCpTh0yOuDuyQ5C3LEU9PSbult"


async def main() -> None:
    token = os.environ.get("YOTO_REFRESH_TOKEN")
    if not token:
        print("Set YOTO_REFRESH_TOKEN to your OAuth refresh token.", file=sys.stderr)
        sys.exit(1)

    async with YotoClient(CLIENT_ID) as client:
        client.set_refresh_token(token)
        await client.refresh()
        if not client.players:
            print("No players on account.", file=sys.stderr)
            sys.exit(1)

        player_id = next(iter(client.players))
        seen_status: list[str] = []

        async def on_update(player):
            batt = player.status.battery_level_percentage
            print(f"update: {player.id} battery={batt} online={player.status.is_online}")
            seen_status.append("ok")

        await client.connect_events([player_id], on_update=on_update)
        print(f"Connected MQTT for {player_id}; requesting status push...")
        await client.request_status_push(player_id)
        await asyncio.sleep(3)
        await client.disconnect_events()

    if not seen_status:
        print("No MQTT status received — check player is online.", file=sys.stderr)
        sys.exit(1)
    print("Status push OK.")


if __name__ == "__main__":
    asyncio.run(main())
