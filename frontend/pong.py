import pygame
import random
import math
import sys
from pathlib import Path
from collections import deque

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

BACKGROUND = (15, 23, 42)
PANEL = (30, 41, 59)
BLUE = (37, 99, 235)
CYAN = (103, 232, 249)
WHITE = (255, 255, 255)
GRAY = (148, 163, 184)
GREEN = (74, 222, 128)
RED = (251, 113, 133)
YELLOW = (250, 204, 21)

COURT = pygame.Rect(90, 195, 780, 385)

PADDLE_WIDTH = 15
PADDLE_HEIGHT = 90
BALL_SIZE = 14

PLAYER_SPEED = 470
WINNING_SCORE = 7

DIFFICULTIES = {
    "EASY": {
        "speed": 225,
        "reaction": 0.32,
        "error": 85,
        "reward": 100
    },
    "MEDIUM": {
        "speed": 345,
        "reaction": 0.17,
        "error": 35,
        "reward": 250
    },
    "HARD": {
        "speed": 435,
        "reaction": 0.085,
        "error": 12,
        "reward": 500
    }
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
# PONG GAME
# ----------------------------------------

class PongGame:

    def __init__(self):

        pygame.init()
        pygame.joystick.init()

        self.screen = create_arcade_display()

        pygame.display.set_caption(
            "IUP Arcade - Pong"
        )

        self.clock = pygame.time.Clock()

        self.title_font = pygame.font.SysFont(
            "arial", 48, bold=True
        )

        self.heading_font = pygame.font.SysFont(
            "arial", 32, bold=True
        )

        self.font = pygame.font.SysFont(
            "arial", 25, bold=True
        )

        self.small_font = pygame.font.SysFont(
            "arial", 18
        )

        self.player = players.get_active_player()

        self.joysticks = []

        for index in range(pygame.joystick.get_count()):

            joystick = pygame.joystick.Joystick(index)
            joystick.init()

            self.joysticks.append(joystick)

        self.running = True

        self.audio = ArcadeAudio()
        self.audio.play_background("pong")

        self.menu_options = [
            "EASY",
            "MEDIUM",
            "HARD",
            "BACK TO ARCADE"
        ]

        self.menu_selection = 0

        self.difficulty = "EASY"
        self.settings = DIFFICULTIES["EASY"]

        self.up_held = False
        self.down_held = False
        self.joystick_y = 0

        self.last_joystick_menu = 0

        self.result = None
        self.score_saved = False

        # Achievement notifications
        database.initialize_database()

        self.achievement_queue = deque()
        self.active_achievement = None
        self.achievement_time = 0

        self.achievement_font = pygame.font.SysFont(
            "arial", 19, bold=True
        )

        self.reset_match()

        # Always start at the difficulty menu.
        self.state = "MENU"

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

        if database.unlock_achievement(
            player_id, name
        ):

            self.achievement_queue.append(name)
            self.audio.play_effect("achievement")

            print(
                "Achievement unlocked:",
                name
            )

    def check_pong_achievements(self):

        # Achievements only count when
        # the player wins a completed match.
        if not self.player_won:
            return

        self.unlock_achievement(
            "First Victory"
        )

        if self.computer_score == 0:

            self.unlock_achievement(
                "Shutout"
            )

        if self.difficulty == "MEDIUM":

            self.unlock_achievement(
                "Pong Champion"
            )

        elif self.difficulty == "HARD":

            self.unlock_achievement(
                "Pong Master"
            )

            if self.computer_score == 0:

                self.unlock_achievement(
                    "Pong Legend"
                )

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

        rect = pygame.Rect(
            250, 590, 460, 72
        )

        pygame.draw.rect(
            self.screen,
            (22, 78, 69),
            rect,
            border_radius=10
        )

        pygame.draw.rect(
            self.screen,
            GREEN,
            rect,
            2,
            border_radius=10
        )

        self.draw_text(
            "ACHIEVEMENT UNLOCKED!",
            self.achievement_font,
            YELLOW,
            (WIDTH // 2, 612)
        )

        self.draw_text(
            self.active_achievement,
            self.font,
            WHITE,
            (WIDTH // 2, 641)
        )

    # ------------------------------------
    # TEXT HELPER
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

        rect = surface.get_rect(center=center)

        self.screen.blit(surface, rect)

    # ------------------------------------
    # RESET MATCH
    # ------------------------------------

    def reset_match(self):

        self.player_score = 0
        self.computer_score = 0

        self.player_y = (
            COURT.centery - PADDLE_HEIGHT / 2
        )

        self.computer_y = (
            COURT.centery - PADDLE_HEIGHT / 2
        )

        self.result = None
        self.score_saved = False

        self.ai_target = float(COURT.centery)
        self.ai_timer = 0

        self.rally_hits = 0

        self.achievement_queue.clear()
        self.active_achievement = None

        self.reset_ball(
            random.choice([-1, 1])
        )

    # ------------------------------------
    # RESET BALL
    # ------------------------------------

    def reset_ball(self, direction):

        self.ball_x = float(COURT.centerx)
        self.ball_y = float(COURT.centery)

        angle = random.uniform(
            -0.45, 0.45
        )

        self.ball_speed = 340

        self.ball_dx = (
            math.cos(angle)
            * self.ball_speed
            * direction
        )

        self.ball_dy = (
            math.sin(angle)
            * self.ball_speed
        )

        self.rally_hits = 0

        self.state = "SERVE"

    # ------------------------------------
    # START MATCH
    # ------------------------------------

    def start_match(self, difficulty):

        self.difficulty = difficulty
        self.settings = DIFFICULTIES[difficulty]

        self.reset_match()

    # ------------------------------------
    # PADDLE RECTANGLES
    # ------------------------------------

    def get_player_rect(self):

        return pygame.Rect(
            COURT.left + 20,
            round(self.player_y),
            PADDLE_WIDTH,
            PADDLE_HEIGHT
        )

    def get_computer_rect(self):

        return pygame.Rect(
            COURT.right - 20 - PADDLE_WIDTH,
            round(self.computer_y),
            PADDLE_WIDTH,
            PADDLE_HEIGHT
        )

    def get_ball_rect(self):

        return pygame.Rect(
            round(self.ball_x - BALL_SIZE / 2),
            round(self.ball_y - BALL_SIZE / 2),
            BALL_SIZE,
            BALL_SIZE
        )

    # ------------------------------------
    # PLAYER MOVEMENT
    # ------------------------------------

    def move_player(self, dt):

        movement = 0

        if self.up_held:
            movement -= 1

        if self.down_held:
            movement += 1

        if self.joystick_y != 0:
            movement = self.joystick_y

        self.player_y += (
            movement * PLAYER_SPEED * dt
        )

        self.player_y = max(
            COURT.top,
            min(
                COURT.bottom - PADDLE_HEIGHT,
                self.player_y
            )
        )

    # ------------------------------------
    # COMPUTER AI
    # ------------------------------------

    def predict_ball_y(self):

        if self.ball_dx <= 0:
            return float(COURT.centery)

        computer_x = (
            self.get_computer_rect().left
        )

        travel_time = (
            computer_x - self.ball_x
        ) / self.ball_dx

        if travel_time <= 0:
            return self.ball_y

        predicted_y = (
            self.ball_y
            + self.ball_dy * travel_time
        )

        top = COURT.top + BALL_SIZE / 2
        bottom = COURT.bottom - BALL_SIZE / 2

        span = bottom - top

        reflected = (
            predicted_y - top
        ) % (span * 2)

        if reflected > span:
            reflected = span * 2 - reflected

        return top + reflected

    def move_computer(self, dt):

        self.ai_timer -= dt

        if self.ai_timer <= 0:

            self.ai_timer = (
                self.settings["reaction"]
            )

            if self.state == "PLAYING":

                target = self.predict_ball_y()

            else:

                target = COURT.centery

            mistake = random.uniform(
                -self.settings["error"],
                self.settings["error"]
            )

            self.ai_target = target + mistake

        computer_center = (
            self.computer_y
            + PADDLE_HEIGHT / 2
        )

        difference = (
            self.ai_target - computer_center
        )

        if abs(difference) <= 8:
            return

        maximum_move = (
            self.settings["speed"] * dt
        )

        movement = max(
            -maximum_move,
            min(maximum_move, difference)
        )

        self.computer_y += movement

        self.computer_y = max(
            COURT.top,
            min(
                COURT.bottom - PADDLE_HEIGHT,
                self.computer_y
            )
        )

    # ------------------------------------
    # BALL BOUNCE
    # ------------------------------------

    def bounce_from_paddle(self, paddle, direction):

        relative_hit = (
            self.ball_y - paddle.centery
        ) / (PADDLE_HEIGHT / 2)

        relative_hit = max(
            -1.0,
            min(1.0, relative_hit)
        )

        angle = relative_hit * 0.95

        self.rally_hits += 1

        self.ball_speed = min(
            750,
            340 + self.rally_hits * 25
        )

        self.ball_dx = (
            math.cos(angle)
            * self.ball_speed
            * direction
        )

        self.ball_dy = (
            math.sin(angle)
            * self.ball_speed
        )

        if abs(self.ball_dy) < 65:

            self.ball_dy = (
                65 if self.ball_dy >= 0 else -65
            )

        magnitude = math.hypot(
            self.ball_dx,
            self.ball_dy
        )

        self.ball_dx = (
            self.ball_dx / magnitude
        ) * self.ball_speed

        self.ball_dy = (
            self.ball_dy / magnitude
        ) * self.ball_speed

        self.audio.play_effect("pong_bounce")

    # ------------------------------------
    # UPDATE BALL
    # ------------------------------------

    def move_ball(self, dt):

        steps = max(
            1,
            math.ceil(
                self.ball_speed * dt / 5
            )
        )

        step_dt = dt / steps

        for _ in range(steps):

            self.ball_x += self.ball_dx * step_dt
            self.ball_y += self.ball_dy * step_dt

            half = BALL_SIZE / 2

            if self.ball_y - half <= COURT.top:

                self.ball_y = COURT.top + half
                self.ball_dy = abs(self.ball_dy)

            elif (
                self.ball_y + half
                >= COURT.bottom
            ):

                self.ball_y = COURT.bottom - half
                self.ball_dy = -abs(self.ball_dy)

            ball = self.get_ball_rect()

            player_paddle = (
                self.get_player_rect()
            )

            computer_paddle = (
                self.get_computer_rect()
            )

            if (
                self.ball_dx < 0
                and ball.colliderect(player_paddle)
            ):

                self.ball_x = (
                    player_paddle.right + half
                )

                self.bounce_from_paddle(
                    player_paddle, 1
                )

            elif (
                self.ball_dx > 0
                and ball.colliderect(computer_paddle)
            ):

                self.ball_x = (
                    computer_paddle.left - half
                )

                self.bounce_from_paddle(
                    computer_paddle, -1
                )

            if self.ball_x < COURT.left - half:

                self.computer_score += 1

                self.check_match_end()

                if self.state != "FINISHED":
                    self.reset_ball(1)

                return

            if self.ball_x > COURT.right + half:

                self.player_score += 1

                self.check_match_end()

                if self.state != "FINISHED":
                    self.reset_ball(-1)

                return

    # ------------------------------------
    # MATCH END
    # ------------------------------------

    def check_match_end(self):

        if (
            self.player_score < WINNING_SCORE
            and self.computer_score < WINNING_SCORE
        ):
            return

        self.state = "FINISHED"

        if self.score_saved:
            return

        self.score_saved = True

        self.player_won = (
            self.player_score >= WINNING_SCORE
        )

        if self.player_won:

            arcade_score = (
                self.settings["reward"]
            )

        else:

            arcade_score = 0

        # Check Pong-specific achievements
        # only after the match finishes.
        self.check_pong_achievements()

        self.result = scores.record_game_score(
            "Pong",
            arcade_score
        )

        if self.result["success"]:

            print(
                "Pong score saved:",
                arcade_score
            )

            if self.result["new_record"]:
                print("New Pong personal best!")

            for achievement in (
                self.result["achievements"]
            ):

                self.achievement_queue.append(
                    achievement
                )

                self.audio.play_effect("achievement")

                print(
                    "Achievement unlocked:",
                    achievement
                )

        else:

            print(self.result["message"])

    # ------------------------------------
    # MENU
    # ------------------------------------

    def choose_menu_option(self):

        selected = self.menu_options[
            self.menu_selection
        ]

        if selected == "BACK TO ARCADE":

            self.running = False

        else:

            self.start_match(selected)

    def move_menu(self, amount):

        self.menu_selection = (
            self.menu_selection + amount
        ) % len(self.menu_options)

    def joystick_menu_move(self, amount):

        now = pygame.time.get_ticks()

        if (
            now - self.last_joystick_menu
            >= 180
        ):

            self.move_menu(amount)
            self.last_joystick_menu = now

    # ------------------------------------
    # SELECT BUTTON
    # ------------------------------------

    def select_button(self):

        if self.state == "MENU":

            self.choose_menu_option()

        elif self.state == "SERVE":

            self.state = "PLAYING"

        elif self.state == "FINISHED":

            self.state = "MENU"
            self.menu_selection = 0

    # ------------------------------------
    # KEYBOARD
    # ------------------------------------

    def handle_key_down(self, key):

        if key in (pygame.K_ESCAPE, pygame.K_KP0):

            if self.state == "MENU":
                self.running = False

            else:
                self.state = "MENU"

            return

        if self.state == "MENU":

            if key in UP_KEYS:
                self.move_menu(-1)

            elif key in DOWN_KEYS:
                self.move_menu(1)

            elif key in SELECT_KEYS:
                self.select_button()

            return

        if key in UP_KEYS:
            self.up_held = True

        elif key in DOWN_KEYS:
            self.down_held = True

        elif key in SELECT_KEYS:
            self.select_button()

    def handle_key_up(self, key):

        if key in UP_KEYS:
            self.up_held = False

        elif key in DOWN_KEYS:
            self.down_held = False

    # ------------------------------------
    # JOYSTICK
    # ------------------------------------

    def handle_joystick_hat(self, direction):

        dx, dy = direction

        if self.state == "MENU":

            if dy > 0:
                self.joystick_menu_move(-1)

            elif dy < 0:
                self.joystick_menu_move(1)

        else:

            if dy > 0:
                self.joystick_y = -1

            elif dy < 0:
                self.joystick_y = 1

            else:
                self.joystick_y = 0

    def handle_joystick_axis(self, event):

        if event.axis != 1:
            return

        if self.state == "MENU":

            if event.value < -0.8:
                self.joystick_menu_move(-1)

            elif event.value > 0.8:
                self.joystick_menu_move(1)

        else:

            if event.value < -0.35:
                self.joystick_y = -1

            elif event.value > 0.35:
                self.joystick_y = 1

            else:
                self.joystick_y = 0

    # ------------------------------------
    # EVENTS
    # ------------------------------------

    def handle_events(self):

        for event in pygame.event.get():

            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:

                self.handle_key_down(event.key)

            elif event.type == pygame.KEYUP:

                self.handle_key_up(event.key)

            elif event.type == pygame.JOYHATMOTION:

                self.handle_joystick_hat(
                    event.value
                )

            elif event.type == pygame.JOYAXISMOTION:

                self.handle_joystick_axis(
                    event
                )

            elif event.type == pygame.JOYBUTTONDOWN:

                if event.button == 0:
                    self.select_button()

                elif event.button == 1:

                    if self.state == "MENU":
                        self.running = False

                    else:
                        self.state = "MENU"

            elif event.type == pygame.MOUSEMOTION:

                if self.state == "MENU":

                    for index, rect in enumerate(
                        self.get_menu_rects()
                    ):

                        if rect.collidepoint(
                            event.pos
                        ):

                            self.menu_selection = index

            elif event.type == pygame.MOUSEBUTTONDOWN:

                if event.button == 1:

                    if self.state == "MENU":

                        for index, rect in enumerate(
                            self.get_menu_rects()
                        ):

                            if rect.collidepoint(
                                event.pos
                            ):

                                self.menu_selection = index
                                self.choose_menu_option()
                                break

                    else:
                        self.select_button()

    # ------------------------------------
    # DRAW MENU
    # ------------------------------------

    def get_menu_rects(self):

        rects = []

        for index in range(
            len(self.menu_options)
        ):

            rect = pygame.Rect(
                250,
                245 + index * 85,
                460,
                66
            )

            rects.append(rect)

        return rects

    def draw_menu(self):

        self.screen.fill(BACKGROUND)

        self.draw_text(
            "IUP ARCADE - PONG",
            self.title_font,
            CYAN,
            (WIDTH // 2, 76)
        )

        self.draw_text(
            "SELECT DIFFICULTY",
            self.heading_font,
            WHITE,
            (WIDTH // 2, 158)
        )

        descriptions = [
            "Slow computer opponent",
            "Balanced computer opponent",
            "Fast computer opponent",
            "Return to game selection"
        ]

        for index, rect in enumerate(
            self.get_menu_rects()
        ):

            selected = (
                index == self.menu_selection
            )

            color = BLUE if selected else PANEL

            pygame.draw.rect(
                self.screen,
                color,
                rect,
                border_radius=10
            )

            if selected:

                pygame.draw.rect(
                    self.screen,
                    CYAN,
                    rect,
                    width=2,
                    border_radius=10
                )

            self.draw_text(
                self.menu_options[index],
                self.font,
                WHITE,
                (rect.centerx, rect.centery - 10)
            )

            self.draw_text(
                descriptions[index],
                self.small_font,
                WHITE if selected else GRAY,
                (rect.centerx, rect.centery + 17)
            )

        self.draw_text(
            "8 / 2: MOVE    5: SELECT    ESC: EXIT",
            self.small_font,
            GRAY,
            (WIDTH // 2, 650)
        )

    # ------------------------------------
    # DRAW COURT
    # ------------------------------------

    def draw_court(self):

        pygame.draw.rect(
            self.screen,
            (8, 13, 26),
            COURT,
            border_radius=8
        )

        pygame.draw.rect(
            self.screen,
            (65, 80, 105),
            COURT,
            width=2,
            border_radius=8
        )

        for y in range(
            COURT.top + 10,
            COURT.bottom,
            30
        ):

            pygame.draw.rect(
                self.screen,
                (80, 90, 115),
                (
                    COURT.centerx - 2,
                    y,
                    4,
                    16
                )
            )

        pygame.draw.rect(
            self.screen,
            CYAN,
            self.get_player_rect(),
            border_radius=5
        )

        pygame.draw.rect(
            self.screen,
            RED,
            self.get_computer_rect(),
            border_radius=5
        )

        if self.state in (
            "SERVE",
            "PLAYING"
        ):

            pygame.draw.circle(
                self.screen,
                WHITE,
                (
                    round(self.ball_x),
                    round(self.ball_y)
                ),
                BALL_SIZE // 2
            )

    # ------------------------------------
    # DRAW GAME SCREEN
    # ------------------------------------

    def draw_game(self):

        self.screen.fill(BACKGROUND)

        self.draw_text(
            "IUP ARCADE - PONG",
            self.title_font,
            CYAN,
            (WIDTH // 2, 42)
        )

        if self.player is None:
            username = "NO PLAYER"

        else:
            username = self.player["username"]

        self.draw_text(
            f"PLAYER: {username}",
            self.small_font,
            GREEN,
            (WIDTH // 2, 89)
        )

        self.draw_text(
            f"DIFFICULTY: {self.difficulty}",
            self.small_font,
            GRAY,
            (WIDTH // 2, 115)
        )

        # Scoreboard above the court
        self.draw_text(
            "YOU",
            self.small_font,
            CYAN,
            (WIDTH // 2 - 100, 142)
        )

        self.draw_text(
            "COMPUTER",
            self.small_font,
            RED,
            (WIDTH // 2 + 100, 142)
        )

        self.draw_text(
            str(self.player_score),
            self.heading_font,
            WHITE,
            (WIDTH // 2 - 100, 171)
        )

        self.draw_text(
            str(self.computer_score),
            self.heading_font,
            WHITE,
            (WIDTH // 2 + 100, 171)
        )

        self.draw_court()

        if self.state == "SERVE":

            self.draw_text(
                "PRESS 5 TO SERVE",
                self.font,
                YELLOW,
                (WIDTH // 2, 615)
            )

        elif self.state == "FINISHED":

            self.draw_finished()

        else:

            self.draw_text(
                "8: UP    2: DOWN    ESC: MENU",
                self.small_font,
                GRAY,
                (WIDTH // 2, 637)
            )

    # ------------------------------------
    # DRAW MATCH RESULT
    # ------------------------------------

    def draw_finished(self):

        overlay = pygame.Surface(
            (COURT.width, COURT.height),
            pygame.SRCALPHA
        )

        overlay.fill((8, 13, 26, 225))

        self.screen.blit(
            overlay,
            COURT.topleft
        )

        if self.player_won:

            heading = "YOU WIN!"
            color = GREEN

            reward = (
                self.settings["reward"]
            )

            detail = (
                f"YOU EARNED {reward} ARCADE POINTS"
            )

        else:

            heading = "COMPUTER WINS"
            color = RED

            detail = "BETTER LUCK NEXT TIME!"

        self.draw_text(
            heading,
            self.heading_font,
            color,
            (WIDTH // 2, 290)
        )

        self.draw_text(
            f"FINAL SCORE: "
            f"{self.player_score} - "
            f"{self.computer_score}",
            self.font,
            WHITE,
            (WIDTH // 2, 343)
        )

        self.draw_text(
            detail,
            self.small_font,
            CYAN,
            (WIDTH // 2, 390)
        )

        if self.result is not None:

            if self.result["success"]:

                message = "SCORE SAVED"

                if self.result["new_record"]:
                    message = "NEW PERSONAL BEST!"

            else:

                message = self.result["message"]

            self.draw_text(
                message,
                self.small_font,
                WHITE,
                (WIDTH // 2, 429)
            )

        self.draw_text(
            "PRESS 5 TO RETURN TO DIFFICULTY MENU",
            self.small_font,
            GRAY,
            (WIDTH // 2, 500)
        )

    # ------------------------------------
    # DRAW
    # ------------------------------------

    def draw(self):

        if self.state == "MENU":
            self.draw_menu()

        else:
            self.draw_game()

        self.draw_achievement_notification()

        pygame.display.flip()

    # ------------------------------------
    # MAIN LOOP
    # ------------------------------------

    def run(self):

        while self.running:

            dt = self.clock.tick(FPS) / 1000.0

            dt = min(dt, 0.05)

            self.handle_events()

            if self.state in (
                "SERVE",
                "PLAYING"
            ):

                self.move_player(dt)
                self.move_computer(dt)

            if self.state == "PLAYING":

                self.move_ball(dt)

            self.update_achievement_notification()

            self.draw()

        self.audio.stop_all()
        pygame.quit()


# ----------------------------------------
# START GAME
# ------------------------------------

if __name__ == "__main__":

    game = PongGame()
    game.run()

    sys.exit(0)
