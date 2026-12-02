
import pygame
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_DIR / "frontend"

if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from backend import players


WIDTH = 960
HEIGHT = 700
FPS = 60

BACKGROUND = (15, 23, 42)
PANEL = (30, 41, 59)
SELECTED = (37, 99, 235)
WHITE = (255, 255, 255)
GRAY = (148, 163, 184)
CYAN = (103, 232, 249)
GREEN = (74, 222, 128)

MAIN_OPTIONS = [
    "PLAY GAMES",
    "PLAYER PROFILE",
    "LEADERBOARDS",
    "ACHIEVEMENTS",
    "SETTINGS",
    "SWITCH PLAYER"
]

GAME_OPTIONS = [
    "SNAKE",
    "PAC-MAN",
    "PONG",
    "GALAGA",
    "TETRIS",
    "BACK TO MAIN MENU"
]

UP_KEYS = (
    pygame.K_UP,
    pygame.K_8,
    pygame.K_KP8,
    pygame.K_w
)

DOWN_KEYS = (
    pygame.K_DOWN,
    pygame.K_2,
    pygame.K_KP2,
    pygame.K_s
)

SELECT_KEYS = (
    pygame.K_RETURN,
    pygame.K_KP_ENTER,
    pygame.K_5,
    pygame.K_KP5,
    pygame.K_SPACE
)


