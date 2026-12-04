import pygame
import sys
import sqlite3
from pathlib import Path

# ----------------------------------------
# PROJECT IMPORTS
# ----------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent

if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from backend import database
from backend import players


# ----------------------------------------
# CONFIGURATION
# ----------------------------------------

WIDTH = 960
HEIGHT = 700
FPS = 60

BACKGROUND = (15, 23, 42)
PANEL = (30, 41, 59)
BUTTON = (51, 65, 85)
SELECTED = (37, 99, 235)

WHITE = (255, 255, 255)
GRAY = (148, 163, 184)
CYAN = (103, 232, 249)
GREEN = (74, 222, 128)
GOLD = (250, 204, 21)
RED = (248, 113, 113)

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

LEFT_KEYS = (
    pygame.K_LEFT,
    pygame.K_4,
    pygame.K_KP4,
    pygame.K_a
)

RIGHT_KEYS = (
    pygame.K_RIGHT,
    pygame.K_6,
    pygame.K_KP6,
    pygame.K_d
)

BACK_KEYS = (
    pygame.K_ESCAPE,
    pygame.K_RETURN,
    pygame.K_KP_ENTER,
    pygame.K_5,
    pygame.K_KP5
)

VISIBLE_ACHIEVEMENTS = 5


# ----------------------------------------
# DISPLAY SETUP
# ----------------------------------------

def create_arcade_display():

    display_info = pygame.display.Info()

    if (
        display_info.current_w == 1024
        and display_info.current_h == 600
    ):
        return pygame.display.set_mode(
            (WIDTH, HEIGHT),
            pygame.SCALED | pygame.FULLSCREEN
        )

    return pygame.display.set_mode((WIDTH, HEIGHT))


# ----------------------------------------
# ACHIEVEMENT DEFINITIONS
# ----------------------------------------

ACHIEVEMENTS = {

    "GENERAL": [
        {
            "name": "First Steps",
            "description": "Complete your first game."
        },
        {
            "name": "Getting Started",
            "description": "Complete 10 games."
        },
        {
            "name": "Arcade Veteran",
            "description": "Complete 50 games."
        },
        {
            "name": "High Scorer",
            "description": "Earn 1,000 points in one game."
        },
        {
            "name": "Score Master",
            "description": "Earn 10,000 points in one game."
        },
        {
            "name": "Champion",
            "description": "Reach first place on a leaderboard."
        }
    ],

    "SNAKE": [
        {
            "name": "First Bite",
            "description": "Eat your first apple."
        },
        {
            "name": "Hungry Snake",
            "description": "Eat 25 apples in one game."
        },
        {
            "name": "Snake Champion",
            "description": "Eat 100 apples in one game."
        },
        {
            "name": "Snake Master",
            "description": "Fill the entire board once."
        },
        {
            "name": "Snake Legend",
            "description": "Fill the entire board twice."
        }
    ],

    "PAC-MAN": [
        {
            "name": "Ghost Hunter",
            "description": "Eat your first ghost."
        },
        {
            "name": "Ghost Buster",
            "description": "Eat 10 ghosts in one game."
        },
        {
            "name": "Pac-Man Champion",
            "description": "Complete Level 1."
        },
        {
            "name": "Pac-Man Master",
            "description": "Complete 5 levels in one game."
        },
        {
            "name": "Pac-Man Legend",
            "description": "Complete 10 levels in one game."
        }
    ],

    "PONG": [
        {
            "name": "First Victory",
            "description": "Win your first Pong match."
        },
        {
            "name": "Shutout",
            "description": "Win a match 7-0."
        },
        {
            "name": "Pong Champion",
            "description": "Beat the AI on Medium."
        },
        {
            "name": "Pong Master",
            "description": "Beat the AI on Hard."
        },
        {
            "name": "Pong Legend",
            "description": "Win 7-0 against Hard AI."
        }
    ],

    "GALAGA": [
        {
            "name": "First Blood",
            "description": "Destroy your first enemy."
        },
        {
            "name": "Alien Hunter",
            "description": "Destroy 100 enemies in one game."
        },
        {
            "name": "Galaga Champion",
            "description": "Complete Wave 5."
        },
        {
            "name": "Galaga Master",
            "description": "Complete Wave 10."
        },
        {
            "name": "Galaga Legend",
            "description": "Complete Wave 20."
        }
    ],

    "TETRIS": [
        {
            "name": "First Line",
            "description": "Clear your first line."
        },
        {
            "name": "Tetris!",
            "description": "Clear 4 lines simultaneously."
        },
        {
            "name": "Tetris Champion",
            "description": "Reach Level 5."
        },
        {
            "name": "Tetris Master",
            "description": "Reach Level 10."
        },
        {
            "name": "Tetris Legend",
            "description": "Reach Level 20."
        }
    ],

    "2048": [
        {
            "name": "First Merge",
            "description": "Merge two tiles for the first time."
        },
        {
            "name": "Getting Bigger",
            "description": "Create a 128 tile."
        },
        {
            "name": "2048 Champion",
            "description": "Create a 512 tile."
        },
        {
            "name": "2048 Master",
            "description": "Create a 1024 tile."
        },
        {
            "name": "2048 Legend",
            "description": "Create a 2048 tile."
        }
    ]
}


