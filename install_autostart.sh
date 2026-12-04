#!/bin/bash

set -e

# Locate arcade project directory
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Create the Raspberry Pi autostart folder
AUTOSTART_DIR="$HOME/.config/autostart"

mkdir -p "$AUTOSTART_DIR"

# Create the desktop startup entry
cat > "$AUTOSTART_DIR/iup-arcade.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=IUP Arcade
Comment=Automatically start IUP Arcade
Exec=/bin/bash "$PROJECT_DIR/start_on_boot.sh"
Terminal=false
X-GNOME-Autostart-enabled=true
EOF

echo "IUP Arcade autostart installed successfully!"
echo "The arcade will launch automatically after desktop login."
