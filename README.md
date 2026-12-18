# Microphone status to Home Assistant synchronizer

This is a simple Python script that synchronizes the status of a microphone inside Linux OS
with Home Assistant.
It reports the microphone as used when any application records from any input device
(`pactl list source-outputs`; recordings of speaker monitors are ignored) and sends it to Home Assistant
using a REST API call.

# Configuration

## Home Assistant configuration

1. Create long-lived access token for your
   account: https://developers.home-assistant.io/docs/auth_api/#making-authenticated-requests
2. Create helper boolean input that will represent microphone status: https://www.home-assistant.io/integrations/input_boolean/

## Requirements

`pactl` 16 or newer (JSON output), from `pulseaudio-utils` (works with PipeWire too).

## Systemd Service Configuration

To start the script on system startup, follow these steps:

1. Copy example file by removing `.example` from its name:
   ```bash
   cp mic-status-to-ha.service.example mic-status-to-ha.service
   ```

2. Change the script path in `ExecStart`.

3. Create `~/.config/mic-status-to-ha.env` with `HA_URL`, `HA_BEARER_TOKEN` and `HA_ENTITY_ID` (one `NAME=value` per line),
   make it private with `chmod 600 ~/.config/mic-status-to-ha.env`, and move the unit to the user directory:
   ```bash
   mv mic-status-to-ha.service ~/.config/systemd/user/
   ```

4. Reload systemd user service:
   ```bash
   systemctl --user daemon-reload
   ```

5. Enable the service to start on boot:
   ```bash
   systemctl --user enable mic-status-to-ha.service
   ```

6. Start the service:
   ```bash
   systemctl --user start mic-status-to-ha.service
   ```

7. Verify the status of the service using:
   ```bash
   systemctl --user status mic-status-to-ha.service
   ```

# Running the script manually

Export all required variables to environment and run the script:
```bash
export HA_URL=
export HA_BEARER_TOKEN=
export HA_ENTITY_ID=
python3 mic-status-to-ha.py
```

# Tests

```bash
python3 -m unittest test_mic_status
```
