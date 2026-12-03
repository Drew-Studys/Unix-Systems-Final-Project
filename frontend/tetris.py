import pygame
import random
import sys
from pathlib import Path
from collections import deque

PROJECT_DIR = Path(__file__).resolve().parent.parent

if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from backend import players
from backend import scores
from backend import database


# ----------------------------------------
# CONFIGURATION
# ----------------------------------------

WIDTH = 960
HEIGHT = 700
FPS = 60

COLUMNS = 10
ROWS = 20
CELL = 26

BOARD_X = 290
BOARD_Y = 110

BOARD_WIDTH = COLUMNS * CELL
BOARD_HEIGHT = ROWS * CELL

BACKGROUND = (15, 23, 42)
PANEL = (30, 41, 59)
BOARD_COLOR = (8, 13, 28)
GRID_COLOR = (33, 44, 65)

WHITE = (255, 255, 255)
GRAY = (148, 163, 184)
CYAN = (103, 232, 249)
BLUE = (37, 99, 235)
GREEN = (74, 222, 128)
YELLOW = (250, 204, 21)
RED = (251, 113, 133)

PIECES = {
    "I": [
        "....",
        "####",
        "....",
        "...."
    ],
    "O": [
        ".##.",
        ".##.",
        "....",
        "...."
    ],
    "T": [
        ".#..",
        "###.",
        "....",
        "...."
    ],
    "S": [
        ".##.",
        "##..",
        "....",
        "...."
    ],
    "Z": [
        "##..",
        ".##.",
        "....",
        "...."
    ],
    "J": [
        "#...",
        "###.",
        "....",
        "...."
    ],
    "L": [
        "..#.",
        "###.",
        "....",
        "...."
    ]
}

COLORS = {
    "I": (65, 220, 235),
    "O": (250, 204, 21),
    "T": (192, 132, 252),
    "S": (74, 222, 128),
    "Z": (251, 113, 133),
    "J": (96, 165, 250),
    "L": (251, 146, 60)
}

LEFT_KEYS = (
    pygame.K_LEFT,
    pygame.K_4,
    pygame.K_KP4
)

RIGHT_KEYS = (
    pygame.K_RIGHT,
    pygame.K_6,
    pygame.K_KP6
)

UP_KEYS = (
    pygame.K_UP,
    pygame.K_8,
    pygame.K_KP8
)

DOWN_KEYS = (
    pygame.K_DOWN,
    pygame.K_2,
    pygame.K_KP2
)

SELECT_KEYS = (
    pygame.K_5,
    pygame.K_KP5,
    pygame.K_RETURN,
    pygame.K_KP_ENTER,
    pygame.K_SPACE
)


# ----------------------------------------
# TETRIS GAME
# ----------------------------------------

