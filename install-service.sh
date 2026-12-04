#!/bin/bash

set -e

cd "$(dirname "$0")"

PROJECT_PATH="$(pwd)"

mkdir -p ~/.config/systemd/user
mkdir -p ~/.config/autostart

sed "s|ARCADE_PATH|$PROJECT_PATH|g" arcade.service \
    > ~/.config/systemd/user/arcade.service

chmod +x launch.sh

cat > ~/.config/autostart/arcade.desktop <<'EOF'
[Desktop Entry]
Type=Application
Name=Arcade System
Exec=/bin/sh -c "systemctl --user import-environment DISPLAY WAYLAND_DISPLAY XAUTHORITY XDG_RUNTIME_DIR; systemctl --user start arcade.service"
Terminal=false
EOF

systemctl --user daemon-reload

echo "Arcade automatic startup installed!"
