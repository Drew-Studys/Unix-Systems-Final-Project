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
# SETTINGS
# ----------------------------------------

WIDTH = 960
HEIGHT = 700
FPS = 60

BACKGROUND = (15, 23, 42)
SPACE = (5, 9, 24)
PANEL = (30, 41, 59)
BLUE = (37, 99, 235)
CYAN = (103, 232, 249)
WHITE = (255, 255, 255)
GRAY = (148, 163, 184)
YELLOW = (250, 204, 21)
GREEN = (74, 222, 128)
RED = (251, 113, 133)
PURPLE = (192, 132, 252)

COURT = pygame.Rect(110, 150, 740, 460)

PLAYER_SPEED = 430
BULLET_SPEED = 620
FIRE_DELAY = 0.17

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

ENEMY_COLORS = [RED, PURPLE, CYAN]
ENEMY_POINTS = [80, 50, 30]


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
# GALAGA
# ----------------------------------------

class GalagaGame:

    def __init__(self):

        pygame.init()
        pygame.joystick.init()

        self.screen = create_arcade_display()

        pygame.display.set_caption(
            "IUP Arcade - Galaga"
        )

        self.clock = pygame.time.Clock()

        self.title_font = pygame.font.SysFont(
            "arial", 46, bold=True
        )

        self.heading_font = pygame.font.SysFont(
            "arial", 32, bold=True
        )

        self.font = pygame.font.SysFont(
            "arial", 24, bold=True
        )

        self.small_font = pygame.font.SysFont(
            "arial", 18
        )

        self.player = players.get_active_player()

        self.joysticks = []

        for index in range(
            pygame.joystick.get_count()
        ):
            joystick = pygame.joystick.Joystick(index)
            joystick.init()
            self.joysticks.append(joystick)

        self.running = True

        self.audio = ArcadeAudio()
        self.audio.play_background("galaga")

        self.state = "MENU"
        self.menu_selection = 0
        self.last_menu_move = 0

        self.left_held = False
        self.right_held = False
        self.fire_held = False

        self.hat_x = 0
        self.axis_x = 0

        self.stars = []

        for _ in range(85):

            self.stars.append([
                random.randint(
                    COURT.left + 5,
                    COURT.right - 5
                ),
                random.randint(
                    COURT.top + 5,
                    COURT.bottom - 5
                ),
                random.choice([1, 1, 1, 2])
            ])

        # Achievement notifications and persistence.
        database.initialize_database()
        self.achievement_queue = deque()
        self.active_achievement = None
        self.achievement_time = 0
        self.achievement_font = pygame.font.SysFont(
            "arial", 19, bold=True
        )

        self.reset_game()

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
            self.audio.play_effect("achievement")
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

        # Outside the court; gameplay stays fully visible.
        rect = pygame.Rect(250, 612, 460, 72)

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
            (WIDTH // 2, 634)
        )
        self.draw_text(
            self.active_achievement,
            self.font,
            WHITE,
            (WIDTH // 2, 662)
        )

    # ----------------------------------------
    # TEXT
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
    # RESET GAME
    # ----------------------------------------

    def reset_game(self):

        self.score = 0
        self.lives = 3
        self.stage = 1
        self.enemies_destroyed = 0
        self.achievement_queue.clear()
        self.active_achievement = None

        self.player_x = float(COURT.centerx)
        self.player_y = float(COURT.bottom - 40)

        self.bullets = []
        self.enemy_bullets = []
        self.particles = []

        self.fire_timer = 0
        self.enemy_fire_timer = 1.5
        self.dive_timer = 2.0

        self.invincible_timer = 0

        self.score_saved = False
        self.result = None

        self.left_held = False
        self.right_held = False
        self.fire_held = False
        self.hat_x = 0
        self.axis_x = 0

        self.create_stage()

    # ----------------------------------------
    # CREATE STAGE
    # ----------------------------------------

    def create_stage(self):

        self.enemies = []

        self.formation_offset = 0.0
        self.formation_direction = 1

        self.formation_speed = min(
            120,
            35 + self.stage * 7
        )

        columns = 8
        rows = 5

        spacing_x = 64
        spacing_y = 44

        start_x = (
            COURT.centerx
            - (columns - 1) * spacing_x / 2
        )

        for row in range(rows):

            for column in range(columns):

                enemy_type = min(row // 2, 2)

                x = start_x + column * spacing_x
                y = COURT.top + 50 + row * spacing_y

                self.enemies.append({
                    "home_x": x,
                    "home_y": y,
                    "x": x,
                    "y": y,
                    "type": enemy_type,
                    "mode": "FORMATION",
                    "dive_time": 0.0,
                    "start_x": x,
                    "start_y": y,
                    "target_x": x
                })

        self.bullets.clear()
        self.enemy_bullets.clear()

        self.dive_timer = 2.0
        self.enemy_fire_timer = 1.5
        self.stage_timer = 1.5

        self.state = "READY"

    # ----------------------------------------
    # PLAYER
    # ----------------------------------------

    def player_rect(self):

        return pygame.Rect(
            round(self.player_x - 20),
            round(self.player_y - 14),
            40,
            28
        )

    def enemy_rect(self, enemy):

        return pygame.Rect(
            round(enemy["x"] - 16),
            round(enemy["y"] - 13),
            32,
            26
        )

    def move_player(self, dt):

        movement = 0

        if self.left_held:
            movement -= 1

        if self.right_held:
            movement += 1

        if self.hat_x != 0:
            movement = self.hat_x

        elif self.axis_x != 0:
            movement = self.axis_x

        self.player_x += (
            movement * PLAYER_SPEED * dt
        )

        self.player_x = max(
            COURT.left + 24,
            min(
                COURT.right - 24,
                self.player_x
            )
        )

    # ----------------------------------------
    # SHOOTING
    # ----------------------------------------

    def shoot(self):

        if self.state != "PLAYING":
            return

        if self.fire_timer > 0:
            return

        self.bullets.append({
            "x": self.player_x,
            "y": self.player_y - 23
        })

        self.fire_timer = FIRE_DELAY
        self.audio.play_effect("galaga_laser")

    def enemy_shoot(self):

        candidates = [
            enemy
            for enemy in self.enemies
            if enemy["y"] < self.player_y - 50
            and COURT.left < enemy["x"] < COURT.right
        ]

        if not candidates:
            return

        enemy = random.choice(candidates)

        start_x = enemy["x"]
        start_y = enemy["y"] + 14

        dx = self.player_x - start_x
        dy = self.player_y - start_y

        distance = max(
            1,
            math.hypot(dx, dy)
        )

        speed = min(
            360,
            200 + self.stage * 15
        )

        self.enemy_bullets.append({
            "x": start_x,
            "y": start_y,
            "dx": dx / distance * speed,
            "dy": dy / distance * speed
        })

    # ----------------------------------------
    # FORMATION MOVEMENT
    # ----------------------------------------

    def move_formation(self, dt):

        self.formation_offset += (
            self.formation_direction
            * self.formation_speed
            * dt
        )

        if abs(self.formation_offset) >= 55:

            self.formation_offset = max(
                -55,
                min(55, self.formation_offset)
            )

            self.formation_direction *= -1

        for enemy in self.enemies:

            if enemy["mode"] != "FORMATION":
                continue

            enemy["x"] = (
                enemy["home_x"]
                + self.formation_offset
            )

            enemy["y"] = enemy["home_y"]

    # ----------------------------------------
    # DIVING ATTACKS
    # ----------------------------------------

    def start_dive(self):

        available = [
            enemy
            for enemy in self.enemies
            if enemy["mode"] == "FORMATION"
        ]

        if not available:
            return

        enemy = random.choice(available)

        enemy["mode"] = "DIVING"
        enemy["dive_time"] = 0.0

        enemy["start_x"] = enemy["x"]
        enemy["start_y"] = enemy["y"]

        enemy["target_x"] = self.player_x

    def move_divers(self, dt):

        for enemy in self.enemies:

            if enemy["mode"] == "FORMATION":
                continue

            if enemy["mode"] == "DIVING":

                enemy["dive_time"] += dt

                t = enemy["dive_time"]

                speed = min(
                    300,
                    180 + self.stage * 12
                )

                enemy["y"] = (
                    enemy["start_y"] + speed * t
                )

                # Curved Galaga-style attack.
                enemy["x"] = (
                    enemy["start_x"]
                    + (
                        enemy["target_x"]
                        - enemy["start_x"]
                    ) * min(t / 2.1, 1.0)
                    + math.sin(t * 5.5) * 65
                )

                enemy["x"] = max(
                    COURT.left + 16,
                    min(
                        COURT.right - 16,
                        enemy["x"]
                    )
                )

                if enemy["y"] > COURT.bottom + 30:

                    enemy["mode"] = "RETURNING"
                    enemy["y"] = COURT.top - 30

            elif enemy["mode"] == "RETURNING":

                target_x = (
                    enemy["home_x"]
                    + self.formation_offset
                )

                target_y = enemy["home_y"]

                dx = target_x - enemy["x"]
                dy = target_y - enemy["y"]

                distance = math.hypot(dx, dy)

                step = 250 * dt

                if distance <= step:

                    enemy["x"] = target_x
                    enemy["y"] = target_y
                    enemy["mode"] = "FORMATION"

                elif distance > 0:

                    enemy["x"] += dx / distance * step
                    enemy["y"] += dy / distance * step

    # ----------------------------------------
    # EXPLOSIONS
    # ----------------------------------------

    def explode(self, x, y, color):

        for _ in range(12):

            angle = random.uniform(
                0, math.tau
            )

            speed = random.uniform(
                55, 160
            )

            self.particles.append({
                "x": x,
                "y": y,
                "dx": math.cos(angle) * speed,
                "dy": math.sin(angle) * speed,
                "life": 0.4,
                "color": color
            })

    def update_particles(self, dt):

        for particle in self.particles[:]:

            particle["x"] += particle["dx"] * dt
            particle["y"] += particle["dy"] * dt

            particle["life"] -= dt

            if particle["life"] <= 0:
                self.particles.remove(particle)

    # ----------------------------------------
    # PLAYER BULLETS
    # ----------------------------------------

    def update_bullets(self, dt):

        for bullet in self.bullets[:]:

            bullet["y"] -= BULLET_SPEED * dt

            if bullet["y"] < COURT.top:

                self.bullets.remove(bullet)
                continue

            bullet_rect = pygame.Rect(
                round(bullet["x"] - 3),
                round(bullet["y"] - 10),
                6,
                18
            )

            hit = None

            for enemy in self.enemies:

                if bullet_rect.colliderect(
                    self.enemy_rect(enemy)
                ):
                    hit = enemy
                    break

            if hit is not None:

                points = ENEMY_POINTS[
                    hit["type"]
                ]

                # Diving enemies are worth more.
                if hit["mode"] == "DIVING":
                    points *= 2

                self.score += points

                self.explode(
                    hit["x"],
                    hit["y"],
                    ENEMY_COLORS[hit["type"]]
                )

                self.enemies.remove(hit)
                self.bullets.remove(bullet)

                # Count only enemies destroyed by player shots.
                self.enemies_destroyed += 1
                if self.enemies_destroyed == 1:
                    self.unlock_achievement("First Blood")
                if self.enemies_destroyed == 100:
                    self.unlock_achievement("Alien Hunter")

    # ----------------------------------------
    # ENEMY BULLETS
    # ----------------------------------------

    def update_enemy_bullets(self, dt):

        for bullet in self.enemy_bullets[:]:

            bullet["x"] += bullet["dx"] * dt
            bullet["y"] += bullet["dy"] * dt

            if (
                bullet["y"] > COURT.bottom
                or bullet["x"] < COURT.left
                or bullet["x"] > COURT.right
            ):

                self.enemy_bullets.remove(bullet)
                continue

            bullet_rect = pygame.Rect(
                round(bullet["x"] - 4),
                round(bullet["y"] - 7),
                8,
                14
            )

            if bullet_rect.colliderect(
                self.player_rect()
            ):

                self.enemy_bullets.remove(bullet)
                self.damage_player()

                if self.state == "FINISHED":
                    return

    # ----------------------------------------
    # PLAYER DAMAGE
    # ----------------------------------------

    def damage_player(self):

        if self.invincible_timer > 0:
            return

        self.lives -= 1

        self.explode(
            self.player_x,
            self.player_y,
            GREEN
        )

        if self.lives <= 0:

            self.end_game()
            return

        self.player_x = float(
            COURT.centerx
        )

        self.enemy_bullets.clear()
        self.invincible_timer = 2.0

    # ----------------------------------------
    # ENEMY COLLISIONS
    # ----------------------------------------

    def check_collisions(self):

        if self.invincible_timer > 0:
            return

        player = self.player_rect()

        for enemy in self.enemies[:]:

            if self.enemy_rect(enemy).colliderect(
                player
            ):

                self.explode(
                    enemy["x"],
                    enemy["y"],
                    ENEMY_COLORS[enemy["type"]]
                )

                self.enemies.remove(enemy)
                self.damage_player()
                return

    # ----------------------------------------
    # GAME OVER AND SQLITE
    # ----------------------------------------

    def end_game(self):

        if self.state == "FINISHED":
            return

        self.state = "FINISHED"

        if self.score_saved:
            return

        self.score_saved = True

        self.result = scores.record_game_score(
            "Galaga",
            self.score
        )

        if self.result["success"]:

            print(
                "Galaga score saved:",
                self.score
            )

            if self.result["new_record"]:
                print("New personal best!")

            for achievement in (
                self.result["achievements"]
            ):

                self.achievement_queue.append(achievement)
                self.audio.play_effect("achievement")
                print(
                    "Achievement unlocked:",
                    achievement
                )

        else:
            print(self.result["message"])

    # ----------------------------------------
    # UPDATE
    # ----------------------------------------

    def update(self, dt):

        if self.state == "READY":

            self.stage_timer -= dt

            if self.stage_timer <= 0:
                self.state = "PLAYING"

            return

        if self.state != "PLAYING":
            return

        self.move_player(dt)

        self.fire_timer = max(
            0, self.fire_timer - dt
        )

        self.invincible_timer = max(
            0, self.invincible_timer - dt
        )

        if self.fire_held:
            self.shoot()

        self.move_formation(dt)
        self.move_divers(dt)

        self.enemy_fire_timer -= dt
        self.dive_timer -= dt

        if self.enemy_fire_timer <= 0:

            self.enemy_shoot()

            self.enemy_fire_timer = max(
                0.35,
                random.uniform(0.65, 1.4)
                - self.stage * 0.055
            )

        if self.dive_timer <= 0:

            self.start_dive()

            self.dive_timer = max(
                0.8,
                random.uniform(1.5, 3.0)
                - self.stage * 0.08
            )

        self.update_bullets(dt)
        self.update_enemy_bullets(dt)
        self.update_particles(dt)

        if self.state != "PLAYING":
            return

        self.check_collisions()

        if self.state != "PLAYING":
            return

        if not self.enemies:

            # Stage is completed before the next one begins.
            for target, name in (
                (5, "Galaga Champion"),
                (10, "Galaga Master"),
                (20, "Galaga Legend")
            ):
                if self.stage == target:
                    self.unlock_achievement(name)

            self.score += 300 * self.stage
            self.stage += 1

            self.create_stage()

    # ----------------------------------------
    # DRAW PLAYER
    # ----------------------------------------

    def draw_player(self):

        if (
            self.invincible_timer > 0
            and pygame.time.get_ticks() // 120 % 2 == 0
        ):
            return

        x = round(self.player_x)
        y = round(self.player_y)

        points = [
            (x, y - 19),
            (x + 8, y - 7),
            (x + 14, y - 7),
            (x + 20, y + 12),
            (x + 9, y + 8),
            (x - 9, y + 8),
            (x - 20, y + 12),
            (x - 14, y - 7),
            (x - 8, y - 7)
        ]

        pygame.draw.polygon(
            self.screen,
            GREEN,
            points
        )

        pygame.draw.rect(
            self.screen,
            WHITE,
            (x - 4, y - 2, 8, 10),
            border_radius=2
        )

        pygame.draw.polygon(
            self.screen,
            YELLOW,
            [
                (x - 7, y + 13),
                (x + 7, y + 13),
                (x, y + 24)
            ]
        )

    # ----------------------------------------
    # DRAW ENEMY
    # ----------------------------------------

    def draw_enemy(self, enemy):

        x = round(enemy["x"])
        y = round(enemy["y"])

        color = ENEMY_COLORS[
            enemy["type"]
        ]

        # Arcade-style alien body.
        pygame.draw.polygon(
            self.screen,
            color,
            [
                (x - 13, y - 6),
                (x - 8, y - 12),
                (x + 8, y - 12),
                (x + 13, y - 6),
                (x + 16, y + 7),
                (x + 8, y + 4),
                (x + 5, y + 12),
                (x - 5, y + 12),
                (x - 8, y + 4),
                (x - 16, y + 7)
            ]
        )

        pygame.draw.circle(
            self.screen,
            WHITE,
            (x - 5, y - 3),
            3
        )

        pygame.draw.circle(
            self.screen,
            WHITE,
            (x + 5, y - 3),
            3
        )

        pygame.draw.circle(
            self.screen,
            SPACE,
            (x - 5, y - 3),
            1
        )

        pygame.draw.circle(
            self.screen,
            SPACE,
            (x + 5, y - 3),
            1
        )

    # ----------------------------------------
    # DRAW COURT
    # ----------------------------------------

    def draw_court(self):

        pygame.draw.rect(
            self.screen,
            SPACE,
            COURT,
            border_radius=9
        )

        pygame.draw.rect(
            self.screen,
            (51, 65, 90),
            COURT,
            width=2,
            border_radius=9
        )

        for x, y, radius in self.stars:

            pygame.draw.circle(
                self.screen,
                (105, 127, 172),
                (x, y),
                radius
            )

        for enemy in self.enemies:
            self.draw_enemy(enemy)

        for bullet in self.bullets:

            pygame.draw.rect(
                self.screen,
                YELLOW,
                (
                    round(bullet["x"] - 3),
                    round(bullet["y"] - 10),
                    6,
                    18
                )
            )

        for bullet in self.enemy_bullets:

            pygame.draw.rect(
                self.screen,
                RED,
                (
                    round(bullet["x"] - 4),
                    round(bullet["y"] - 7),
                    8,
                    14
                )
            )

        for particle in self.particles:

            pygame.draw.circle(
                self.screen,
                particle["color"],
                (
                    round(particle["x"]),
                    round(particle["y"])
                ),
                3
            )

        self.draw_player()

    # ----------------------------------------
    # OVERLAY
    # ----------------------------------------

    def draw_overlay(self, heading, lines):

        overlay = pygame.Surface(
            (COURT.width, COURT.height),
            pygame.SRCALPHA
        )

        overlay.fill((5, 9, 24, 230))

        self.screen.blit(
            overlay,
            COURT.topleft
        )

        self.draw_text(
            heading,
            self.heading_font,
            YELLOW,
            (WIDTH // 2, 293)
        )

        for index, line in enumerate(lines):

            self.draw_text(
                line,
                self.small_font,
                WHITE,
                (
                    WIDTH // 2,
                    358 + index * 37
                )
            )

    # ----------------------------------------
    # DRAW GAME
    # ----------------------------------------

    def draw_game(self):

        self.screen.fill(BACKGROUND)

        self.draw_text(
            "IUP ARCADE - GALAGA",
            self.title_font,
            CYAN,
            (WIDTH // 2, 44)
        )

        if self.player is None:
            username = "NO PLAYER"
        else:
            username = self.player["username"]

        self.draw_text(
            f"PLAYER: {username}",
            self.small_font,
            GREEN,
            (WIDTH // 2, 90)
        )

        self.draw_text(
            f"SCORE: {self.score:,}",
            self.font,
            WHITE,
            (232, 125)
        )

        self.draw_text(
            f"STAGE: {self.stage}",
            self.font,
            CYAN,
            (WIDTH // 2, 125)
        )

        self.draw_text(
            f"LIVES: {self.lives}",
            self.font,
            YELLOW,
            (730, 125)
        )

        self.draw_court()

        if self.state == "READY":

            self.draw_overlay(
                f"STAGE {self.stage}",
                [
                    "GET READY!",
                    "Destroy all enemy ships"
                ]
            )

        elif self.state == "PAUSED":

            self.draw_overlay(
                "PAUSED",
                ["Press P to resume"]
            )

        elif self.state == "FINISHED":

            lines = [
                f"Final Score: {self.score:,}",
                f"Stage Reached: {self.stage}"
            ]

            if self.result is not None:

                if self.result["success"]:

                    if self.result["new_record"]:
                        lines.append(
                            "NEW PERSONAL BEST!"
                        )
                    else:
                        lines.append("Score saved!")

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
                lines
            )

        self.draw_text(
            "4 / 6: MOVE    5: SHOOT",
            self.small_font,
            GRAY,
            (WIDTH // 2, 633)
        )

        self.draw_text(
            "P: PAUSE    ESC: BACK",
            self.small_font,
            WHITE,
            (WIDTH // 2, 665)
        )

    # ----------------------------------------
    # MENU
    # ----------------------------------------

    def menu_rects(self):

        return [
            pygame.Rect(250, 318, 460, 75),
            pygame.Rect(250, 416, 460, 75)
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
            "GALAGA",
            self.heading_font,
            YELLOW,
            (WIDTH // 2, 175)
        )

        self.draw_text(
            "CLASSIC SPACE SHOOTER",
            self.small_font,
            GRAY,
            (WIDTH // 2, 222)
        )

        options = [
            "START GAME",
            "BACK TO ARCADE"
        ]

        for index, rect in enumerate(
            self.menu_rects()
        ):

            selected = (
                index == self.menu_selection
            )

            pygame.draw.rect(
                self.screen,
                BLUE if selected else PANEL,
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
                options[index],
                self.font,
                WHITE,
                rect.center
            )

        self.draw_text(
            "4 / 6: MOVE    5: SHOOT",
            self.small_font,
            GRAY,
            (WIDTH // 2, 562)
        )

        self.draw_text(
            "DESTROY THE FLEET AND SURVIVE",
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
    # MENU CONTROLS
    # ----------------------------------------

    def move_menu(self, direction):

        self.menu_selection = (
            self.menu_selection + direction
        ) % 2

    def joystick_menu(self, direction):

        now = pygame.time.get_ticks()

        if now - self.last_menu_move >= 180:

            self.move_menu(direction)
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
            self.fire_held = True
            self.shoot()

    # ----------------------------------------
    # KEYBOARD
    # ----------------------------------------

    def key_down(self, key):

        if key in (pygame.K_ESCAPE, pygame.K_KP0):

            if self.state == "MENU":
                self.running = False
            else:
                self.state = "MENU"
                self.menu_selection = 0

            self.fire_held = False
            self.left_held = False
            self.right_held = False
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

        if key in LEFT_KEYS:
            self.left_held = True

        elif key in RIGHT_KEYS:
            self.right_held = True

        elif key in SELECT_KEYS:
            self.select_button()

    def key_up(self, key):

        if key in LEFT_KEYS:
            self.left_held = False

        elif key in RIGHT_KEYS:
            self.right_held = False

        elif key in SELECT_KEYS:
            self.fire_held = False

    # ----------------------------------------
    # JOYSTICK
    # ----------------------------------------

    def joystick_hat(self, value):

        dx, dy = value

        if self.state == "MENU":

            if dy > 0:
                self.joystick_menu(-1)

            elif dy < 0:
                self.joystick_menu(1)

        else:
            self.hat_x = dx

    def joystick_axis(self, event):

        if self.state == "MENU":

            if event.axis == 1:

                if event.value < -0.8:
                    self.joystick_menu(-1)

                elif event.value > 0.8:
                    self.joystick_menu(1)

        elif event.axis == 0:

            if event.value < -0.35:
                self.axis_x = -1

            elif event.value > 0.35:
                self.axis_x = 1

            else:
                self.axis_x = 0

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

                    self.fire_held = False

            elif event.type == pygame.JOYBUTTONUP:

                if event.button == 0:
                    self.fire_held = False

            elif event.type == pygame.MOUSEMOTION:

                if self.state == "MENU":

                    for index, rect in enumerate(
                        self.menu_rects()
                    ):

                        if rect.collidepoint(event.pos):
                            self.menu_selection = index

            elif event.type == pygame.MOUSEBUTTONDOWN:

                if event.button == 1:

                    if self.state == "MENU":

                        for index, rect in enumerate(
                            self.menu_rects()
                        ):

                            if rect.collidepoint(event.pos):

                                self.menu_selection = index
                                self.choose_menu()
                                break

                    elif self.state == "PLAYING":
                        self.shoot()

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

        self.audio.stop_all()
        pygame.quit()


# ----------------------------------------
# START GAME
# ----------------------------------------

if __name__ == "__main__":

    game = GalagaGame()
    game.run()

    sys.exit(0)