class ArcadeMenu:

    def __init__(self):

        pygame.init()
        pygame.joystick.init()

        self.screen = pygame.display.set_mode(
            (WIDTH, HEIGHT)
        )

        pygame.display.set_caption(
            "IUP Arcade - Main Menu"
        )

        self.clock = pygame.time.Clock()

        self.title_font = pygame.font.SysFont(
            "arial", 52, bold=True
        )

        self.heading_font = pygame.font.SysFont(
            "arial", 30, bold=True
        )

        self.option_font = pygame.font.SysFont(
            "arial", 26, bold=True
        )

        self.small_font = pygame.font.SysFont(
            "arial", 19
        )

        self.running = True
        self.in_games_menu = False

        self.main_selection = 0
        self.game_selection = 0

        self.last_joystick_move = 0
        self.joystick_delay = 180

        self.joysticks = []

        for index in range(
            pygame.joystick.get_count()
        ):

            joystick = pygame.joystick.Joystick(index)
            joystick.init()

            self.joysticks.append(joystick)

        self.player = players.get_active_player()

    # ------------------------------------
    # TEXT
    # ------------------------------------

    def draw_text(
        self,
        text,
        font,
        color,
        center
    ):

        surface = font.render(
            str(text),
            True,
            color
        )

        rect = surface.get_rect(
            center=center
        )

        self.screen.blit(surface, rect)

    # ------------------------------------
    # CURRENT OPTIONS
    # ------------------------------------

    def get_options(self):

        if self.in_games_menu:
            return GAME_OPTIONS

        return MAIN_OPTIONS

    def get_selection(self):

        if self.in_games_menu:
            return self.game_selection

        return self.main_selection

    # ------------------------------------
    # MOVE SELECTION
    # ------------------------------------

    def move_selection(self, amount):

        options = self.get_options()

        if self.in_games_menu:

            self.game_selection = (
                self.game_selection + amount
            ) % len(options)

        else:

            self.main_selection = (
                self.main_selection + amount
            ) % len(options)

    # ------------------------------------
    # LAUNCH ANOTHER SCREEN
    # ------------------------------------

    def launch_screen(
        self,
        filename,
        arguments=None
    ):

        path = FRONTEND_DIR / filename

        if not path.exists():

            print(
                "Screen not found:",
                path
            )
            return

        command = [
            sys.executable,
            str(path)
        ]

        if arguments:
            command.extend(arguments)

        pygame.display.quit()

        try:

            subprocess.run(
                command,
                cwd=str(PROJECT_DIR),
                check=False
            )

        finally:

            pygame.display.init()

            self.screen = pygame.display.set_mode(
                (WIDTH, HEIGHT)
            )

            pygame.display.set_caption(
                "IUP Arcade - Main Menu"
            )

            self.player = (
                players.get_active_player()
            )

            self.clock.tick(FPS)

    # ------------------------------------
    # GAME SELECTION
    # ------------------------------------

    def choose_game(self):

        selected = GAME_OPTIONS[
            self.game_selection
        ]

        if selected == "SNAKE":

            self.launch_screen("snake.py")

        elif selected == "PAC-MAN":

            self.launch_screen("pacman.py")

        elif selected == "PONG":

            self.launch_screen("pong.py")

        elif selected == "GALAGA":

            self.launch_screen("galaga.py")

        elif selected == "TETRIS":

            self.launch_screen("tetris.py")

        elif selected == "BACK TO MAIN MENU":

            self.in_games_menu = False
            self.game_selection = 0

    # ------------------------------------
    # MAIN MENU SELECTION
    # ------------------------------------

    def choose_main_option(self):

        selected = MAIN_OPTIONS[
            self.main_selection
        ]

        if selected == "PLAY GAMES":

            self.in_games_menu = True
            self.game_selection = 0

        elif selected == "PLAYER PROFILE":

            self.launch_screen("profiles.py")

        elif selected == "LEADERBOARDS":

            self.launch_screen(
                "leaderboard_screen.py"
            )

        elif selected == "ACHIEVEMENTS":

            self.launch_screen(
                "achievements.py"
            )

        elif selected == "SETTINGS":

            self.launch_screen("settings.py")

        elif selected == "SWITCH PLAYER":

            self.launch_screen(
                "login.py",
                ["--select-only"]
            )

    # ------------------------------------
    # SELECT CURRENT OPTION
    # ------------------------------------

    def choose_option(self):

        if self.in_games_menu:
            self.choose_game()

        else:
            self.choose_main_option()

    # ------------------------------------
    # BACK BUTTON
    # ------------------------------------

    def go_back(self):

        if self.in_games_menu:

            self.in_games_menu = False
            self.game_selection = 0

        else:

            self.running = False

    # ------------------------------------
    # OPTION POSITIONS
    # ------------------------------------

    def get_option_rects(self):

        options = self.get_options()

        button_width = 480
        button_height = 61
        button_gap = 12

        total_height = (
            len(options) * button_height
            + (len(options) - 1) * button_gap
        )

        start_y = 218

        if self.in_games_menu:

            start_y = (
                275
                - total_height // 4
            )

        rects = []

        for index in range(len(options)):

            rect = pygame.Rect(
                (WIDTH - button_width) // 2,
                start_y
                + index * (
                    button_height + button_gap
                ),
                button_width,
                button_height
            )

            rects.append(rect)

        return rects

    # ------------------------------------
    # DRAW OPTIONS
    # ------------------------------------

    def draw_options(self):

        options = self.get_options()

        selected = self.get_selection()

        rects = self.get_option_rects()

        for index, option in enumerate(options):

            rect = rects[index]

            if index == selected:

                color = SELECTED

            else:

                color = PANEL

            pygame.draw.rect(
                self.screen,
                color,
                rect,
                border_radius=11
            )

            if index == selected:

                pygame.draw.rect(
                    self.screen,
                    CYAN,
                    rect,
                    width=2,
                    border_radius=11
                )

            self.draw_text(
                option,
                self.option_font,
                WHITE,
                rect.center
            )

    # ------------------------------------
    # DRAW SCREEN
    # ------------------------------------

    def draw(self):

        self.screen.fill(BACKGROUND)

        self.draw_text(
            "IUP ARCADE",
            self.title_font,
            CYAN,
            (WIDTH // 2, 61)
        )

        if self.player is None:

            username = "NO PLAYER"

        else:

            username = self.player.get(
                "username", "UNKNOWN"
            )

        self.draw_text(
            f"PLAYER: {username}",
            self.small_font,
            GREEN,
            (WIDTH // 2, 112)
        )

        if self.in_games_menu:

            heading = "SELECT A GAME"

        else:

            heading = "MAIN MENU"

        self.draw_text(
            heading,
            self.heading_font,
            WHITE,
            (WIDTH // 2, 165)
        )

        self.draw_options()

        self.draw_text(
            "8 / 2: MOVE     5: SELECT",
            self.small_font,
            GRAY,
            (WIDTH // 2, 629)
        )

        self.draw_text(
            "ARROW KEYS AND MOUSE ALSO WORK",
            self.small_font,
            GRAY,
            (WIDTH // 2, 659)
        )

        pygame.display.flip()

    # ------------------------------------
    # JOYSTICK MOVEMENT
    # ------------------------------------

    def joystick_move(self, amount):

        now = pygame.time.get_ticks()

        if (
            now - self.last_joystick_move
            >= self.joystick_delay
        ):

            self.move_selection(amount)

            self.last_joystick_move = now

    # ------------------------------------
    # EVENTS
    # ------------------------------------

    def handle_events(self):

        for event in pygame.event.get():

            if event.type == pygame.QUIT:

                self.running = False

            elif event.type == pygame.KEYDOWN:

                if event.key in UP_KEYS:

                    self.move_selection(-1)

                elif event.key in DOWN_KEYS:

                    self.move_selection(1)

                elif event.key in SELECT_KEYS:

                    self.choose_option()

                elif event.key == pygame.K_ESCAPE:

                    self.go_back()

                elif event.key in (
                    pygame.K_LEFT,
                    pygame.K_4,
                    pygame.K_KP4
                ):

                    if self.in_games_menu:
                        self.go_back()

                elif event.key in (
                    pygame.K_RIGHT,
                    pygame.K_6,
                    pygame.K_KP6
                ):

                    if not self.in_games_menu:
                        self.choose_option()

            elif event.type == pygame.MOUSEMOTION:

                rects = self.get_option_rects()

                for index, rect in enumerate(rects):

                    if rect.collidepoint(event.pos):

                        if self.in_games_menu:
                            self.game_selection = index

                        else:
                            self.main_selection = index

                        break

            elif event.type == pygame.MOUSEBUTTONDOWN:

                if event.button == 1:

                    rects = self.get_option_rects()

                    for index, rect in enumerate(rects):

                        if rect.collidepoint(event.pos):

                            if self.in_games_menu:
                                self.game_selection = index

                            else:
                                self.main_selection = index

                            self.choose_option()
                            break

            elif event.type == pygame.JOYHATMOTION:

                dx, dy = event.value

                if dy > 0:

                    self.joystick_move(-1)

                elif dy < 0:

                    self.joystick_move(1)

            elif event.type == pygame.JOYAXISMOTION:

                if event.axis == 1:

                    if event.value < -0.8:

                        self.joystick_move(-1)

                    elif event.value > 0.8:

                        self.joystick_move(1)

            elif event.type == pygame.JOYBUTTONDOWN:

                if event.button == 0:

                    self.choose_option()

                elif event.button == 1:

                    self.go_back()

    # ------------------------------------
    # MAIN LOOP
    # ------------------------------------

    def run(self):

        while self.running:

            self.handle_events()
            self.draw()

            self.clock.tick(FPS)

        pygame.quit()


# ----------------------------------------
# START
# ----------------------------------------

if __name__ == "__main__":

    menu = ArcadeMenu()
    menu.run()

    sys.exit(0)
