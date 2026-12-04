import pygame
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_DIR / "frontend"

if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from backend import players
from backend.audio import ArcadeAudio


# ----------------------------------------
# CONFIGURATION
# ----------------------------------------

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
RED = (251, 113, 133)
BLUE = (37, 99, 235)
MAGENTA = (255, 72, 218)
DARK = (7, 9, 27)
GOLD = (255, 208, 65)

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
    "2048",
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


# ----------------------------------------
# DISPLAY SETUP
# ----------------------------------------

def create_arcade_display():

    # Preserve the existing 960 x 700 layout coordinates.
    # Scale the entire display on the Pi's 1024 x 600 screen.
    display_info = pygame.display.Info()

    if (
        display_info.current_w == 1024
        and display_info.current_h == 600
    ):
        return pygame.display.set_mode(
            (WIDTH, HEIGHT),
            pygame.SCALED | pygame.FULLSCREEN
        )

    # Keep the original windowed mode on development computers.
    return pygame.display.set_mode((WIDTH, HEIGHT))


# ----------------------------------------
# ARCADE MENU
# ----------------------------------------

class ArcadeMenu:

    def __init__(self):

        pygame.init()
        pygame.joystick.init()

        self.screen = create_arcade_display()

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

        # Font used for the 2048 game-selection artwork.
        self.font = pygame.font.SysFont(
            "arial", 26, bold=True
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

        self.audio = ArcadeAudio()
        self.audio.play_background("arcade")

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

        self.audio.stop_background()
        pygame.display.quit()

        try:

            subprocess.run(
                command,
                cwd=str(PROJECT_DIR),
                check=False
            )

        finally:

            pygame.display.init()

            self.screen = create_arcade_display()

            pygame.display.set_caption(
                "IUP Arcade - Main Menu"
            )

            self.player = (
                players.get_active_player()
            )

            self.audio.refresh_preferences()
            self.audio.play_background("arcade")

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

        elif selected == "2048":

            self.launch_screen("2048.py")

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

        self.audio.play_effect("menu_select")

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

        # Game cards are displayed in a 2 x 3 grid.
        # These rectangles are also used by the mouse.

        if self.in_games_menu:

            rects = []

            for index in range(6):

                column = index % 3
                row = index // 3

                rects.append(
                    pygame.Rect(
                        105 + column * 255,
                        192 + row * 204,
                        240,
                        185
                    )
                )

            rects.append(
                pygame.Rect(
                    335, 600, 290, 35
                )
            )

            return rects

        return [
            pygame.Rect(
                240,
                212 + index * 63,
                480,
                53
            )
            for index in range(len(MAIN_OPTIONS))
        ]

    # ------------------------------------
    # NEON BOXES
    # ------------------------------------

    def neon_box(
        self,
        rect,
        color,
        fill=DARK,
        radius=12,
        selected=False
    ):

        if selected:

            for inflate, alpha in (
                (20, 18),
                (12, 28),
                (6, 48)
            ):

                glow = pygame.Surface(
                    (
                        rect.width + inflate,
                        rect.height + inflate
                    ),
                    pygame.SRCALPHA
                )

                pygame.draw.rect(
                    glow,
                    (*color, alpha),
                    glow.get_rect(),
                    border_radius=radius + 4
                )

                self.screen.blit(
                    glow,
                    (
                        rect.x - inflate // 2,
                        rect.y - inflate // 2
                    )
                )

        pygame.draw.rect(
            self.screen,
            fill,
            rect,
            border_radius=radius
        )

        pygame.draw.rect(
            self.screen,
            color,
            rect,
            width=3 if selected else 2,
            border_radius=radius
        )

    # ------------------------------------
    # BACKGROUND
    # ------------------------------------

    def draw_background(self):

        self.screen.fill(DARK)

        # Subtle horizontal scanlines.

        for y in range(0, HEIGHT, 5):

            pygame.draw.line(
                self.screen,
                (12, 17, 39),
                (0, y),
                (WIDTH, y)
            )

        # Perspective arcade floor.

        horizon = 535

        for x in range(-550, 1600, 105):

            pygame.draw.line(
                self.screen,
                (42, 21, 82),
                (WIDTH // 2, horizon),
                (x, HEIGHT),
                1
            )

        for y in (
            550,
            574,
            607,
            652,
            699
        ):

            pygame.draw.line(
                self.screen,
                (45, 23, 86),
                (0, y),
                (WIDTH, y),
                1
            )

        # Neon outer border.

        pygame.draw.rect(
            self.screen,
            CYAN,
            (13, 13, 934, 674),
            width=3,
            border_radius=24
        )

        pygame.draw.line(
            self.screen,
            MAGENTA,
            (480, 14),
            (926, 14),
            3
        )

        pygame.draw.line(
            self.screen,
            MAGENTA,
            (945, 350),
            (945, 665),
            3
        )

    # ------------------------------------
    # DECORATIVE ARCADE CABINET
    # ------------------------------------

    def draw_cabinet(self, x, y, accent):

        pygame.draw.polygon(
            self.screen,
            (24, 29, 65),
            [
                (x + 8, y),
                (x + 90, y),
                (x + 99, y + 32),
                (x + 88, y + 155),
                (x + 17, y + 155),
                (x, y + 33)
            ]
        )

        pygame.draw.polygon(
            self.screen,
            accent,
            [
                (x + 8, y),
                (x + 90, y),
                (x + 99, y + 32),
                (x + 88, y + 155),
                (x + 17, y + 155),
                (x, y + 33)
            ],
            2
        )

        pygame.draw.rect(
            self.screen,
            (8, 11, 31),
            (x + 16, y + 34, 68, 66),
            border_radius=4
        )

        pygame.draw.rect(
            self.screen,
            CYAN,
            (x + 16, y + 34, 68, 66),
            width=2,
            border_radius=4
        )

        pygame.draw.circle(
            self.screen,
            MAGENTA,
            (x + 48, y + 65),
            11
        )

        pygame.draw.circle(
            self.screen,
            CYAN,
            (x + 65, y + 62),
            5
        )

        pygame.draw.line(
            self.screen,
            accent,
            (x + 22, y + 115),
            (x + 78, y + 115),
            2
        )

        pygame.draw.circle(
            self.screen,
            GOLD,
            (x + 37, y + 125),
            5
        )

        pygame.draw.circle(
            self.screen,
            MAGENTA,
            (x + 60, y + 125),
            5
        )

    # ------------------------------------
    # PIXEL ART HELPER
    # ------------------------------------

    def pixel(self, x, y, color, size=14):

        pygame.draw.rect(
            self.screen,
            color,
            (
                int(x),
                int(y),
                size - 1,
                size - 1
            ),
            border_radius=2
        )

    # ------------------------------------
    # GAME CARD ARTWORK
    # ------------------------------------

    def draw_game_art(self, game, rect):

        cx = rect.centerx
        cy = rect.y + 67

        # --------------------------------
        # SNAKE
        # --------------------------------

        if game == "SNAKE":

            body = [
                (-4, 1),
                (-3, 1),
                (-2, 1),
                (-1, 1),
                (-1, 0),
                (0, 0),
                (1, 0),
                (2, 0),
                (2, -1)
            ]

            for bx, by in body:

                self.pixel(
                    cx + bx * 17,
                    cy + by * 17,
                    GREEN,
                    17
                )

            self.pixel(
                cx + 2 * 17,
                cy - 17,
                (166, 255, 89),
                17
            )

            pygame.draw.circle(
                self.screen,
                DARK,
                (cx + 43, cy - 10),
                3
            )

            pygame.draw.circle(
                self.screen,
                RED,
                (cx + 64, cy + 13),
                12
            )

            pygame.draw.line(
                self.screen,
                GREEN,
                (cx + 63, cy + 2),
                (cx + 67, cy - 4),
                3
            )

        # --------------------------------
        # PAC-MAN
        # --------------------------------

        elif game == "PAC-MAN":

            pygame.draw.circle(
                self.screen,
                GOLD,
                (cx - 38, cy),
                39
            )

            pygame.draw.polygon(
                self.screen,
                DARK,
                [
                    (cx - 38, cy),
                    (cx + 6, cy - 28),
                    (cx + 6, cy + 28)
                ]
            )

            for dx in (17, 40):

                pygame.draw.circle(
                    self.screen,
                    WHITE,
                    (cx + dx, cy),
                    4
                )

            pygame.draw.circle(
                self.screen,
                RED,
                (cx + 75, cy + 5),
                19
            )

            pygame.draw.rect(
                self.screen,
                RED,
                (cx + 56, cy + 5, 38, 18)
            )

            for dx in (67, 82):

                pygame.draw.circle(
                    self.screen,
                    WHITE,
                    (cx + dx, cy),
                    5
                )

                pygame.draw.circle(
                    self.screen,
                    BLUE,
                    (cx + dx + 1, cy),
                    2
                )

        # --------------------------------
        # PONG
        # --------------------------------

        elif game == "PONG":

            pygame.draw.line(
                self.screen,
                (73, 92, 132),
                (cx, cy - 55),
                (cx, cy + 55),
                2
            )

            pygame.draw.rect(
                self.screen,
                CYAN,
                (cx - 86, cy - 33, 11, 58)
            )

            pygame.draw.rect(
                self.screen,
                MAGENTA,
                (cx + 75, cy - 17, 11, 58)
            )

            pygame.draw.circle(
                self.screen,
                WHITE,
                (cx + 15, cy + 2),
                9
            )

        # --------------------------------
        # GALAGA
        # --------------------------------

        elif game == "GALAGA":

            for row, color in enumerate(
                (GREEN, CYAN, MAGENTA)
            ):

                for column in range(5):

                    px = cx - 60 + column * 30
                    py = cy - 55 + row * 27

                    self.pixel(
                        px,
                        py,
                        color,
                        13
                    )

                    self.pixel(
                        px + 4,
                        py - 7,
                        color,
                        6
                    )

            ship = [
                (cx, cy + 28),
                (cx - 27, cy + 66),
                (cx, cy + 55),
                (cx + 27, cy + 66)
            ]

            pygame.draw.polygon(
                self.screen,
                WHITE,
                ship
            )

            pygame.draw.polygon(
                self.screen,
                CYAN,
                ship,
                3
            )

            pygame.draw.line(
                self.screen,
                GOLD,
                (cx, cy + 12),
                (cx, cy - 4),
                3
            )

        # --------------------------------
        # TETRIS
        # --------------------------------

        elif game == "TETRIS":

            blocks = [
                (-4, 2, MAGENTA),
                (-4, 1, MAGENTA),
                (-3, 2, MAGENTA),
                (-2, 2, CYAN),
                (-1, 2, CYAN),
                (-1, 1, CYAN),
                (0, 2, GOLD),
                (1, 2, GOLD),
                (1, 1, GOLD),
                (2, 2, GREEN),
                (3, 2, GREEN),
                (3, 1, GREEN),
                (0, -1, CYAN),
                (0, -2, CYAN),
                (0, -3, CYAN),
                (1, -2, CYAN)
            ]

            for bx, by, color in blocks:

                self.pixel(
                    cx + bx * 17,
                    cy + by * 17,
                    color,
                    17
                )

        # --------------------------------
        # 2048
        # --------------------------------

        elif game == "2048":

            for dx, dy, label, color in (
                (-48, -39, "2", (237, 224, 200)),
                (8, -39, "4", (242, 177, 121)),
                (-48, 17, "8", (246, 124, 95)),
                (8, 17, "2048", GOLD)
            ):

                square = pygame.Rect(
                    cx + dx,
                    cy + dy,
                    52,
                    52
                )

                pygame.draw.rect(
                    self.screen,
                    color,
                    square,
                    border_radius=6
                )

                font = (
                    self.small_font
                    if label == "2048"
                    else self.font
                )

                self.draw_text(
                    label,
                    font,
                    DARK,
                    square.center
                )

    # ------------------------------------
    # DRAW OPTIONS
    # ------------------------------------

    def draw_options(self):

        options = self.get_options()
        selected = self.get_selection()
        rects = self.get_option_rects()

        for index, option in enumerate(options):

            rect = rects[index]
            active = index == selected

            if self.in_games_menu and index < 6:

                color = (
                    CYAN
                    if index % 2 == 0
                    else MAGENTA
                )

                self.neon_box(
                    rect,
                    color,
                    selected=active
                )

                self.draw_game_art(
                    option,
                    rect
                )

                pygame.draw.line(
                    self.screen,
                    color,
                    (rect.left + 10, rect.bottom - 47),
                    (rect.right - 10, rect.bottom - 47),
                    1
                )

                self.draw_text(
                    option,
                    self.option_font,
                    WHITE,
                    (rect.centerx, rect.bottom - 24)
                )

            elif self.in_games_menu:

                self.neon_box(
                    rect,
                    CYAN,
                    selected=active
                )

                self.draw_text(
                    option,
                    self.small_font,
                    WHITE,
                    rect.center
                )

            else:

                color = (
                    CYAN
                    if active
                    else MAGENTA
                )

                self.neon_box(
                    rect,
                    color,
                    selected=active
                )

                if active:

                    self.draw_text(
                        ">",
                        self.heading_font,
                        CYAN,
                        (rect.left - 24, rect.centery)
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

        self.draw_background()

        if self.in_games_menu:

            title = "SELECT A GAME"
            title_color = CYAN

        else:

            title = "IUP ARCADE"
            title_color = MAGENTA

            self.draw_cabinet(
                55,
                280,
                CYAN
            )

            self.draw_cabinet(
                805,
                280,
                MAGENTA
            )

        self.draw_text(
            title,
            self.title_font,
            title_color,
            (WIDTH // 2, 74)
        )

        if self.player is None:

            username = "NO PLAYER"

        else:

            username = self.player.get(
                "username",
                "UNKNOWN"
            )

        self.draw_text(
            f"PLAYER: {username}",
            self.small_font,
            GREEN,
            (WIDTH // 2, 129)
        )

        self.draw_text(
            (
                "GAME SELECTION"
                if self.in_games_menu
                else "MAIN MENU"
            ),
            self.small_font,
            WHITE,
            (WIDTH // 2, 162)
        )

        self.draw_options()

        self.draw_text(
            "8 / 2: MOVE     5: SELECT     ESC: BACK",
            self.small_font,
            WHITE,
            (WIDTH // 2, 653)
        )

        self.draw_text(
            "ARROW KEYS AND MOUSE ALSO WORK",
            self.small_font,
            GRAY,
            (WIDTH // 2, 677)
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

        self.audio.stop_all()
        pygame.quit()


# ----------------------------------------
# START
# ----------------------------------------

if __name__ == "__main__":

    menu = ArcadeMenu()
    menu.run()

    sys.exit(0)