CATEGORIES = list(ACHIEVEMENTS.keys())


# ----------------------------------------
# DATABASE FUNCTIONS
# ----------------------------------------

def get_current_player():

    try:
        return players.get_active_player()

    except (sqlite3.Error, OSError):
        return None


def get_unlocked_achievements(player):

    if player is None or player.get("guest", False):
        return {}

    player_id = player.get("id")

    if player_id is None:
        return {}

    try:

        records = database.get_player_achievements(
            player_id
        )

        return {
            record["achievement_name"]:
            record["unlocked_at"]
            for record in records
        }

    except sqlite3.Error as error:

        print("Error loading achievements:", error)

        return {}


# ----------------------------------------
# ACHIEVEMENTS SCREEN
# ----------------------------------------

class AchievementsScreen:

    def __init__(self):

        pygame.init()
        pygame.joystick.init()

        database.initialize_database()

        self.screen = create_arcade_display()

        pygame.display.set_caption(
            "IUP Arcade - Achievements"
        )

        self.clock = pygame.time.Clock()

        self.title_font = pygame.font.SysFont(
            "arial", 50, bold=True
        )

        self.heading_font = pygame.font.SysFont(
            "arial", 29, bold=True
        )

        self.font = pygame.font.SysFont(
            "arial", 23, bold=True
        )

        self.small_font = pygame.font.SysFont(
            "arial", 18
        )

        self.tiny_font = pygame.font.SysFont(
            "arial", 15
        )

        self.tab_font = pygame.font.SysFont(
            "arial", 15, bold=True
        )

        self.player = get_current_player()

        self.unlocked = get_unlocked_achievements(
            self.player
        )

        self.category_index = 0
        self.scroll_position = 0

        self.running = True

        self.back_button = pygame.Rect(
            330, 595, 300, 55
        )

        self.last_joystick_move = 0
        self.joystick_delay = 180

        self.joysticks = []

        for index in range(
            pygame.joystick.get_count()
        ):

            joystick = pygame.joystick.Joystick(
                index
            )

            joystick.init()

            self.joysticks.append(joystick)

    # ------------------------------------
    # CURRENT CATEGORY
    # ------------------------------------

    def get_category(self):

        return CATEGORIES[self.category_index]

    def get_current_achievements(self):

        category = self.get_category()

        return ACHIEVEMENTS[category]

    # ------------------------------------
    # REFRESH DATA
    # ------------------------------------

    def refresh_data(self):

        self.player = get_current_player()

        self.unlocked = get_unlocked_achievements(
            self.player
        )

    # ------------------------------------
    # SWITCH GAME
    # ------------------------------------

    def change_category(self, direction):

        self.category_index = (
            self.category_index + direction
        ) % len(CATEGORIES)

        self.scroll_position = 0

        self.refresh_data()

    # ------------------------------------
    # DRAWING HELPERS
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

    def draw_background(self):

        self.screen.fill(BACKGROUND)

        border = pygame.Rect(
            35, 35, WIDTH - 70, HEIGHT - 70
        )

        pygame.draw.rect(
            self.screen,
            PANEL,
            border,
            3,
            border_radius=15
        )

    # ------------------------------------
    # HEADER
    # ------------------------------------

    def draw_header(self):

        self.draw_text(
            "IUP ARCADE",
            self.title_font,
            CYAN,
            (WIDTH // 2, 53)
        )

        self.draw_text(
            "ACHIEVEMENTS",
            self.heading_font,
            WHITE,
            (WIDTH // 2, 107)
        )

        if self.player is None:

            player_name = "NO PLAYER SELECTED"

        elif self.player.get("guest", False):

            player_name = "GUEST"

        else:

            player_name = self.player.get(
                "username", "UNKNOWN"
            )

        self.draw_text(
            f"PLAYER: {player_name}",
            self.small_font,
            GRAY,
            (WIDTH // 2, 147)
        )

    # ------------------------------------
    # PROGRESS BAR
    # ------------------------------------

    def draw_progress(self):

        all_achievements = []

        for category in CATEGORIES:

            all_achievements.extend(
                ACHIEVEMENTS[category]
            )

        total = len(all_achievements)

        unlocked_count = sum(
            1
            for achievement in all_achievements
            if achievement["name"] in self.unlocked
        )

        progress = (
            unlocked_count / total
            if total > 0
            else 0
        )

        self.draw_text(
            f"{unlocked_count} / {total} UNLOCKED",
            self.small_font,
            CYAN,
            (WIDTH // 2, 181)
        )

        bar_background = pygame.Rect(
            190, 201, 580, 9
        )

        pygame.draw.rect(
            self.screen,
            BUTTON,
            bar_background,
            border_radius=5
        )

        filled_width = int(
            bar_background.width * progress
        )

        if filled_width > 0:

            filled_rect = pygame.Rect(
                bar_background.x,
                bar_background.y,
                filled_width,
                bar_background.height
            )

            pygame.draw.rect(
                self.screen,
                GREEN,
                filled_rect,
                border_radius=5
            )

    # ------------------------------------
    # CATEGORY TABS
    # ------------------------------------

    def get_tab_rects(self):

        tab_width = 116
        tab_gap = 7

        total_width = (
            len(CATEGORIES) * tab_width
            + (len(CATEGORIES) - 1) * tab_gap
        )

        start_x = (
            WIDTH - total_width
        ) // 2

        rects = []

        for index in range(len(CATEGORIES)):

            rect = pygame.Rect(
                start_x + index * (
                    tab_width + tab_gap
                ),
                230,
                tab_width,
                37
            )

            rects.append(rect)

        return rects

    def draw_tabs(self):

        rects = self.get_tab_rects()

        for index, category in enumerate(
            CATEGORIES
        ):

            rect = rects[index]

            selected = (
                index == self.category_index
            )

            color = (
                SELECTED if selected else BUTTON
            )

            pygame.draw.rect(
                self.screen,
                color,
                rect,
                border_radius=7
            )

            if selected:

                pygame.draw.rect(
                    self.screen,
                    CYAN,
                    rect,
                    2,
                    border_radius=7
                )

            self.draw_text(
                category,
                self.tab_font,
                WHITE,
                rect.center
            )

    # ------------------------------------
    # CATEGORY PROGRESS
    # ------------------------------------

    def draw_category_progress(self):

        achievements = (
            self.get_current_achievements()
        )

        unlocked_count = sum(
            1
            for achievement in achievements
            if achievement["name"] in self.unlocked
        )

        self.draw_text(
            f"{self.get_category()} - "
            f"{unlocked_count} / "
            f"{len(achievements)} UNLOCKED",
            self.small_font,
            CYAN,
            (WIDTH // 2, 292)
        )

    # ------------------------------------
    # ACHIEVEMENT CARDS
    # ------------------------------------

    def draw_achievement_cards(self):

        achievements = (
            self.get_current_achievements()
        )

        end = min(
            self.scroll_position
            + VISIBLE_ACHIEVEMENTS,
            len(achievements)
        )

        visible = achievements[
            self.scroll_position:end
        ]

        for index, achievement in enumerate(
            visible
        ):

            y = 319 + index * 51

            rect = pygame.Rect(
                135, y, 690, 46
            )

            unlocked = (
                achievement["name"]
                in self.unlocked
            )

            pygame.draw.rect(
                self.screen,
                PANEL,
                rect,
                border_radius=8
            )

            if unlocked:

                pygame.draw.rect(
                    self.screen,
                    GREEN,
                    rect,
                    2,
                    border_radius=8
                )

            symbol_rect = pygame.Rect(
                150, y + 6, 34, 34
            )

            pygame.draw.rect(
                self.screen,
                (22, 78, 99)
                if unlocked else BUTTON,
                symbol_rect,
                border_radius=7
            )

            self.draw_text(
                "✓" if unlocked else "X",
                self.font,
                GREEN if unlocked else GRAY,
                symbol_rect.center
            )

            name_surface = self.small_font.render(
                achievement["name"],
                True,
                WHITE
            )

            self.screen.blit(
                name_surface,
                (199, y + 4)
            )

            description_surface = (
                self.tiny_font.render(
                    achievement["description"],
                    True,
                    GRAY
                )
            )

            self.screen.blit(
                description_surface,
                (199, y + 26)
            )

            status = (
                "UNLOCKED"
                if unlocked
                else "LOCKED"
            )

            self.draw_text(
                status,
                self.tiny_font,
                GREEN if unlocked else GRAY,
                (758, y + 23)
            )

        if len(achievements) > VISIBLE_ACHIEVEMENTS:

            self.draw_text(
                f"{self.scroll_position + 1}-"
                f"{end} OF {len(achievements)}",
                self.tiny_font,
                GRAY,
                (WIDTH // 2, 581)
            )

    # ------------------------------------
    # BACK BUTTON
    # ------------------------------------

    def draw_back_button(self):

        pygame.draw.rect(
            self.screen,
            SELECTED,
            self.back_button,
            border_radius=10
        )

        pygame.draw.rect(
            self.screen,
            CYAN,
            self.back_button,
            2,
            border_radius=10
        )

        self.draw_text(
            "BACK",
            self.font,
            WHITE,
            self.back_button.center
        )

    # ------------------------------------
    # DRAW SCREEN
    # ------------------------------------

    def draw(self):

        self.draw_background()
        self.draw_header()
        self.draw_progress()
        self.draw_tabs()
        self.draw_category_progress()
        self.draw_achievement_cards()
        self.draw_back_button()

        self.draw_text(
            "4 / 6: Change Game    "
            "8 / 2: Scroll    "
            "5: Back",
            self.small_font,
            GRAY,
            (WIDTH // 2, 670)
        )

        pygame.display.flip()

    # ------------------------------------
    # SCROLLING
    # ------------------------------------

    def move_selection(self, direction):

        achievements = (
            self.get_current_achievements()
        )

        max_scroll = max(
            0,
            len(achievements)
            - VISIBLE_ACHIEVEMENTS
        )

        self.scroll_position = max(
            0,
            min(
                self.scroll_position + direction,
                max_scroll
            )
        )

    def joystick_move(
        self,
        direction,
        change_game=False
    ):

        now = pygame.time.get_ticks()

        if (
            now - self.last_joystick_move
            >= self.joystick_delay
        ):

            if change_game:

                self.change_category(direction)

            else:

                self.move_selection(direction)

            self.last_joystick_move = now

    # ------------------------------------
    # EVENT HANDLING
    # ------------------------------------

    def handle_events(self):

        for event in pygame.event.get():

            if event.type == pygame.QUIT:

                self.running = False

            elif event.type == pygame.KEYDOWN:

                if event.key in BACK_KEYS:

                    self.running = False

                elif event.key in LEFT_KEYS:

                    self.change_category(-1)

                elif event.key in RIGHT_KEYS:

                    self.change_category(1)

                elif event.key in UP_KEYS:

                    self.move_selection(-1)

                elif event.key in DOWN_KEYS:

                    self.move_selection(1)

                elif event.key == pygame.K_r:

                    self.refresh_data()

            elif event.type == pygame.MOUSEBUTTONDOWN:

                if event.button == 1:

                    if self.back_button.collidepoint(
                        event.pos
                    ):

                        self.running = False

                    else:

                        for index, rect in enumerate(
                            self.get_tab_rects()
                        ):

                            if rect.collidepoint(
                                event.pos
                            ):

                                self.category_index = index
                                self.scroll_position = 0

                                self.refresh_data()
                                break

            elif event.type == pygame.MOUSEWHEEL:

                self.move_selection(
                    -event.y
                )

            elif event.type == pygame.JOYHATMOTION:

                dx, dy = event.value

                if dx > 0:

                    self.joystick_move(
                        1,
                        change_game=True
                    )

                elif dx < 0:

                    self.joystick_move(
                        -1,
                        change_game=True
                    )

                elif dy > 0:

                    self.joystick_move(-1)

                elif dy < 0:

                    self.joystick_move(1)

            elif event.type == pygame.JOYAXISMOTION:

                if event.axis == 0:

                    if event.value > 0.8:

                        self.joystick_move(
                            1,
                            change_game=True
                        )

                    elif event.value < -0.8:

                        self.joystick_move(
                            -1,
                            change_game=True
                        )

                elif event.axis == 1:

                    if event.value > 0.8:

                        self.joystick_move(1)

                    elif event.value < -0.8:

                        self.joystick_move(-1)

            elif event.type == pygame.JOYBUTTONDOWN:

                if event.button in (0, 1):

                    self.running = False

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
# START PROGRAM
# ----------------------------------------

if __name__ == "__main__":

    achievements = AchievementsScreen()
    achievements.run()

    sys.exit(0)
