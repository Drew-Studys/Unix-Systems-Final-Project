# IUP Arcade | Unix Systems Final Project

A custom retro arcade machine powered by a Raspberry Pi 5 and Raspberry Pi OS. This project combines Unix systems administration, Python game development, Bash scripting, database management, and custom hardware design into a standalone arcade experience.

**Course:** CMSC 362 — Unix Systems  
**University:** Indiana University of Pennsylvania  
**Semester:** Fall 2026

## Project Overview

The objective of this project is to design and develop a functional tabletop arcade machine using Raspberry Pi hardware and a Linux-based operating system.

Rather than relying on traditional emulation software, the arcade utilizes a custom Python-based game library, graphical user interface, and persistent player database.

## Features

- Custom arcade game selection menu
- Six playable arcade games
- Player registration and profile selection
- Guest mode
- Persistent high scores and personal bests
- Leaderboards and achievement system
- Background music and sound effects
- Configurable user settings
- Numeric keypad and joystick input support
- Automatic application startup
- Automated Bluetooth speaker connectivity
- Custom-designed 3D-printed enclosure

## Available Games

| Game | Description |
|---|---|
| Snake | Collect food and grow while avoiding collisions. |
| Pac-Man | Navigate a maze while collecting pellets and avoiding enemies. |
| Pong | Classic paddle-and-ball gameplay. |
| Galaga | Control a spaceship and battle enemy waves. |
| Tetris | Arrange falling blocks and clear completed lines. |
| 2048 | Merge matching numbered tiles to increase your score. |

## Hardware

The arcade machine was designed around the following components:

- Raspberry Pi 5
- 7-inch HDMI display
- Raspberry Pi power supply
- Cooling system
- USB numeric keypad
- Custom joystick assembly
- Bluetooth speaker
- Custom 3D-printed enclosure designed using Autodesk Fusion 360

The arcade software can also operate independently on a development computer without the physical enclosure.

## Technologies Used

| Technology | Purpose |
|---|---|
| Raspberry Pi OS | Linux-based operating system |
| Python | Application and game development |
| Pygame | Graphics, audio, and input handling |
| SQLite | Persistent database management |
| JSON | Local configuration and player sessions |
| Bash | System automation and application launching |
| Git and GitHub | Version control and collaboration |
| Autodesk Fusion 360 | Computer-aided hardware design |
| 3D Printing | Physical enclosure manufacturing |

## Repository Structure

```
Unix-Systems-Final-Project/
├── frontend/
│   ├── main.py
│   ├── welcome.py
│   ├── login.py
│   ├── register.py
│   ├── profiles.py
│   ├── leaderboard_screen.py
│   ├── achievements.py
│   ├── settings.py
│   ├── snake.py
│   ├── pacman.py
│   ├── pong.py
│   ├── galaga.py
│   ├── tetris.py
│   └── 2048.py
├── backend/
│   ├── database.py
│   ├── players.py
│   ├── scores.py
│   ├── snake_achievements.py
│   └── audio.py
├── arcade_audio_mp3/
├── hardware/
├── docs/
├── retropie/
├── theme/
├── bluetooth_speaker.sh
├── install_autostart.sh
├── start_on_boot.sh
├── launch.sh
├── requirements.txt
└── README.md
```

## Installation

### 1. Install System Dependencies

On Raspberry Pi OS with a graphical desktop environment:

```bash
sudo apt update
sudo apt install -y git python3 python3-venv python3-pip
```

### 2. Clone the Repository

```bash
git clone https://github.com/Drew-Studys/Unix-Systems-Final-Project.git

cd Unix-Systems-Final-Project
```

### 3. Create a Python Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 5. Launch the Arcade

```bash
bash launch.sh
```

The launch script automatically detects the Python virtual environment and executes the main arcade application.

To start from the welcome screen instead:

```bash
venv/bin/python frontend/welcome.py
```

## Controls

The arcade supports keyboard and numeric keypad input.

| Action | Keyboard | Numpad |
|---|---|---|
| Navigate Up | Up Arrow | 8 |
| Navigate Down | Down Arrow | 2 |
| Back from Game Menu | Left Arrow | 4 |
| Select | Enter / Space | 5 |
| Exit / Return | Escape | 0 (in games) |

Individual games contain their own gameplay controls.

## Automatic Startup

The arcade can be configured to automatically launch after logging into the Raspberry Pi desktop environment.

```bash
bash install_autostart.sh
```

This creates a desktop startup entry located at:

```
~/.config/autostart/iup-arcade.desktop
```

To disable automatic startup:

```bash
rm -f ~/.config/autostart/iup-arcade.desktop
```

## Bluetooth Audio

The project includes a Bash script responsible for connecting to a Bluetooth speaker and selecting the appropriate audio output.

Install the necessary utilities if they are not already available:

```bash
sudo apt install -y bluez pulseaudio-utils
```

After pairing and trusting the speaker, create a local configuration file containing its Bluetooth MAC address.

```bash
mkdir -p data

nano data/bluetooth_speaker_mac.txt
```

Test the connection using:

```bash
bash bluetooth_speaker.sh
```

If the Bluetooth speaker is unavailable, the automatic startup sequence will continue launching the arcade.

## System Architecture

```
Raspberry Pi 5
      |
Raspberry Pi OS
      |
Desktop Autostart
      |
start_on_boot.sh
      |
      +---- Bluetooth Audio
      |
   launch.sh
      |
 Python / Pygame Frontend
      |
      +---- Game Library
      +---- Player Profiles
      +---- Leaderboards
      +---- Achievements
      +---- Settings
      |
 Python Backend
      |
 SQLite Database / JSON
```

## Database and Data Persistence

The arcade utilizes SQLite to maintain persistent information between sessions.

Stored information includes:

- Player accounts
- Game scores
- Personal records
- Leaderboards
- Unlocked achievements

JSON files are used to maintain application settings and active player sessions.

Runtime data is stored locally within the `data/` directory and excluded from Git version control.

Player profiles are designed for local arcade use rather than password-based authentication.

## Unix Systems Concepts

This project demonstrates several fundamental concepts covered in Unix Systems:

- Linux operating system administration
- Bash shell scripting
- Process execution and management
- Filesystem organization
- Environment and dependency management
- Application startup automation
- Bluetooth device management
- Audio output configuration
- Version control
- Hardware and software integration

## Future Improvements

- Additional arcade games
- Expanded achievement system
- Improved physical controls
- Additional cabinet customization
- Hardware assembly documentation
- Publication of CAD and 3D-printing files
- Expanded system configuration options

## Conclusion

This project demonstrates how a general-purpose Linux computer can be transformed into a dedicated arcade machine through software development, system automation, and physical hardware integration.

Developed as a collaborative final project for CMSC 362 — Unix Systems at Indiana University of Pennsylvania.

**Fall 2026**
