#!/bin/bash

# ----------------------------------------
# IUP ARCADE - BLUETOOTH SPEAKER
# ----------------------------------------

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SPEAKER_FILE="$PROJECT_DIR/data/bluetooth_speaker_mac.txt"

# The speaker address is configured locally on the Pi.
if [ ! -f "$SPEAKER_FILE" ]; then
    echo "Bluetooth speaker not configured. Skipping."
    exit 0
fi

SPEAKER_MAC="$(tr -d '[:space:]' < "$SPEAKER_FILE")"

if [[ ! "$SPEAKER_MAC" =~ ^([[:xdigit:]]{2}:){5}[[:xdigit:]]{2}$ ]]; then
    echo "Invalid Bluetooth speaker address."
    exit 1
fi

if ! command -v bluetoothctl >/dev/null 2>&1; then
    echo "bluetoothctl is not installed."
    exit 1
fi

echo "Connecting to Bluetooth speaker: $SPEAKER_MAC"

# Make sure the Bluetooth controller is enabled.
bluetoothctl power on >/dev/null 2>&1 || true

CONNECTED=false

# Retry in case the Bluetooth service or speaker
# is not ready immediately after startup.
for attempt in {1..12}; do

    if bluetoothctl info "$SPEAKER_MAC" 2>/dev/null |
        grep -q "Connected: yes"; then
        CONNECTED=true
        break
    fi

    echo "Bluetooth connection attempt $attempt..."
    bluetoothctl --timeout 5 connect "$SPEAKER_MAC" \
        >/dev/null 2>&1 || true

    if bluetoothctl info "$SPEAKER_MAC" 2>/dev/null |
        grep -q "Connected: yes"; then
        CONNECTED=true
        break
    fi

    sleep 2
done

if [ "$CONNECTED" != true ]; then
    echo "Could not connect to Bluetooth speaker."
    exit 1
fi

echo "Bluetooth speaker connected."

# Select the speaker as the default audio output.
# PipeWire on Raspberry Pi OS supports pactl through
# its PulseAudio compatibility interface.
if ! command -v pactl >/dev/null 2>&1; then
    echo "pactl unavailable. Speaker connected, but audio output not selected."
    exit 1
fi

MAC_UNDERSCORES="${SPEAKER_MAC//:/_}"

for attempt in {1..12}; do

    SINK_NAME="$(
        pactl list short sinks 2>/dev/null |
            awk -v mac="$MAC_UNDERSCORES" '
                $2 ~ /^bluez_(output|sink)\./ &&
                index(toupper($2), toupper(mac)) > 0 {
                    print $2
                    exit
                }
            '
    )"

    if [ -n "$SINK_NAME" ]; then
        if pactl set-default-sink "$SINK_NAME"; then
            echo "Default audio output: $SINK_NAME"
            exit 0
        fi
    fi

    sleep 1
done

echo "Speaker connected, but Bluetooth audio output was not found."
exit 1
