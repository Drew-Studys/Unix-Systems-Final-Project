#!/bin/bash

# Locate the arcade project directory
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Move into the project directory
cd "$PROJECT_DIR" || exit 1

# Start the arcade using the existing launcher
exec bash ./launch.sh
