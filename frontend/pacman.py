import pygame
import random
import math
import sys
from pathlib import Path
from collections import deque

# ----------------------------------------
# PROJECT IMPORTS
# ----------------------------------------

PROJECT_DIR = Path(__file__).resolve().parent.parent

if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from backend import players
from backend import scores
from backend import database
from backend.audio import ArcadeAudio


# ----------------------------------------
# CONFIGURATION
# ----------------------------------------

WIDTH = 960
HEIGHT = 700
FPS = 60

CELL = 24
BOARD_X = 228
BOARD_Y = 129

BACKGROUND = (15, 23, 42)
BOARD_COLOR = (5, 7, 18)
BLUE = (35, 65, 215)
WHITE = (255, 255, 255)
GRAY = (148, 163, 184)
CYAN = (103, 232, 249)
YELLOW = (255, 221, 35)
DOT_COLOR = (255, 192, 172)
GREEN = (74, 222, 128)
RED = (250, 75, 75)

GHOST_COLORS = [
    (245, 55, 65),
    (255, 170, 205),
    (65, 225, 235),
    (255, 175, 65)
]

UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

DIRECTIONS = [UP, LEFT, DOWN, RIGHT]

OPPOSITES = {
    UP: DOWN,
    DOWN: UP,
    LEFT: RIGHT,
    RIGHT: LEFT
}

MOVE_KEYS = {
    pygame.K_UP: UP,
    pygame.K_8: UP,
    pygame.K_KP8: UP,
    pygame.K_DOWN: DOWN,
    pygame.K_2: DOWN,
    pygame.K_KP2: DOWN,
    pygame.K_LEFT: LEFT,
    pygame.K_4: LEFT,
    pygame.K_KP4: LEFT,
    pygame.K_RIGHT: RIGHT,
    pygame.K_6: RIGHT,
    pygame.K_KP6: RIGHT
}

SELECT_KEYS = (
    pygame.K_RETURN,
    pygame.K_KP_ENTER,
    pygame.K_5,
    pygame.K_KP5
)


# ----------------------------------------
# MAZE
# ----------------------------------------

MAZE = [
    "#####################",
    "#.........#.........#",
    "#.###.###.#.###.###.#",
    "#o..#..... .....#..o#",
    "###.#.### # ###.#.###",
    "#...#...# # #...#...#",
    "#.#####.# # #.#####.#",
    "#.......#   #.......#",
    "#.###.#.#####.#.###.#",
    "#...#.#..   ..#.#...#",
    "###.#.###   ###.#.###",
    "#...#.#..   ..#.#...#",
    "#.###.#.#####.#.###.#",
    "#.......#   #.......#",
    "#.#####.# # #.#####.#",
    "#...#...# # #...#...#",
    "###.#.### # ###.#.###",
    "#o..#..... .....#..o#",
    "#.###.###.#.###.###.#",
    "#.........#.........#",
    "#####################"
]

ROWS = len(MAZE)
COLUMNS = len(MAZE[0])

PLAYER_START = (10, 17)

GHOST_STARTS = [
    (9, 10),
    (10, 10),
    (11, 10),
    (10, 9)
]

FRUIT_POSITION = (10, 13)

SCATTER_TARGETS = [
    (19, 1),
    (1, 1),
    (19, 19),
    (1, 19)
]


# ----------------------------------------
# GHOST CLASS
# ----------------------------------------

class Ghost:

    def __init__(self, index):
        self.index = index
        self.start = GHOST_STARTS[index]
        self.color = GHOST_COLORS[index]
        self.reset()

    def reset(self):
        self.position = self.start
        self.previous_position = self.start
        self.direction = random.choice(DIRECTIONS)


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
# PAC-MAN GAME
# ----------------------------------------

