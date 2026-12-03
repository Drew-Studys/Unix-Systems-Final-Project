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

GRID_SIZE = 4
CELL_SIZE = 105
CELL_GAP = 10

BOARD_SIZE = (
    GRID_SIZE * CELL_SIZE
    + (GRID_SIZE + 1) * CELL_GAP
)

BOARD_X = (WIDTH - BOARD_SIZE) // 2
BOARD_Y = 158

BACKGROUND = (15, 23, 42)
PANEL = (30, 41, 59)
BLUE = (37, 99, 235)
CYAN = (103, 232, 249)
WHITE = (255, 255, 255)
GRAY = (148, 163, 184)
GREEN = (74, 222, 128)
YELLOW = (250, 204, 21)
RED = (251, 113, 133)

BOARD_COLOR = (52, 65, 83)
EMPTY_COLOR = (68, 82, 104)

TILE_COLORS = {
    2: (238, 228, 218),
    4: (237, 224, 200),
    8: (242, 177, 121),
    16: (245, 149, 99),
    32: (246, 124, 95),
    64: (246, 94, 59),
    128: (237, 207, 114),
    256: (237, 204, 97),
    512: (237, 200, 80),
    1024: (237, 197, 63),
    2048: (237, 194, 46)
}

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

SELECT_KEYS = (
    pygame.K_RETURN,
    pygame.K_KP_ENTER,
    pygame.K_5,
    pygame.K_KP5,
    pygame.K_SPACE
)


# ----------------------------------------
# 2048 GAME
# ----------------------------------------

