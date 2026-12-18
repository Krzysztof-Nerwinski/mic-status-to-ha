#!/usr/bin/env python3

import json
import logging
import os
from argparse import ArgumentParser
from dataclasses import dataclass, field
from http.client import HTTPException
from subprocess import check_output
from time import sleep
from typing import Optional
from urllib.request import Request, urlopen


@dataclass
class Config:
    ha_url: str
    ha_bearer_token: str
    ha_entity_id: str
    log_level: str = "INFO"
    ha_headers: dict = field(init=False)

    def __post_init__(self):
        if not self.ha_url:
            raise ValueError("Home Assistant URL is required")
        if not self.ha_bearer_token:
            raise ValueError("Bearer token is required")
        if not self.ha_entity_id:
            raise ValueError("Entity ID is required")
        self.ha_headers = {
            "Authorization": f"Bearer {self.ha_bearer_token}",
            "Content-Type": "application/json",
        }


def get_entity_data(config: Config) -> Optional[dict]:
    """Fetches the current state of the provided entity."""
    try:
        request = Request(f"{config.ha_url}/api/states/{config.ha_entity_id}", headers=config.ha_headers, method="GET")
        with urlopen(request, timeout=10) as response:
            response_data_str = response.read().decode("utf-8")
    except (HTTPException, OSError) as e:
        logging.error(f"Failed to fetch entity state: {e}")
        return None
    return json.loads(response_data_str)


def change_entity_data(config: Config, updated_state: dict) -> Optional[dict]:
    """Updates the state of the given entity."""
    try:
        request = Request(
            f"{config.ha_url}/api/states/{config.ha_entity_id}",
            headers=config.ha_headers,
            method="POST",
            data=json.dumps(updated_state).encode("utf-8"),
        )
        with urlopen(request, timeout=10) as response:
            response_data_str = response.read().decode("utf-8")
    except (HTTPException, OSError) as e:
        logging.error(f"Failed to update entity state: {e}")
        return None
    return json.loads(response_data_str)


def is_mic_in_use(source_outputs: list, sources: list) -> bool:
    """Returns True if any app records from a real input (not a speaker monitor)."""
    monitor_indexes = {s["index"] for s in sources if s["name"].endswith(".monitor")}
    return any(o["source"] not in monitor_indexes and not o["corked"] for o in source_outputs)


def pactl_json(*args: str) -> list:
    return json.loads(check_output(["/bin/pactl", "-f", "json", "list", *args]))


def get_mic_status() -> bool:
    """Returns True if any microphone is being recorded, and False otherwise."""
    try:
        source_outputs = pactl_json("source-outputs")
        sources = pactl_json("sources")
    except Exception as e:
        logging.error(f"Failed to get mic status: {e}")
        return False
    logging.debug(f"Recording streams: {[o['properties'].get('application.name') for o in source_outputs]}")
    return is_mic_in_use(source_outputs, sources)


def main(config: Config):
    """Monitors mic status and updates the Home Assistant entity."""
    logging.basicConfig(level=config.log_level)

    entity_data = None

    while True:
        if entity_data is None:
            entity_data = get_entity_data(config)
            if entity_data is None:
                sleep(5)
                continue
            else:
                logging.info(f"Initial entity state: {entity_data}")

        ha_mic_state_is_on = entity_data.get("state") == "on"
        mic_is_on = get_mic_status()

        if mic_is_on != ha_mic_state_is_on:
            new_state = {
                "attributes": entity_data["attributes"],
                "entity_id": config.ha_entity_id,
                "state": "on" if mic_is_on else "off"
            }
            entity_data = change_entity_data(config, new_state)
            if entity_data is None:
                sleep(5)
                continue
            logging.info(f"Changed entity state to: {entity_data}")
        else:
            logging.debug("No change in mic status")

        sleep(3)


def parse_config() -> Config:
    parser = ArgumentParser()
    parser.add_argument("--log-level", default="INFO", help="Logging level", choices=["DEBUG", "INFO"])
    args = parser.parse_args()

    return Config(
        ha_url=os.environ.get("HA_URL"),
        ha_bearer_token=os.environ.get("HA_BEARER_TOKEN"),
        ha_entity_id=os.environ.get("HA_ENTITY_ID"),
        log_level=args.log_level)


if __name__ == "__main__":
    parsed_config = parse_config()
    main(parsed_config)