class PacmanGame:

    def __init__(self):

        pygame.init()
        pygame.joystick.init()

        self.screen = create_arcade_display()

        pygame.display.set_caption(
            "IUP Arcade - Pac-Man"
        )

        self.clock = pygame.time.Clock()

        self.title_font = pygame.font.SysFont(
            "arial", 43, bold=True
        )

        self.font = pygame.font.SysFont(
            "arial", 24, bold=True
        )

        self.small_font = pygame.font.SysFont(
            "arial", 18
        )

        self.player = players.get_active_player()
        self.running = True

        self.audio = ArcadeAudio()
        self.audio.play_background("pacman")

        self.joysticks = []

        for index in range(pygame.joystick.get_count()):
            joystick = pygame.joystick.Joystick(index)
            joystick.init()
            self.joysticks.append(joystick)

        self.axis_time = 0
        self.walls = set()

        for y, row in enumerate(MAZE):
            for x, tile in enumerate(row):
                if tile == "#":
                    self.walls.add((x, y))

        self.ghosts = [
            Ghost(index)
            for index in range(4)
        ]

        # Achievement setup happens once,
        # not during the animation loop.
        database.initialize_database()

        self.achievement_queue = deque()
        self.active_achievement = None
        self.achievement_time = 0

        self.toast_font = pygame.font.SysFont(
            "arial", 17, bold=True
        )

        self.reset_game()

    # ------------------------------------
    # ACHIEVEMENTS
    # ------------------------------------

    def unlock_achievement(self, name):

        if self.player is None:
            return

        if self.player.get("guest", False):
            return

        player_id = self.player.get("id")

        if player_id is None:
            return

        if database.unlock_achievement(player_id, name):
            self.achievement_queue.append(name)
            self.audio.play_effect("achievement")
            print("Achievement unlocked:", name)

    def update_achievement_notification(self):

        now = pygame.time.get_ticks()

        if self.active_achievement is not None:

            if now - self.achievement_time >= 3000:
                self.active_achievement = None

        if (
            self.active_achievement is None
            and self.achievement_queue
        ):
            self.active_achievement = (
                self.achievement_queue.popleft()
            )
            self.achievement_time = now

    def draw_achievement_notification(self):

        if self.active_achievement is None:
            return

        # Display beside the maze without
        # covering Pac-Man or the ghosts.
        rect = pygame.Rect(
            740, 180, 210, 64
        )

        pygame.draw.rect(
            self.screen,
            (22, 78, 69),
            rect,
            border_radius=9
        )

        pygame.draw.rect(
            self.screen,
            GREEN,
            rect,
            2,
            border_radius=9
        )

        self.draw_text(
            "ACHIEVEMENT UNLOCKED",
            self.toast_font,
            YELLOW,
            (rect.centerx, rect.y + 19)
        )

        self.draw_text(
            self.active_achievement,
            self.toast_font,
            WHITE,
            (rect.centerx, rect.y + 44)
        )

    # ------------------------------------
    # RESET GAME
    # ------------------------------------

    def reset_game(self):

        self.score = 0
        self.lives = 3
        self.level = 1

        self.game_over = False
        self.won = False
        self.paused = False
        self.started = False

        self.result = None
        self.score_saved = False

        # Ghosts eaten during this game.
        self.ghosts_eaten = 0

        self.achievement_queue.clear()
        self.active_achievement = None

        self.load_level()

    # ------------------------------------
    # LOAD LEVEL
    # ------------------------------------

    def load_level(self):

        self.dots = set()
        self.power_pellets = set()

        for y, row in enumerate(MAZE):
            for x, tile in enumerate(row):

                position = (x, y)

                if tile == ".":
                    self.dots.add(position)

                elif tile == "o":
                    self.power_pellets.add(position)

        self.dots.discard(PLAYER_START)
        self.dots.discard(FRUIT_POSITION)

        for position in GHOST_STARTS:
            self.dots.discard(position)

        self.fruit_visible = False
        self.fruit_collected = False
        self.fruit_spawned = False
        self.fruit_spawn_time = 0

        self.total_dots = (
            len(self.dots)
            + len(self.power_pellets)
        )

        self.power_end = 0
        self.ghost_combo = 0

        self.level_start_time = pygame.time.get_ticks()

        self.reset_positions()

    # ------------------------------------
    # RESET POSITIONS
    # ------------------------------------

    def reset_positions(self):

        self.position = PLAYER_START
        self.previous_position = PLAYER_START

        self.direction = LEFT
        self.next_direction = LEFT

        for ghost in self.ghosts:
            ghost.reset()

        now = pygame.time.get_ticks()

        self.last_player_move = now
        self.last_ghost_move = now

        self.invincible_until = now + 1800

        self.power_end = 0
        self.ghost_combo = 0

    # ------------------------------------
    # MAZE HELPERS
    # ------------------------------------

    def is_open(self, position):

        x, y = position

        return (
            0 <= x < COLUMNS
            and 0 <= y < ROWS
            and position not in self.walls
        )

    def next_position(self, position, direction):

        return (
            position[0] + direction[0],
            position[1] + direction[1]
        )

    def valid_directions(self, position):

        return [
            direction
            for direction in DIRECTIONS
            if self.is_open(
                self.next_position(position, direction)
            )
        ]

    def cell_center(self, position):

        return (
            BOARD_X + position[0] * CELL + CELL // 2,
            BOARD_Y + position[1] * CELL + CELL // 2
        )

    # ------------------------------------
    # SMOOTH MOVEMENT
    # ------------------------------------

    def smooth_center(
        self,
        previous,
        current,
        move_time,
        move_delay
    ):

        if (
            previous == current
            or not self.started
            or self.paused
            or self.game_over
        ):
            return self.cell_center(current)

        now = pygame.time.get_ticks()
        elapsed = now - move_time

        progress = max(
            0.0,
            min(1.0, elapsed / move_delay)
        )

        start_x, start_y = self.cell_center(previous)
        end_x, end_y = self.cell_center(current)

        smooth_x = start_x + (
            end_x - start_x
        ) * progress

        smooth_y = start_y + (
            end_y - start_y
        ) * progress

        return (
            round(smooth_x),
            round(smooth_y)
        )

    # ------------------------------------
    # SHORTEST PATH DISTANCES
    # ------------------------------------

    def get_distances(self, target):

        if not self.is_open(target):

            open_cells = [
                (x, y)
                for y in range(ROWS)
                for x in range(COLUMNS)
                if self.is_open((x, y))
            ]

            target = min(
                open_cells,
                key=lambda p: (
                    abs(p[0] - target[0])
                    + abs(p[1] - target[1])
                )
            )

        distances = {target: 0}
        queue = deque([target])

        while queue:

            position = queue.popleft()

            for direction in DIRECTIONS:

                neighbor = self.next_position(
                    position,
                    direction
                )

                if not self.is_open(neighbor):
                    continue

                if neighbor in distances:
                    continue

                distances[neighbor] = (
                    distances[position] + 1
                )

                queue.append(neighbor)

        return distances

    # ------------------------------------
    # PLAYER MOVEMENT
    # ------------------------------------

    def change_direction(self, direction):

        if self.game_over or self.paused:
            return

        self.next_direction = direction

        if not self.started:

            self.started = True
            now = pygame.time.get_ticks()

            self.last_player_move = now
            self.last_ghost_move = now
            self.level_start_time = now

    def move_player(self):

        self.previous_position = self.position

        next_turn = self.next_position(
            self.position,
            self.next_direction
        )

        if self.is_open(next_turn):
            self.direction = self.next_direction

        next_cell = self.next_position(
            self.position,
            self.direction
        )

        if not self.is_open(next_cell):
            return

        self.position = next_cell

        # Eat dot
        if self.position in self.dots:

            self.dots.remove(self.position)
            self.score += 10
            self.audio.play_effect("pacman_chomp")

        # Eat power pellet
        if self.position in self.power_pellets:

            self.power_pellets.remove(self.position)
            self.score += 50
            self.audio.play_effect("pacman_chomp")

            self.power_end = (
                pygame.time.get_ticks() + 8000
            )

            self.ghost_combo = 0

        # Collect bonus fruit
        if (
            self.fruit_visible
            and self.position == FRUIT_POSITION
        ):

            self.score += 100 * self.level

            self.fruit_visible = False
            self.fruit_collected = True

        remaining = (
            len(self.dots)
            + len(self.power_pellets)
        )

        if (
            not self.fruit_spawned
            and remaining <= self.total_dots // 2
        ):

            self.fruit_spawned = True
            self.fruit_visible = True

            self.fruit_spawn_time = (
                pygame.time.get_ticks()
            )

        self.check_collisions()

        if (
            not self.game_over
            and not self.dots
            and not self.power_pellets
        ):
            self.next_level()

    # ------------------------------------
    # GHOST AI
    # ------------------------------------

    def get_ghost_target(self, ghost):

        # Red ghost
        if ghost.index == 0:
            return self.position

        # Pink ghost
        if ghost.index == 1:

            dx, dy = self.direction

            return (
                self.position[0] + dx * 4,
                self.position[1] + dy * 4
            )

        # Cyan ghost
        if ghost.index == 2:

            dx, dy = self.direction

            ahead = (
                self.position[0] + dx * 2,
                self.position[1] + dy * 2
            )

            red = self.ghosts[0].position

            return (
                ahead[0] * 2 - red[0],
                ahead[1] * 2 - red[1]
            )

        # Orange ghost
        distance = (
            abs(
                ghost.position[0] - self.position[0]
            )
            + abs(
                ghost.position[1] - self.position[1]
            )
        )

        if distance > 7:
            return self.position

        return SCATTER_TARGETS[3]

    def move_ghost(self, ghost):

        directions = self.valid_directions(
            ghost.position
        )

        if not directions:
            return

        reverse = OPPOSITES[ghost.direction]

        choices = [
            direction
            for direction in directions
            if direction != reverse
        ]

        if not choices:
            choices = directions

        now = pygame.time.get_ticks()
        frightened = now < self.power_end

        ghost.previous_position = ghost.position

        if frightened:

            direction = random.choice(choices)

        else:

            elapsed = now - self.level_start_time

            scatter = (
                (elapsed // 7000) % 4 == 0
            )

            if scatter:
                target = SCATTER_TARGETS[ghost.index]
            else:
                target = self.get_ghost_target(ghost)

            distances = self.get_distances(target)

            direction = min(
                choices,
                key=lambda d: (
                    distances.get(
                        self.next_position(
                            ghost.position,
                            d
                        ),
                        9999
                    )
                    + random.random() * 0.1
                )
            )

        ghost.direction = direction

        ghost.position = self.next_position(
            ghost.position,
            direction
        )

    def move_ghosts(self):

        for ghost in self.ghosts:

            self.move_ghost(ghost)
            self.check_collisions()

            if self.game_over:
                return

    # ------------------------------------
    # COLLISIONS
    # ------------------------------------

    def check_collisions(self):

        now = pygame.time.get_ticks()

        for ghost in self.ghosts:

            same_cell = (
                ghost.position == self.position
            )

            crossed_paths = (
                ghost.previous_position == self.position
                and ghost.position == self.previous_position
            )

            if not same_cell and not crossed_paths:
                continue

            if now < self.power_end:

                self.ghost_combo += 1

                points = 200 * (
                    2 ** min(self.ghost_combo - 1, 3)
                )

                self.score += points
                ghost.reset()

                # --------------------------------
                # GHOST ACHIEVEMENTS
                # --------------------------------

                self.ghosts_eaten += 1

                if self.ghosts_eaten == 1:
                    self.unlock_achievement(
                        "Ghost Hunter"
                    )

                if self.ghosts_eaten == 10:
                    self.unlock_achievement(
                        "Ghost Buster"
                    )

            elif now >= self.invincible_until:

                self.lose_life()
                return

    # ------------------------------------
    # LOSE LIFE
    # ------------------------------------

    def lose_life(self):

        self.lives -= 1

        if self.lives <= 0:
            self.end_game()
        else:
            self.reset_positions()

    # ------------------------------------
    # NEXT LEVEL
    # ------------------------------------

    def next_level(self):

        # Award achievements for the level
        # that has just been completed.
        completed_level = self.level

        for target, achievement in (
            (1, "Pac-Man Champion"),
            (5, "Pac-Man Master"),
            (10, "Pac-Man Legend")
        ):

            if completed_level == target:
                self.unlock_achievement(achievement)

        self.level += 1

        self.load_level()
        self.started = False

    # ------------------------------------
    # SCORE SAVING
    # ------------------------------------

    def end_game(self):

        if self.game_over:
            return

        self.game_over = True

        if self.score_saved:
            return

        self.score_saved = True

        self.result = scores.record_game_score(
            "Pac-Man",
            self.score
        )

        if self.result["success"]:

            print(
                "Pac-Man score saved:",
                self.score
            )

            if self.result["new_record"]:
                print("New personal best!")

            for achievement in self.result["achievements"]:
                self.achievement_queue.append(achievement)
                self.audio.play_effect("achievement")
                print(
                    "Achievement unlocked:",
                    achievement
                )

        else:
            print(self.result["message"])

    # ------------------------------------
    # PAUSE
    # ------------------------------------

    def toggle_pause(self):

        if not self.started or self.game_over:
            return

        now = pygame.time.get_ticks()

        if not self.paused:

            self.paused = True
            self.pause_start = now

        else:

            paused_duration = now - self.pause_start

            self.power_end += paused_duration
            self.invincible_until += paused_duration
            self.fruit_spawn_time += paused_duration
            self.level_start_time += paused_duration

            self.last_player_move = now
            self.last_ghost_move = now

            # Prevent backward animation on resume
            self.previous_position = self.position

            for ghost in self.ghosts:
                ghost.previous_position = ghost.position

            self.paused = False

    # ------------------------------------
    # DRAW HELPERS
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
    # DRAW MAZE
    # ------------------------------------

    def draw_maze(self):

        pygame.draw.rect(
            self.screen,
            BOARD_COLOR,
            (
                BOARD_X,
                BOARD_Y,
                COLUMNS * CELL,
                ROWS * CELL
            )
        )

        for x, y in self.walls:

            rect = pygame.Rect(
                BOARD_X + x * CELL,
                BOARD_Y + y * CELL,
                CELL,
                CELL
            )

            pygame.draw.rect(
                self.screen,
                BLUE,
                rect,
                border_radius=5
            )

            inner = rect.inflate(-7, -7)

            pygame.draw.rect(
                self.screen,
                BOARD_COLOR,
                inner,
                border_radius=3
            )

        now = pygame.time.get_ticks()

        for position in self.dots:

            pygame.draw.circle(
                self.screen,
                DOT_COLOR,
                self.cell_center(position),
                3
            )

        for position in self.power_pellets:

            radius = 7 + int(
                math.sin(now / 180) * 2
            )

            pygame.draw.circle(
                self.screen,
                DOT_COLOR,
                self.cell_center(position),
                radius
            )

    # ------------------------------------
    # DRAW FRUIT
    # ------------------------------------

    def draw_fruit(self):

        if not self.fruit_visible:
            return

        cx, cy = self.cell_center(FRUIT_POSITION)

        pygame.draw.circle(
            self.screen,
            RED,
            (cx - 5, cy + 2),
            7
        )

        pygame.draw.circle(
            self.screen,
            RED,
            (cx + 5, cy + 2),
            7
        )

        pygame.draw.line(
            self.screen,
            GREEN,
            (cx - 5, cy - 4),
            (cx, cy - 12),
            2
        )

        pygame.draw.line(
            self.screen,
            GREEN,
            (cx + 5, cy - 4),
            (cx, cy - 12),
            2
        )

    # ----------------------------------------
    # DRAW PAC-MAN WITH SMOOTH MOVEMENT
    # ----------------------------------------

    def draw_pacman(self, player_delay):

        now = pygame.time.get_ticks()

        if (
            self.started
            and now < self.invincible_until
            and (now // 120) % 2 == 0
        ):
            return

        cx, cy = self.smooth_center(
            self.previous_position,
            self.position,
            self.last_player_move,
            player_delay
        )

        pygame.draw.circle(
            self.screen,
            YELLOW,
            (cx, cy),
            10
        )

        if self.direction == RIGHT:
            angle = 0

        elif self.direction == DOWN:
            angle = math.pi / 2

        elif self.direction == LEFT:
            angle = math.pi

        else:
            angle = -math.pi / 2

        mouth = 0.12

        if self.started and not self.paused:

            mouth = 0.1 + 0.5 * abs(
                math.sin(now / 115)
            )

        p1 = (
            cx + 14 * math.cos(angle - mouth),
            cy + 14 * math.sin(angle - mouth)
        )

        p2 = (
            cx + 14 * math.cos(angle + mouth),
            cy + 14 * math.sin(angle + mouth)
        )

        pygame.draw.polygon(
            self.screen,
            BOARD_COLOR,
            [(cx, cy), p1, p2]
        )

    # ------------------------------------
    # DRAW GHOSTS WITH SMOOTH MOVEMENT
    # ------------------------------------

    def draw_ghosts(self, ghost_delay):

        now = pygame.time.get_ticks()

        frightened = now < self.power_end

        for ghost in self.ghosts:

            cx, cy = self.smooth_center(
                ghost.previous_position,
                ghost.position,
                self.last_ghost_move,
                ghost_delay
            )

            color = (
                (48, 75, 220)
                if frightened
                else ghost.color
            )

            pygame.draw.circle(
                self.screen,
                color,
                (cx, cy - 3),
                10
            )

            pygame.draw.rect(
                self.screen,
                color,
                (cx - 10, cy - 3, 20, 12)
            )

            for offset in (-7, 0, 7):

                pygame.draw.circle(
                    self.screen,
                    color,
                    (cx + offset, cy + 8),
                    4
                )

            for eye_offset in (-5, 4):

                pygame.draw.ellipse(
                    self.screen,
                    WHITE,
                    (
                        cx + eye_offset - 3,
                        cy - 7,
                        7,
                        9
                    )
                )

                pygame.draw.circle(
                    self.screen,
                    BLUE,
                    (
                        cx + eye_offset
                        + ghost.direction[0] * 2,
                        cy - 3
                        + ghost.direction[1] * 2
                    ),
                    2
                )

    # ------------------------------------
    # HEADER
    # ------------------------------------

    def draw_header(self):

        self.screen.fill(BACKGROUND)

        self.draw_text(
            "IUP ARCADE - PAC-MAN",
            self.title_font,
            CYAN,
            (WIDTH // 2, 38)
        )

        if self.player is None:
            username = "NO PLAYER"
        else:
            username = self.player["username"]

        self.draw_text(
            f"PLAYER: {username}",
            self.small_font,
            GREEN,
            (WIDTH // 2, 81)
        )

        self.draw_text(
            f"SCORE: {self.score:,}",
            self.font,
            WHITE,
            (350, 111)
        )

        self.draw_text(
            f"LEVEL: {self.level}",
            self.small_font,
            CYAN,
            (WIDTH // 2, 111)
        )

        self.draw_text(
            f"LIVES: {self.lives}",
            self.font,
            YELLOW,
            (610, 111)
        )

    # ------------------------------------
    # OVERLAY
    # ------------------------------------

    def draw_overlay(self, heading, lines):

        overlay = pygame.Surface(
            (COLUMNS * CELL, ROWS * CELL),
            pygame.SRCALPHA
        )

        overlay.fill((5, 7, 18, 230))

        self.screen.blit(
            overlay,
            (BOARD_X, BOARD_Y)
        )

        center_y = BOARD_Y + ROWS * CELL // 2

        self.draw_text(
            heading,
            self.font,
            YELLOW,
            (WIDTH // 2, center_y - 80)
        )

        for index, line in enumerate(lines):

            self.draw_text(
                line,
                self.small_font,
                WHITE,
                (
                    WIDTH // 2,
                    center_y - 22 + index * 31
                )
            )

    # ------------------------------------
    # GAME STATUS
    # ------------------------------------

    def draw_status(self):

        if self.game_over:

            lines = [
                f"Final Score: {self.score:,}"
            ]

            if self.result is not None:

                if self.result["success"]:

                    if self.result["new_record"]:
                        lines.append(
                            "NEW PERSONAL BEST!"
                        )
                    else:
                        lines.append("Score saved!")

                    if self.result["achievements"]:
                        lines.append(
                            "New achievement unlocked!"
                        )

                else:
                    lines.append(
                        self.result["message"]
                    )

            lines.append("Press 5 to restart")
            lines.append("Press ESC to exit")

            self.draw_overlay(
                "GAME OVER",
                lines
            )

        elif self.paused:

            self.draw_overlay(
                "PAUSED",
                ["Press 5 or P to resume"]
            )

        elif not self.started:

            self.draw_overlay(
                f"LEVEL {self.level}",
                [
                    "Eat all dots to complete the maze",
                    "Power pellets let you eat ghosts",
                    "Press a direction to start"
                ]
            )

    # ------------------------------------
    # DRAW
    # ------------------------------------

    def draw(self, player_delay, ghost_delay):

        self.draw_header()
        self.draw_maze()
        self.draw_fruit()

        self.draw_pacman(player_delay)
        self.draw_ghosts(ghost_delay)

        self.draw_status()
        self.draw_achievement_notification()

        self.draw_text(
            "8: UP   2: DOWN   4: LEFT   6: RIGHT",
            self.small_font,
            GRAY,
            (WIDTH // 2, 650)
        )

        self.draw_text(
            "5 / P: Pause    ESC: Exit",
            self.small_font,
            WHITE,
            (WIDTH // 2, 677)
        )

        pygame.display.flip()

    # ------------------------------------
    # SELECT BUTTON
    # ------------------------------------

    def select_button(self):

        if self.game_over:
            self.reset_game()

        elif self.started:
            self.toggle_pause()

    # ------------------------------------
    # JOYSTICK MOVEMENT
    # ------------------------------------

    def joystick_direction(self, direction):

        now = pygame.time.get_ticks()

        if now - self.axis_time >= 150:

            self.change_direction(direction)
            self.axis_time = now

    # ------------------------------------
    # EVENT HANDLING
    # ------------------------------------

    def handle_events(self):

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:

                if event.key in (pygame.K_ESCAPE, pygame.K_KP0):
                    self.running = False

                elif event.key in MOVE_KEYS:

                    self.change_direction(
                        MOVE_KEYS[event.key]
                    )

                elif event.key == pygame.K_p:
                    self.toggle_pause()

                elif event.key in SELECT_KEYS:
                    self.select_button()

            elif event.type == pygame.JOYHATMOTION:

                dx, dy = event.value

                if dy > 0:
                    self.change_direction(UP)

                elif dy < 0:
                    self.change_direction(DOWN)

                elif dx < 0:
                    self.change_direction(LEFT)

                elif dx > 0:
                    self.change_direction(RIGHT)

            elif event.type == pygame.JOYAXISMOTION:

                if event.axis == 0:

                    if event.value > 0.8:
                        self.joystick_direction(RIGHT)

                    elif event.value < -0.8:
                        self.joystick_direction(LEFT)

                elif event.axis == 1:

                    if event.value > 0.8:
                        self.joystick_direction(DOWN)

                    elif event.value < -0.8:
                        self.joystick_direction(UP)

            elif event.type == pygame.JOYBUTTONDOWN:

                if event.button == 0:
                    self.select_button()

                elif event.button == 1:
                    self.running = False

    # ------------------------------------
    # MAIN LOOP
    # ------------------------------------

    def run(self):

        while self.running:

            self.handle_events()

            now = pygame.time.get_ticks()

            player_delay = max(
                80,
                135 - (self.level - 1) * 4
            )

            ghost_delay = max(
                110,
                235 - (self.level - 1) * 12
            )

            if (
                self.started
                and not self.paused
                and not self.game_over
            ):

                if (
                    now - self.last_player_move
                    >= player_delay
                ):

                    self.move_player()
                    self.last_player_move = now

                if (
                    not self.game_over
                    and now - self.last_ghost_move
                    >= ghost_delay
                ):

                    self.move_ghosts()
                    self.last_ghost_move = now

                if (
                    self.fruit_visible
                    and now - self.fruit_spawn_time
                    >= 10000
                ):

                    self.fruit_visible = False

            self.update_achievement_notification()
            self.draw(player_delay, ghost_delay)
            self.clock.tick(FPS)

        self.audio.stop_all()
        pygame.quit()


# ----------------------------------------
# START GAME
# ----------------------------------------

if __name__ == "__main__":

    game = PacmanGame()
    game.run()

    sys.exit(0)