class TetrisGame:

    def __init__(self):

        pygame.init()
        pygame.joystick.init()

        self.screen = pygame.display.set_mode(
            (WIDTH, HEIGHT)
        )

        pygame.display.set_caption(
            "IUP Arcade - Tetris"
        )

        self.clock = pygame.time.Clock()

        self.title_font = pygame.font.SysFont(
            "arial", 46, bold=True
        )

        self.heading_font = pygame.font.SysFont(
            "arial", 30, bold=True
        )

        self.font = pygame.font.SysFont(
            "arial", 23, bold=True
        )

        self.small_font = pygame.font.SysFont(
            "arial", 18
        )

        self.player = players.get_active_player()

        # Achievement storage and notifications.
        database.initialize_database()
        self.achievement_queue = deque()
        self.active_achievement = None
        self.achievement_time = 0
        self.achievement_font = pygame.font.SysFont(
            "arial", 19, bold=True
        )

        self.joysticks = []

        for index in range(
            pygame.joystick.get_count()
        ):

            joystick = pygame.joystick.Joystick(index)
            joystick.init()
            self.joysticks.append(joystick)

        self.running = True
        self.state = "MENU"

        self.menu_options = [
            "START GAME",
            "BACK TO ARCADE"
        ]

        self.menu_selection = 0
        self.last_menu_move = 0

        self.hat_x = 0
        self.hat_y = 0
        self.axis_x = 0
        self.axis_y = 0

        self.left_held = False
        self.right_held = False
        self.down_held = False

        self.move_timer = 0
        self.down_timer = 0

        self.reset_game()
        self.state = "MENU"

    # ----------------------------------------
    # ACHIEVEMENTS
    # ----------------------------------------

    def unlock_achievement(self, name):

        if not self.player or self.player.get("guest", False):
            return

        player_id = self.player.get("id")
        if player_id is None:
            return

        if database.unlock_achievement(player_id, name):
            self.achievement_queue.append(name)
            print("Achievement unlocked:", name)

    def update_achievement_notification(self):

        now = pygame.time.get_ticks()

        if self.active_achievement is not None:
            if now - self.achievement_time >= 3000:
                self.active_achievement = None

        if self.active_achievement is None and self.achievement_queue:
            self.active_achievement = self.achievement_queue.popleft()
            self.achievement_time = now

    def draw_achievement_notification(self):

        if self.active_achievement is None:
            return

        rect = pygame.Rect(572, 590, 310, 68)
        pygame.draw.rect(
            self.screen, (22, 78, 69), rect, border_radius=10
        )
        pygame.draw.rect(
            self.screen, GREEN, rect, 2, border_radius=10
        )
        self.draw_text(
            "ACHIEVEMENT UNLOCKED!",
            self.achievement_font,
            YELLOW,
            (rect.centerx, rect.y + 20)
        )
        self.draw_text(
            self.active_achievement,
            self.achievement_font,
            WHITE,
            (rect.centerx, rect.y + 46)
        )

    # ----------------------------------------
    # RESET GAME
    # ----------------------------------------

    def reset_game(self):

        self.board = [
            [None for _ in range(COLUMNS)]
            for _ in range(ROWS)
        ]

        self.score = 0
        self.lines = 0
        self.level = 1

        self.fall_timer = 0
        self.move_timer = 0
        self.down_timer = 0

        self.left_held = False
        self.right_held = False
        self.down_held = False

        self.hat_x = 0
        self.hat_y = 0
        self.axis_x = 0
        self.axis_y = 0

        self.score_saved = False
        self.result = None

        self.achievement_queue.clear()
        self.active_achievement = None

        self.bag = []
        self.next_type = self.get_next_type()

        self.current = None
        self.spawn_piece()

        if self.state != "FINISHED":
            self.state = "PLAYING"

    # ----------------------------------------
    # PIECE GENERATION
    # ----------------------------------------

    def get_next_type(self):

        if not self.bag:

            self.bag = list(PIECES.keys())
            random.shuffle(self.bag)

        return self.bag.pop()

    def get_cells(self, shape, x, y):

        cells = []

        for row in range(4):
            for column in range(4):

                if shape[row][column] == "#":

                    cells.append((
                        x + column,
                        y + row
                    ))

        return cells

    def spawn_piece(self):

        piece_type = self.next_type

        self.next_type = self.get_next_type()

        self.current = {
            "type": piece_type,
            "shape": PIECES[piece_type][:],
            "x": 3,
            "y": -1
        }

        if not self.valid_position(
            self.current["shape"],
            self.current["x"],
            self.current["y"]
        ):

            self.end_game()

    # ----------------------------------------
    # VALID POSITION
    # ----------------------------------------

    def valid_position(self, shape, x, y):

        cells = self.get_cells(
            shape, x, y
        )

        for cell_x, cell_y in cells:

            if cell_x < 0 or cell_x >= COLUMNS:
                return False

            if cell_y >= ROWS:
                return False

            if cell_y >= 0:

                if self.board[cell_y][cell_x] is not None:
                    return False

        return True

    # ----------------------------------------
    # MOVE PIECE
    # ----------------------------------------

    def move_piece(self, dx, dy):

        if self.state != "PLAYING":
            return False

        piece = self.current

        new_x = piece["x"] + dx
        new_y = piece["y"] + dy

        if self.valid_position(
            piece["shape"],
            new_x,
            new_y
        ):

            piece["x"] = new_x
            piece["y"] = new_y

            return True

        return False

    # ----------------------------------------
    # ROTATE PIECE
    # ----------------------------------------

    def rotate_piece(self):

        if self.state != "PLAYING":
            return

        piece = self.current

        if piece["type"] == "O":
            return

        old_shape = piece["shape"]

        new_shape = [
            "".join(
                old_shape[3 - column][row]
                for column in range(4)
            )
            for row in range(4)
        ]

        # Try small offsets when rotating
        # beside walls or other blocks.
        kicks = [
            (0, 0),
            (-1, 0),
            (1, 0),
            (-2, 0),
            (2, 0),
            (0, -1),
            (-1, -1),
            (1, -1),
            (0, -2)
        ]

        for dx, dy in kicks:

            new_x = piece["x"] + dx
            new_y = piece["y"] + dy

            if self.valid_position(
                new_shape,
                new_x,
                new_y
            ):

                piece["shape"] = new_shape
                piece["x"] = new_x
                piece["y"] = new_y

                return

    # ----------------------------------------
    # DROP PIECE
    # ----------------------------------------

    def soft_drop(self):

        if self.state != "PLAYING":
            return

        if self.move_piece(0, 1):

            self.score += 1

        else:

            self.lock_piece()

    def hard_drop(self):

        if self.state != "PLAYING":
            return

        distance = 0

        while self.move_piece(0, 1):
            distance += 1

        self.score += distance * 2

        self.lock_piece()

    # ----------------------------------------
    # LOCK PIECE
    # ----------------------------------------

    def lock_piece(self):

        if self.state != "PLAYING":
            return

        piece = self.current

        cells = self.get_cells(
            piece["shape"],
            piece["x"],
            piece["y"]
        )

        # If blocks lock above the board,
        # the game is over.
        if any(y < 0 for x, y in cells):

            self.end_game()
            return

        for x, y in cells:

            self.board[y][x] = piece["type"]

        self.clear_lines()

        self.spawn_piece()

        self.fall_timer = 0

    # ----------------------------------------
    # CLEAR LINES
    # ----------------------------------------

    def clear_lines(self):

        remaining_rows = []

        cleared = 0

        for row in self.board:

            if all(cell is not None for cell in row):

                cleared += 1

            else:

                remaining_rows.append(row)

        for _ in range(cleared):

            remaining_rows.insert(
                0,
                [None] * COLUMNS
            )

        self.board = remaining_rows

        if cleared == 0:
            return

        points = {
            1: 100,
            2: 300,
            3: 500,
            4: 800
        }

        self.score += (
            points[cleared] * self.level
        )

        self.lines += cleared

        self.level = self.lines // 10 + 1

        # Unlock only on actual line clears, without changing
        # existing scoring or level calculations.
        self.unlock_achievement("First Line")
        if cleared == 4:
            self.unlock_achievement("Tetris!")
        for target, name in (
            (5, "Tetris Champion"),
            (10, "Tetris Master"),
            (20, "Tetris Legend")
        ):
            if self.level >= target:
                self.unlock_achievement(name)

    # ----------------------------------------
    # FALL SPEED
    # ----------------------------------------

    def get_fall_delay(self):

        # Faster every level.
        # Minimum delay keeps the game playable.
        return max(
            0.09,
            0.75 * (0.82 ** (self.level - 1))
        )

    # ----------------------------------------
    # GHOST PIECE POSITION
    # ----------------------------------------

    def get_ghost_y(self):

        piece = self.current

        ghost_y = piece["y"]

        while self.valid_position(
            piece["shape"],
            piece["x"],
            ghost_y + 1
        ):

            ghost_y += 1

        return ghost_y

    # ----------------------------------------
    # GAME OVER
    # ----------------------------------------

    def end_game(self):

        if self.state == "FINISHED":
            return

        self.state = "FINISHED"

        if self.score_saved:
            return

        self.score_saved = True

        self.result = scores.record_game_score(
            "Tetris",
            self.score
        )

        if self.result["success"]:

            print(
                "Tetris score saved:",
                self.score
            )

            if self.result["new_record"]:
                print("New personal best!")

            for achievement in (
                self.result["achievements"]
            ):

                self.achievement_queue.append(achievement)
                print(
                    "Achievement unlocked:",
                    achievement
                )

        else:

            print(self.result["message"])

    # ----------------------------------------
    # UPDATE CONTROLS
    # ----------------------------------------

    def update_controls(self, dt):

        horizontal = 0

        if self.left_held:
            horizontal -= 1

        if self.right_held:
            horizontal += 1

        if self.hat_x != 0:
            horizontal = self.hat_x

        elif self.axis_x != 0:
            horizontal = self.axis_x

        self.move_timer -= dt

        if horizontal != 0 and self.move_timer <= 0:

            self.move_piece(horizontal, 0)
            self.move_timer = 0.095

        if horizontal == 0:
            self.move_timer = 0

        dropping = (
            self.down_held
            or self.hat_y < 0
            or self.axis_y > 0
        )

        self.down_timer -= dt

        if dropping and self.down_timer <= 0:

            self.soft_drop()
            self.down_timer = 0.055

        if not dropping:
            self.down_timer = 0

    # ----------------------------------------
    # UPDATE GAME
    # ----------------------------------------

    def update(self, dt):

        if self.state != "PLAYING":
            return

        self.update_controls(dt)

        if self.state != "PLAYING":
            return

        self.fall_timer += dt

        if self.fall_timer >= self.get_fall_delay():

            self.fall_timer = 0

            if not self.move_piece(0, 1):
                self.lock_piece()

    # ----------------------------------------
    # DRAW TEXT
    # ----------------------------------------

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

    # ----------------------------------------
    # DRAW BLOCK
    # ----------------------------------------

    def draw_block(self, x, y, color, ghost=False):

        if y < 0:
            return

        rect = pygame.Rect(
            BOARD_X + x * CELL,
            BOARD_Y + y * CELL,
            CELL,
            CELL
        )

        if ghost:

            pygame.draw.rect(
                self.screen,
                color,
                rect.inflate(-4, -4),
                width=2,
                border_radius=3
            )

        else:

            pygame.draw.rect(
                self.screen,
                color,
                rect.inflate(-1, -1),
                border_radius=3
            )

            highlight = (
                min(255, color[0] + 45),
                min(255, color[1] + 45),
                min(255, color[2] + 45)
            )

            pygame.draw.line(
                self.screen,
                highlight,
                (rect.left + 3, rect.top + 3),
                (rect.right - 4, rect.top + 3),
                2
            )

    # ----------------------------------------
    # DRAW BOARD
    # ----------------------------------------

    def draw_board(self):

        board_rect = pygame.Rect(
            BOARD_X,
            BOARD_Y,
            BOARD_WIDTH,
            BOARD_HEIGHT
        )

        pygame.draw.rect(
            self.screen,
            BOARD_COLOR,
            board_rect
        )

        for y in range(ROWS):

            for x in range(COLUMNS):

                rect = pygame.Rect(
                    BOARD_X + x * CELL,
                    BOARD_Y + y * CELL,
                    CELL,
                    CELL
                )

                pygame.draw.rect(
                    self.screen,
                    GRID_COLOR,
                    rect,
                    width=1
                )

                piece_type = self.board[y][x]

                if piece_type is not None:

                    self.draw_block(
                        x,
                        y,
                        COLORS[piece_type]
                    )

        if self.current is not None:

            piece = self.current

            # Draw predicted landing position.
            ghost_y = self.get_ghost_y()

            ghost_cells = self.get_cells(
                piece["shape"],
                piece["x"],
                ghost_y
            )

            for x, y in ghost_cells:

                self.draw_block(
                    x,
                    y,
                    COLORS[piece["type"]],
                    ghost=True
                )

            # Draw current falling piece.
            cells = self.get_cells(
                piece["shape"],
                piece["x"],
                piece["y"]
            )

            for x, y in cells:

                self.draw_block(
                    x,
                    y,
                    COLORS[piece["type"]]
                )

        pygame.draw.rect(
            self.screen,
            CYAN,
            board_rect,
            width=2,
            border_radius=3
        )

    # ----------------------------------------
    # DRAW NEXT PIECE
    # ----------------------------------------

    def draw_next_piece(self):

        pygame.draw.rect(
            self.screen,
            PANEL,
            (590, 300, 215, 140),
            border_radius=10
        )

        self.draw_text(
            "NEXT PIECE",
            self.small_font,
            CYAN,
            (697, 322)
        )

        shape = PIECES[self.next_type]

        cells = self.get_cells(
            shape, 0, 0
        )

        min_x = min(x for x, y in cells)
        max_x = max(x for x, y in cells)

        min_y = min(y for x, y in cells)
        max_y = max(y for x, y in cells)

        preview_cell = 22

        preview_width = (
            max_x - min_x + 1
        ) * preview_cell

        preview_height = (
            max_y - min_y + 1
        ) * preview_cell

        origin_x = 697 - preview_width / 2
        origin_y = 387 - preview_height / 2

        color = COLORS[self.next_type]

        for x, y in cells:

            rect = pygame.Rect(
                round(
                    origin_x
                    + (x - min_x) * preview_cell
                ),
                round(
                    origin_y
                    + (y - min_y) * preview_cell
                ),
                preview_cell - 2,
                preview_cell - 2
            )

            pygame.draw.rect(
                self.screen,
                color,
                rect,
                border_radius=3
            )

    # ----------------------------------------
    # DRAW GAME HEADER
    # ----------------------------------------

    def draw_header(self):

        self.screen.fill(BACKGROUND)

        self.draw_text(
            "IUP ARCADE - TETRIS",
            self.title_font,
            CYAN,
            (WIDTH // 2, 40)
        )

        if self.player is None:

            username = "NO PLAYER"

        else:

            username = self.player["username"]

        self.draw_text(
            f"PLAYER: {username}",
            self.small_font,
            GREEN,
            (WIDTH // 2, 83)
        )

    # ----------------------------------------
    # DRAW SCOREBOARD
    # ----------------------------------------

    def draw_scoreboard(self):

        pygame.draw.rect(
            self.screen,
            PANEL,
            (590, 110, 215, 170),
            border_radius=10
        )

        self.draw_text(
            "SCORE",
            self.small_font,
            CYAN,
            (697, 133)
        )

        self.draw_text(
            f"{self.score:,}",
            self.heading_font,
            WHITE,
            (697, 171)
        )

        self.draw_text(
            f"LEVEL: {self.level}",
            self.font,
            YELLOW,
            (697, 216)
        )

        self.draw_text(
            f"LINES: {self.lines}",
            self.small_font,
            WHITE,
            (697, 253)
        )

    # ----------------------------------------
    # GAME OVER OVERLAY
    # ----------------------------------------

    def draw_overlay(self, heading, lines):

        overlay = pygame.Surface(
            (BOARD_WIDTH, BOARD_HEIGHT),
            pygame.SRCALPHA
        )

        overlay.fill((8, 13, 28, 235))

        self.screen.blit(
            overlay,
            (BOARD_X, BOARD_Y)
        )

        self.draw_text(
            heading,
            self.heading_font,
            YELLOW,
            (BOARD_X + BOARD_WIDTH // 2, 320)
        )

        for index, line in enumerate(lines):

            self.draw_text(
                line,
                self.small_font,
                WHITE,
                (
                    BOARD_X + BOARD_WIDTH // 2,
                    375 + index * 35
                )
            )

    # ----------------------------------------
    # DRAW GAME
    # ----------------------------------------

    def draw_game(self):

        self.draw_header()
        self.draw_board()
        self.draw_scoreboard()
        self.draw_next_piece()

        self.draw_text(
            "4 / 6: MOVE",
            self.small_font,
            GRAY,
            (697, 479)
        )

        self.draw_text(
            "8: ROTATE",
            self.small_font,
            GRAY,
            (697, 512)
        )

        self.draw_text(
            "2: SOFT DROP",
            self.small_font,
            GRAY,
            (697, 545)
        )

        self.draw_text(
            "5: HARD DROP",
            self.small_font,
            GRAY,
            (697, 578)
        )

        if self.state == "PAUSED":

            self.draw_overlay(
                "PAUSED",
                [
                    "Press P to resume"
                ]
            )

        elif self.state == "FINISHED":

            lines = [
                f"Score: {self.score:,}",
                f"Lines: {self.lines}"
            ]

            if self.result is not None:

                if self.result["success"]:

                    if self.result["new_record"]:
                        lines.append(
                            "NEW PERSONAL BEST!"
                        )

                    else:
                        lines.append(
                            "Score saved!"
                        )

                else:

                    lines.append(
                        self.result["message"]
                    )

            lines.append(
                "Press 5 to play again"
            )

            self.draw_overlay(
                "GAME OVER",
                lines
            )

        self.draw_text(
            "P: PAUSE    ESC: MENU",
            self.small_font,
            WHITE,
            (WIDTH // 2, 668)
        )

    # ----------------------------------------
    # MENU
    # ----------------------------------------

    def menu_rects(self):

        return [
            pygame.Rect(
                250, 318, 460, 75
            ),
            pygame.Rect(
                250, 416, 460, 75
            )
        ]

    def draw_menu(self):

        self.screen.fill(BACKGROUND)

        self.draw_text(
            "IUP ARCADE",
            self.title_font,
            CYAN,
            (WIDTH // 2, 90)
        )

        self.draw_text(
            "TETRIS",
            self.heading_font,
            YELLOW,
            (WIDTH // 2, 175)
        )

        self.draw_text(
            "STACK BLOCKS AND CLEAR LINES",
            self.small_font,
            GRAY,
            (WIDTH // 2, 222)
        )

        for index, rect in enumerate(
            self.menu_rects()
        ):

            selected = (
                index == self.menu_selection
            )

            color = (
                BLUE if selected else PANEL
            )

            pygame.draw.rect(
                self.screen,
                color,
                rect,
                border_radius=12
            )

            if selected:

                pygame.draw.rect(
                    self.screen,
                    CYAN,
                    rect,
                    width=2,
                    border_radius=12
                )

            self.draw_text(
                self.menu_options[index],
                self.font,
                WHITE,
                rect.center
            )

        self.draw_text(
            "8 / 2: MOVE    5: SELECT",
            self.small_font,
            GRAY,
            (WIDTH // 2, 565)
        )

        self.draw_text(
            "CLEAR LINES TO INCREASE YOUR SCORE",
            self.small_font,
            GREEN,
            (WIDTH // 2, 609)
        )

    # ----------------------------------------
    # DRAW
    # ----------------------------------------

    def draw(self):

        if self.state == "MENU":
            self.draw_menu()

        else:
            self.draw_game()

        self.draw_achievement_notification()
        pygame.display.flip()

    # ----------------------------------------
    # MENU CONTROLS
    # ----------------------------------------

    def move_menu(self, amount):

        self.menu_selection = (
            self.menu_selection + amount
        ) % len(self.menu_options)

    def joystick_menu(self, amount):

        now = pygame.time.get_ticks()

        if (
            now - self.last_menu_move
            >= 180
        ):

            self.move_menu(amount)
            self.last_menu_move = now

    def choose_menu(self):

        if self.menu_selection == 0:

            self.reset_game()

        else:

            self.running = False

    # ----------------------------------------
    # SELECT BUTTON
    # ----------------------------------------

    def select_button(self):

        if self.state == "MENU":

            self.choose_menu()

        elif self.state == "FINISHED":

            self.reset_game()

        elif self.state == "PLAYING":

            self.hard_drop()

    # ----------------------------------------
    # KEYBOARD CONTROLS
    # ----------------------------------------

    def key_down(self, key):

        if key == pygame.K_ESCAPE:

            if self.state == "MENU":

                self.running = False

            else:

                self.state = "MENU"
                self.menu_selection = 0

            return

        if key == pygame.K_p:

            if self.state == "PLAYING":

                self.state = "PAUSED"

            elif self.state == "PAUSED":

                self.state = "PLAYING"

            return

        if self.state == "MENU":

            if key in UP_KEYS:

                self.move_menu(-1)

            elif key in DOWN_KEYS:

                self.move_menu(1)

            elif key in SELECT_KEYS:

                self.choose_menu()

            return

        if self.state != "PLAYING":
            return

        if key in LEFT_KEYS:

            self.left_held = True
            self.move_piece(-1, 0)
            self.move_timer = 0.18

        elif key in RIGHT_KEYS:

            self.right_held = True
            self.move_piece(1, 0)
            self.move_timer = 0.18

        elif key in UP_KEYS:

            self.rotate_piece()

        elif key in DOWN_KEYS:

            self.down_held = True
            self.soft_drop()
            self.down_timer = 0.055

        elif key in SELECT_KEYS:

            self.select_button()

    def key_up(self, key):

        if key in LEFT_KEYS:
            self.left_held = False

        elif key in RIGHT_KEYS:
            self.right_held = False

        elif key in DOWN_KEYS:
            self.down_held = False

    # ----------------------------------------
    # JOYSTICK CONTROLS
    # ----------------------------------------

    def joystick_hat(self, value):

        dx, dy = value

        if self.state == "MENU":

            if dy > 0:
                self.joystick_menu(-1)

            elif dy < 0:
                self.joystick_menu(1)

            return

        if self.state != "PLAYING":
            return

        previous_y = self.hat_y

        self.hat_x = dx
        self.hat_y = dy

        if dy > 0 and previous_y <= 0:
            self.rotate_piece()

    def joystick_axis(self, event):

        if self.state == "MENU":

            if event.axis == 1:

                if event.value < -0.8:
                    self.joystick_menu(-1)

                elif event.value > 0.8:
                    self.joystick_menu(1)

            return

        if self.state != "PLAYING":
            return

        if event.axis == 0:

            if event.value < -0.35:
                self.axis_x = -1

            elif event.value > 0.35:
                self.axis_x = 1

            else:
                self.axis_x = 0

        elif event.axis == 1:

            if event.value > 0.35:
                self.axis_y = 1

            elif event.value < -0.35:

                if self.axis_y >= 0:
                    self.rotate_piece()

                self.axis_y = -1

            else:
                self.axis_y = 0

    # ----------------------------------------
    # MOUSE
    # ----------------------------------------

    def handle_mouse(self, event):

        if self.state != "MENU":
            return

        for index, rect in enumerate(
            self.menu_rects()
        ):

            if rect.collidepoint(event.pos):

                self.menu_selection = index

                if event.type == pygame.MOUSEBUTTONDOWN:

                    self.choose_menu()

                break

    # ----------------------------------------
    # EVENTS
    # ----------------------------------------

    def handle_events(self):

        for event in pygame.event.get():

            if event.type == pygame.QUIT:

                self.running = False

            elif event.type == pygame.KEYDOWN:

                self.key_down(event.key)

            elif event.type == pygame.KEYUP:

                self.key_up(event.key)

            elif event.type == pygame.JOYHATMOTION:

                self.joystick_hat(event.value)

            elif event.type == pygame.JOYAXISMOTION:

                self.joystick_axis(event)

            elif event.type == pygame.JOYBUTTONDOWN:

                if event.button == 0:

                    self.select_button()

                elif event.button == 1:

                    if self.state == "MENU":

                        self.running = False

                    else:

                        self.state = "MENU"

            elif event.type in (
                pygame.MOUSEMOTION,
                pygame.MOUSEBUTTONDOWN
            ):

                if (
                    event.type == pygame.MOUSEMOTION
                    or event.button == 1
                ):

                    self.handle_mouse(event)

    # ----------------------------------------
    # MAIN LOOP
    # ----------------------------------------

    def run(self):

        while self.running:

            dt = self.clock.tick(FPS) / 1000.0
            dt = min(dt, 0.05)

            self.handle_events()
            self.update(dt)
            self.update_achievement_notification()
            self.draw()

        pygame.quit()


# ----------------------------------------
# START
# ----------------------------------------

if __name__ == "__main__":

    game = TetrisGame()
    game.run()

    sys.exit(0)
