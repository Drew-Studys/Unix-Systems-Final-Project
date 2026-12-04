
import json
from pathlib import Path

import pygame


# ----------------------------------------
# FILE PATHS
# ----------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = PROJECT_DIR / "arcade_audio_mp3"
SETTINGS_PATH = PROJECT_DIR / "data" / "settings.json"


# ----------------------------------------
# AUDIO FILES
# ----------------------------------------

BACKGROUND_TRACKS = {
    "arcade": "01_arcade_menu_ambient.mp3",
    "snake": "02_snake_background.mp3",
    "pacman": "03_pacman_background.mp3",
    "pong": "04_pong_background.mp3",
    "galaga": "05_galaga_background.mp3",
    "tetris": "06_tetris_background.mp3",
    "2048": "07_2048_background.mp3",
}

SOUND_EFFECTS = {
    "menu_select": "08_menu_select.mp3",
    "snake_eat": "09_snake_eat_apple.mp3",
    "pacman_chomp": "10_pacman_chomp.mp3",
    "pong_bounce": "11_pong_bounce.mp3",
    "galaga_laser": "12_galaga_laser.mp3",
    "tetris_clear": "13_tetris_line_clear.mp3",
    "2048_merge": "14_2048_tile_merge.mp3",
    "achievement": "15_achievement_unlocked.mp3",
}


# ----------------------------------------
# AUDIO MANAGER
# ----------------------------------------

class ArcadeAudio:

    def __init__(self):
        self.available = False
        self.effects = {}
        self.current_background = None

        self.menu_volume = 70
        self.sound_effects_enabled = True

        self.load_preferences()

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()

            self.available = True

        except pygame.error as error:
            print("Audio unavailable:", error)
            return

        self.load_effects()

    # ------------------------------------
    # SETTINGS
    # ------------------------------------

    def load_preferences(self):
        if not SETTINGS_PATH.exists():
            return

        try:
            with open(
                SETTINGS_PATH, "r", encoding="utf-8"
            ) as file:
                settings = json.load(file)

            if not isinstance(settings, dict):
                return

            volume = settings.get("menu_volume", 70)

            if type(volume) is int and 0 <= volume <= 100:
                self.menu_volume = volume

            effects = settings.get("sound_effects", True)

            if type(effects) is bool:
                self.sound_effects_enabled = effects

        except (OSError, ValueError, TypeError) as error:
            print("Could not load audio preferences:", error)

    def refresh_preferences(self):
        self.load_preferences()

        if self.available:
            pygame.mixer.music.set_volume(
                self.menu_volume / 100.0
            )

    # ------------------------------------
    # SOUND EFFECTS
    # ------------------------------------

    def load_effects(self):
        if not self.available:
            return

        for name, filename in SOUND_EFFECTS.items():
            path = AUDIO_DIR / filename

            if not path.is_file():
                print("Missing sound effect:", path)
                continue

            try:
                self.effects[name] = pygame.mixer.Sound(
                    str(path)
                )

            except pygame.error as error:
                print("Could not load sound:", filename, error)

    def play_effect(self, name):
        if not self.available:
            return

        if not self.sound_effects_enabled:
            return

        effect = self.effects.get(name)

        if effect is None:
            return

        effect.set_volume(0.65)
        effect.play()

    # ------------------------------------
    # BACKGROUND AUDIO
    # ------------------------------------

    def play_background(self, name):
        if not self.available:
            return

        filename = BACKGROUND_TRACKS.get(name)

        if filename is None:
            print("Unknown background track:", name)
            return

        path = AUDIO_DIR / filename

        if not path.is_file():
            print("Missing background track:", path)
            return

        try:
            pygame.mixer.music.load(str(path))
            pygame.mixer.music.set_volume(
                self.menu_volume / 100.0
            )
            pygame.mixer.music.play(-1)

            self.current_background = name

        except pygame.error as error:
            print("Could not play background:", error)

    def stop_background(self):
        if not self.available:
            return

        pygame.mixer.music.stop()
        self.current_background = None

    # ------------------------------------
    # CLEANUP
    # ------------------------------------

    def stop_all(self):
        if not self.available:
            return

        pygame.mixer.music.stop()
        pygame.mixer.stop()
        self.current_background = None