class Game2048:

    def __init__(self):

        pygame.init()
        pygame.joystick.init()

        self.screen = pygame.display.set_mode(
            (WIDTH, HEIGHT)
        )

        pygame.display.set_caption(
            "IUP Arcade - 2048"
        )

        self.clock = pygame.time.Clock()

        self.title_font = pygame.font.SysFont(
            "arial", 48, bold=True
        )

        self.heading_font = pygame.font.SysFont(
            "arial", 32, bold=True
        )

        self.font = pygame.font.SysFont(
            "arial", 26, bold=True
        )

        self.tile_font = pygame.font.SysFont(
            "arial", 40, bold=True
        )

        self.small_font = pygame.font.SysFont(
            "arial", 18
        )

        self.player = players.get_active_player()

        # Achievement notification setup.
        database.initialize_database()
        self.achievement_queue = deque()
        self.active_achievement = None
        self.achievement_time = 0
        self.achievement_font = pygame.font.SysFont(
            "arial", 17, bold=True
        )

        self.running = True

        self.menu_options = [
            "START GAME",
            "BACK TO ARCADE"
        ]

        self.menu_selection = 0
        self.last_joystick_move = 0

        self.joysticks = []

        for index in range(
            pygame.joystick.get_count()
        ):

            joystick = pygame.joystick.Joystick(index)
            joystick.init()

            self.joysticks.append(joystick)

        self.reset_game()

        # Start at the game menu.
        self.state = "MENU"

    # ----------------------------------------
    # ACHIEVEMENTS
    # ----------------------------------------

    def unlock_achievement(self, name):

        if self.player is None or self.player.get("guest", False):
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

        rect = pygame.Rect(715, 260, 238, 70)
        pygame.draw.rect(
            self.screen, (22, 78, 69), rect, border_radius=10
        )
        pygame.draw.rect(
            self.screen, GREEN, rect, 2, border_radius=10
        )
        self.draw_text(
            "ACHIEVEMENT UNLOCKED!",
            self.achievement_font, YELLOW,
            (rect.centerx, rect.y + 20)
        )
        self.draw_text(
            self.active_achievement,
            self.achievement_font, WHITE,
            (rect.centerx, rect.y + 47)
        )

    # ----------------------------------------
    # RESET GAME
    # ----------------------------------------

    def reset_game(self):

        self.board = [
            [0 for _ in range(GRID_SIZE)]
            for _ in range(GRID_SIZE)
        ]

        self.score = 0
        self.moves = 0

        self.won_before = False
        self.continue_after_win = False

        self.score_saved = False
        self.result = None

        self.achievement_queue.clear()
        self.active_achievement = None

        self.add_random_tile()
        self.add_random_tile()

        self.state = "PLAYING"

    # ----------------------------------------
    # ADD RANDOM TILE
    # ----------------------------------------

    def add_random_tile(self):

        empty_cells = []

        for row in range(GRID_SIZE):
            for column in range(GRID_SIZE):

                if self.board[row][column] == 0:

                    empty_cells.append(
                        (row, column)
                    )

        if not empty_cells:
            return False

        row, column = random.choice(
            empty_cells
        )

        # 90% chance of 2.
        # 10% chance of 4.
        value = random.choices(
            [2, 4],
            weights=[90, 10]
        )[0]

        self.board[row][column] = value

        return True

    # ----------------------------------------
    # MERGE ONE ROW
    # ----------------------------------------

    def merge_line(self, line):

        # Remove empty spaces.
        numbers = [
            number
            for number in line
            if number != 0
        ]

        merged = []
        points = 0

        index = 0

        while index < len(numbers):

            if (
                index + 1 < len(numbers)
                and numbers[index]
                == numbers[index + 1]
            ):

                new_value = numbers[index] * 2

                merged.append(new_value)

                points += new_value

                index += 2

            else:

                merged.append(numbers[index])
                index += 1

        # Fill remaining spaces with zeros.
        while len(merged) < GRID_SIZE:
            merged.append(0)

        return merged, points

    # ----------------------------------------
    # MOVE BOARD
    # ----------------------------------------

    def move(self, direction):

        if self.state != "PLAYING":
            return

        old_board = [
            row[:]
            for row in self.board
        ]

        new_board = [
            [0 for _ in range(GRID_SIZE)]
            for _ in range(GRID_SIZE)
        ]

        points_earned = 0

        if direction == "LEFT":

            for row in range(GRID_SIZE):

                merged, points = self.merge_line(
                    self.board[row]
                )

                new_board[row] = merged
                points_earned += points

        elif direction == "RIGHT":

            for row in range(GRID_SIZE):

                reversed_line = (
                    self.board[row][::-1]
                )

                merged, points = self.merge_line(
                    reversed_line
                )

                new_board[row] = merged[::-1]
                points_earned += points

        elif direction == "UP":

            for column in range(GRID_SIZE):

                line = [
                    self.board[row][column]
                    for row in range(GRID_SIZE)
                ]

                merged, points = self.merge_line(
                    line
                )

                for row in range(GRID_SIZE):

                    new_board[row][column] = (
                        merged[row]
                    )

                points_earned += points

        elif direction == "DOWN":

            for column in range(GRID_SIZE):

                line = [
                    self.board[row][column]
                    for row in range(
                        GRID_SIZE - 1, -1, -1
                    )
                ]

                merged, points = self.merge_line(
                    line
                )

                merged.reverse()

                for row in range(GRID_SIZE):

                    new_board[row][column] = (
                        merged[row]
                    )

                points_earned += points

        # Only count successful moves.
        if new_board == old_board:
            return

        self.board = new_board

        self.score += points_earned
        self.moves += 1

        # Check achievements after a successful move.
        if points_earned > 0:
            self.unlock_achievement("First Merge")

        highest_tile = max(max(row) for row in self.board)
        for threshold, name in (
            (128, "Getting Bigger"),
            (512, "2048 Champion"),
            (1024, "2048 Master"),
            (2048, "2048 Legend")
        ):
            if highest_tile >= threshold:
                self.unlock_achievement(name)

        self.add_random_tile()

        # Reaching 2048 shows the win screen
        # only once during a game.
        if (
            not self.won_before
            and self.has_winning_tile()
        ):

            self.won_before = True
            self.state = "WON"
            return

        if not self.has_moves():
            self.end_game()

    # ----------------------------------------
    # CHECK FOR 2048
    # ----------------------------------------

    def has_winning_tile(self):

        for row in self.board:

            if any(
                value >= 2048
                for value in row
            ):

                return True

        return False

    # ----------------------------------------
    # CHECK AVAILABLE MOVES
    # ----------------------------------------

    def has_moves(self):

        for row in range(GRID_SIZE):
            for column in range(GRID_SIZE):

                value = self.board[row][column]

                # Any empty cell means moves remain.
                if value == 0:
                    return True

                # Check the cell to the right.
                if column + 1 < GRID_SIZE:

                    if (
                        value
                        == self.board[row][column + 1]
                    ):

                        return True

                # Check the cell below.
                if row + 1 < GRID_SIZE:

                    if (
                        value
                        == self.board[row + 1][column]
                    ):

                        return True

        return False

    # ----------------------------------------
    # GAME OVER / SAVE SCORE
    # ----------------------------------------

    def end_game(self):

        if self.state == "FINISHED":
            return

        self.state = "FINISHED"

        if self.score_saved:
            return

        self.score_saved = True

        self.result = scores.record_game_score(
            "2048",
            self.score
        )

        if self.result["success"]:

            print(
                "2048 score saved:",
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
    # TEXT HELPER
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
    # DRAW ONE TILE
    # ----------------------------------------

    def draw_tile(
        self,
        row,
        column,
        value
    ):

        x = (
            BOARD_X
            + CELL_GAP
            + column * (CELL_SIZE + CELL_GAP)
        )

        y = (
            BOARD_Y
            + CELL_GAP
            + row * (CELL_SIZE + CELL_GAP)
        )

        rect = pygame.Rect(
            x,
            y,
            CELL_SIZE,
            CELL_SIZE
        )

        if value == 0:

            color = EMPTY_COLOR

        else:

            color = TILE_COLORS.get(
                value,
                (60, 58, 45)
            )

        pygame.draw.rect(
            self.screen,
            color,
            rect,
            border_radius=9
        )

        if value == 0:
            return

        if value <= 4:

            text_color = (105, 95, 86)

        else:

            text_color = WHITE

        # Smaller text for large tile values.
        if value < 100:

            font = self.tile_font

        elif value < 1000:

            font = self.font

        else:

            font = pygame.font.SysFont(
                "arial", 25, bold=True
            )

        self.draw_text(
            str(value),
            font,
            text_color,
            rect.center
        )

    # ----------------------------------------
    # DRAW BOARD
    # ----------------------------------------

    def draw_board(self):

        board_rect = pygame.Rect(
            BOARD_X,
            BOARD_Y,
            BOARD_SIZE,
            BOARD_SIZE
        )

        pygame.draw.rect(
            self.screen,
            BOARD_COLOR,
            board_rect,
            border_radius=12
        )

        for row in range(GRID_SIZE):

            for column in range(GRID_SIZE):

                self.draw_tile(
                    row,
                    column,
                    self.board[row][column]
                )

        pygame.draw.rect(
            self.screen,
            CYAN,
            board_rect,
            width=2,
            border_radius=12
        )

    # ----------------------------------------
    # DRAW HEADER
    # ----------------------------------------

    def draw_header(self):

        self.screen.fill(BACKGROUND)

        self.draw_text(
            "IUP ARCADE - 2048",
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
            (WIDTH // 2, 88)
        )

        # Score panel above the board.
        score_rect = pygame.Rect(
            BOARD_X,
            111,
            BOARD_SIZE,
            40
        )

        pygame.draw.rect(
            self.screen,
            PANEL,
            score_rect,
            border_radius=8
        )

        self.draw_text(
            f"SCORE: {self.score:,}",
            self.font,
            WHITE,
            (WIDTH // 2 - 92, 131)
        )

        self.draw_text(
            f"MOVES: {self.moves}",
            self.small_font,
            CYAN,
            (WIDTH // 2 + 127, 131)
        )

    # ----------------------------------------
    # DRAW OVERLAY
    # ----------------------------------------

    def draw_overlay(
        self,
        heading,
        lines,
        heading_color=YELLOW
    ):

        overlay = pygame.Surface(
            (BOARD_SIZE, BOARD_SIZE),
            pygame.SRCALPHA
        )

        overlay.fill((8, 13, 28, 230))

        self.screen.blit(
            overlay,
            (BOARD_X, BOARD_Y)
        )

        center_y = (
            BOARD_Y + BOARD_SIZE // 2
        )

        self.draw_text(
            heading,
            self.heading_font,
            heading_color,
            (WIDTH // 2, center_y - 92)
        )

        for index, line in enumerate(lines):

            self.draw_text(
                line,
                self.small_font,
                WHITE,
                (
                    WIDTH // 2,
                    center_y - 28 + index * 39
                )
            )

    # ----------------------------------------
    # DRAW GAME
    # ----------------------------------------

    def draw_game(self):

        self.draw_header()
        self.draw_board()

        if self.state == "PAUSED":

            self.draw_overlay(
                "PAUSED",
                [
                    "Press P to resume",
                    "ESC to return to menu"
                ]
            )

        elif self.state == "WON":

            self.draw_overlay(
                "YOU REACHED 2048!",
                [
                    f"Score: {self.score:,}",
                    "Press 5 to keep playing",
                    "ESC to return to menu"
                ],
                GREEN
            )

        elif self.state == "FINISHED":

            lines = [
                f"Final Score: {self.score:,}",
                f"Total Moves: {self.moves}"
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

            lines.append(
                "ESC to return to menu"
            )

            self.draw_overlay(
                "GAME OVER",
                lines,
                RED
            )

        self.draw_text(
            "8: UP   2: DOWN   4: LEFT   6: RIGHT",
            self.small_font,
            GRAY,
            (WIDTH // 2, 648)
        )

        self.draw_text(
            "P: PAUSE    ESC: BACK",
            self.small_font,
            WHITE,
            (WIDTH // 2, 677)
        )

    # ----------------------------------------
    # MENU RECTANGLES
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

    # ----------------------------------------
    # DRAW MENU
    # ----------------------------------------

    def draw_menu(self):

        self.screen.fill(BACKGROUND)

        self.draw_text(
            "IUP ARCADE",
            self.title_font,
            CYAN,
            (WIDTH // 2, 88)
        )

        self.draw_text(
            "2048",
            self.heading_font,
            YELLOW,
            (WIDTH // 2, 171)
        )

        self.draw_text(
            "COMBINE TILES TO REACH 2048",
            self.small_font,
            GRAY,
            (WIDTH // 2, 220)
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
            (WIDTH // 2, 563)
        )

        self.draw_text(
            "JOIN MATCHING NUMBERS TO SCORE",
            self.small_font,
            GREEN,
            (WIDTH // 2, 610)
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
    # MENU MOVEMENT
    # ----------------------------------------

    def move_menu(self, amount):

        self.menu_selection = (
            self.menu_selection + amount
        ) % len(self.menu_options)

    def joystick_menu(self, amount):

        now = pygame.time.get_ticks()

        if (
            now - self.last_joystick_move
            >= 180
        ):

            self.move_menu(amount)
            self.last_joystick_move = now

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

        elif self.state == "WON":

            self.continue_after_win = True
            self.state = "PLAYING"

            if not self.has_moves():
                self.end_game()

    # ----------------------------------------
    # KEYBOARD INPUT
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

        if key in SELECT_KEYS:

            self.select_button()
            return

        if self.state != "PLAYING":
            return

        if key in UP_KEYS:

            self.move("UP")

        elif key in DOWN_KEYS:

            self.move("DOWN")

        elif key in LEFT_KEYS:

            self.move("LEFT")

        elif key in RIGHT_KEYS:

            self.move("RIGHT")

    # ----------------------------------------
    # JOYSTICK HAT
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

        if dy > 0:

            self.move("UP")

        elif dy < 0:

            self.move("DOWN")

        elif dx < 0:

            self.move("LEFT")

        elif dx > 0:

            self.move("RIGHT")

    # ----------------------------------------
    # JOYSTICK AXIS
    # ----------------------------------------

    def joystick_axis(self, event):

        now = pygame.time.get_ticks()

        if (
            now - self.last_joystick_move
            < 170
        ):
            return

        if self.state == "MENU":

            if event.axis == 1:

                if event.value < -0.8:

                    self.joystick_menu(-1)

                elif event.value > 0.8:

                    self.joystick_menu(1)

            return

        if self.state != "PLAYING":
            return

        direction = None

        if event.axis == 0:

            if event.value < -0.8:

                direction = "LEFT"

            elif event.value > 0.8:

                direction = "RIGHT"

        elif event.axis == 1:

            if event.value < -0.8:

                direction = "UP"

            elif event.value > 0.8:

                direction = "DOWN"

        if direction is not None:

            self.move(direction)
            self.last_joystick_move = now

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

                if (
                    event.type
                    == pygame.MOUSEBUTTONDOWN
                ):

                    self.choose_menu()

                break

    # ----------------------------------------
    # HANDLE EVENTS
    # ----------------------------------------

    def handle_events(self):

        for event in pygame.event.get():

            if event.type == pygame.QUIT:

                self.running = False

            elif event.type == pygame.KEYDOWN:

                self.key_down(event.key)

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
                        self.menu_selection = 0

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

            self.clock.tick(FPS)

            self.handle_events()
            self.update_achievement_notification()
            self.draw()

        pygame.quit()


# ----------------------------------------
# START GAME
# ----------------------------------------

if __name__ == "__main__":

    game = Game2048()
    game.run()

    sys.exit(0)
