#!/bin/bash

# ----------------------------------------
# IUP ARCADE - AUTOMATIC STARTUP
# ----------------------------------------

# Locate the arcade project directory
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Move into the project directory
cd "$PROJECT_DIR" || exit 1

# Connect Bluetooth speaker and select audio output
bash ./bluetooth_speaker.sh

# Launch the arcade even if Bluetooth is unavailable
exec bash ./launch.sh
