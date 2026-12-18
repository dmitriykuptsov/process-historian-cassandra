#!/usr/bin/env python3
"""Create a demo sensor and send signed readings to a Process Historian API."""

import argparse
import getpass
import math
import os
import random
import sys
from datetime import datetime, timedelta, timezone

from client import PHClient


def get_or_create_sensor(client, tag, secret, is_public, create_if_missing):
    headers = {
        "Accept": "application/json",
        "Authorization": "Bearer " + client.token,
    }
    response = client.session.post(
        client.url + "/api/get_sensor_own/", json={"tag": tag}, headers=headers
    )
    response.raise_for_status()
    sensor = response.json().get("result") or {}

    if sensor:
        if sensor.get("secret") != secret:
            raise RuntimeError(
                "This tag already exists with a different secret. Choose another tag "
                "or provide its existing secret."
            )
        if is_public and not sensor.get("is_public"):
            raise RuntimeError(
                "This tag is private. Make it public in the UI or choose another tag."
            )
        return False

    if not create_if_missing:
        raise RuntimeError(
            f"Tag '{tag}' does not exist. Rerun with --create-tag to create it."
        )

    created = client.create_tag(
        tag,
        "Generated readings for UI testing",
        secret,
        ["demo", "injected"],
        is_public_read=1 if is_public else 0,
    )
    if not created:
        raise RuntimeError("Could not create the sensor tag.")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--url", default=os.getenv("HISTORIAN_URL", "http://localhost:8080"),
        help="API base URL (default: HISTORIAN_URL or http://localhost:8080)",
    )
    parser.add_argument(
        "--tag", default="demo_temperature_tag", help="Tag to create or use"
    )
    parser.add_argument("--count", type=int, default=60, help="Number of readings")
    parser.add_argument(
        "--interval", type=int, default=60,
        help="Seconds between generated readings (default: 60)",
    )
    parser.add_argument(
        "--public", action="store_true",
        help="Create the tag as publicly readable for the landing page demo",
    )
    parser.add_argument(
        "--create-tag", action="store_true",
        help="Create the tag if it does not already exist",
    )
    args = parser.parse_args()

    if args.count < 1 or args.interval < 1:
        parser.error("--count and --interval must both be positive")

    username = os.getenv("PH_USERNAME") or input("Historian username: ")
    password = os.getenv("PH_PASSWORD") or getpass.getpass("Historian password: ")
    secret = os.getenv("PH_SENSOR_SECRET") or getpass.getpass("Sensor secret: ")
    if not secret:
        parser.error("PH_SENSOR_SECRET or a sensor secret is required")

    base_url = args.url.rstrip("/")
    client = PHClient(base_url)
    try:
        if not client.open(username, password):
            raise RuntimeError("Sign-in failed; check the username and password.")

        tag_created = get_or_create_sensor(
            client, args.tag, secret, args.public, args.create_tag
        )

        end = datetime.now(timezone.utc).replace(microsecond=0)
        start = end - timedelta(seconds=(args.count - 1) * args.interval)
        readings = []
        for index in range(args.count):
            timestamp = start + timedelta(seconds=index * args.interval)
            phase = index * 2 * math.pi / max(args.count, 1)
            value = round(23 + math.sin(phase) * 2 + random.uniform(-0.25, 0.25), 2)
            readings.append({"timestamp": timestamp.timestamp() * 1000, "value": value})

        if not client.add_data_batch(args.tag, readings, secret):
            raise RuntimeError("The API did not accept the readings.")

        start_text = start.strftime("%Y-%m-%d %H:%M:%S")
        end_text = (end + timedelta(seconds=1)).strftime("%Y-%m-%d %H:%M:%S")
        stored = client.get_data(args.tag, start_text, end_text)
        if not stored or len(stored) < args.count:
            raise RuntimeError(
                f"Only {len(stored or [])} of {args.count} readings were found. "
                "Check the sensor secret and backend logs."
            )

        action = "Created and injected" if tag_created else "Injected"
        print(f"{action}; verified {len(stored)} readings for tag '{args.tag}'.")
        print(f"UTC range: {start_text} through {end_text}")
        if args.public:
            print("The tag is publicly readable; the landing page can display these points.")
    except Exception as error:
        print(f"Injection failed: {error}", file=sys.stderr)
        return 1
    finally:
        client.session.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
