#!/bin/bash

# Go to the project directory
cd "$(dirname "$0")" || exit 1

# Use the virtual environment if one exists
if [ -f "venv/bin/python" ]; then
    PYTHON="venv/bin/python"
elif [ -f ".venv/bin/python" ]; then
    PYTHON=".venv/bin/python"
else
    PYTHON="python3"
fi

# Start the arcade
exec "$PYTHON" frontend/main.py
