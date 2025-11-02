"""
Controls:
    SPACE / UP - jump
    DOWN - duck (hold)
    R - restart after crash
    ESC or window close - quit
"""

import pygame
import random
import sys
from dataclasses import dataclass

# ----------- Configuration -----------
SCREEN_W, SCREEN_H = 800, 300
FPS = 60
GROUND_Y = 240
GRAVITY = 1.2
JUMP_VELOCITY = -16  # higher jump
INITIAL_SPEED = 4
SPEED_INCREASE_INTERVAL = 30_000  # milliseconds (30 seconds)

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (120, 120, 120)
SKY = (235, 235, 235)

# -------------------------------------

@dataclass
class RectObstacle:
    x: float
    w: int
    h: int
    speed: float

    def rect(self):
        return pygame.Rect(int(self.x), GROUND_Y - self.h, self.w, self.h)

    def update(self, dt):
        self.x -= self.speed * dt

    def draw(self, surf):
        pygame.draw.rect(surf, BLACK, self.rect())


class Dino:
    WIDTH = 30  # slimmer width
    HEIGHT = 44
    DUCK_HEIGHT = 26

    def __init__(self):
        self.x = 50
        self.y = GROUND_Y - Dino.HEIGHT
        self.vy = 0.0
        self.on_ground = True
        self.ducking = False
        self.hitbox = pygame.Rect(self.x + 4, self.y + 6, Dino.WIDTH - 8, Dino.HEIGHT - 6)

    def update(self, dt, keys):
        self.ducking = keys[pygame.K_DOWN] or keys[pygame.K_s]

        if (keys[pygame.K_SPACE] or keys[pygame.K_UP]) and self.on_ground:
            self.vy = JUMP_VELOCITY
            self.on_ground = False

        if not self.on_ground:
            self.vy += GRAVITY * dt
            self.y += self.vy * dt
            if self.y >= GROUND_Y - (Dino.DUCK_HEIGHT if self.ducking else Dino.HEIGHT):
                self.y = GROUND_Y - (Dino.DUCK_HEIGHT if self.ducking else Dino.HEIGHT)
                self.vy = 0
                self.on_ground = True

        h = Dino.DUCK_HEIGHT if self.ducking and self.on_ground else Dino.HEIGHT
        self.hitbox = pygame.Rect(int(self.x + 4), int(self.y + (Dino.HEIGHT - h)), Dino.WIDTH - 8, h - 6)

    def draw(self, surf):
        h = Dino.DUCK_HEIGHT if self.ducking and self.on_ground else Dino.HEIGHT
        dino_rect = pygame.Rect(int(self.x), int(self.y + (Dino.HEIGHT - h)), Dino.WIDTH, h)
        pygame.draw.rect(surf, BLACK, dino_rect)
        eye_x = int(self.x + Dino.WIDTH - 10)
        eye_y = int(self.y + (Dino.HEIGHT - h) + 10)
        pygame.draw.circle(surf, WHITE, (eye_x, eye_y), 3)

    def get_hitbox(self):
        return self.hitbox


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Dino Runner - Pygame")
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont(None, 24)
        self.bigfont = pygame.font.SysFont(None, 48)

        self.reset()

    def reset(self):
        self.dino = Dino()
        self.obstacles = []
        self.clouds = []
        self.speed = INITIAL_SPEED
        self.score = 0
        self.high_score = self.load_high_score()
        self.spawn_timer = 0.0
        self.cloud_timer = 0.0
        self.running = True
        self.game_over = False
        self.last_speed_increase_time = pygame.time.get_ticks()

    def load_high_score(self):
        try:
            with open('dino_highscore.txt', 'r') as f:
                return int(f.read().strip() or 0)
        except Exception:
            return 0

    def save_high_score(self):
        try:
            with open('dino_highscore.txt', 'w') as f:
                f.write(str(self.high_score))
        except Exception:
            pass

    def spawn_obstacle(self):
        kinds = [(18, 38), (34, 48), (30, 30)]  # (w, h)
        w, h = random.choice(kinds)
        obs = RectObstacle(SCREEN_W + 10, w, h, self.speed)
        self.obstacles.append(obs)

    def spawn_cloud(self):
        x = SCREEN_W + random.randint(0, 100)
        y = random.randint(30, 120)
        w = random.randint(36, 86)
        speed = self.speed * 0.1  # even slower clouds
        self.clouds.append([x, y, w, speed])

    def update(self, dt):
        keys = pygame.key.get_pressed()
        if not self.game_over:
            self.dino.update(dt, keys)

            # Update obstacles
            for obs in self.obstacles:
                obs.speed = self.speed
                obs.update(dt)
            self.obstacles = [o for o in self.obstacles if o.x + o.w > -50]

            # Spawn obstacles one at a time with spacing
            self.spawn_timer += dt * 60
            if not self.obstacles or (self.obstacles[-1].x < SCREEN_W - 300 and self.spawn_timer > 100):
                self.spawn_timer = 0
                self.spawn_obstacle()

            # Clouds
            self.cloud_timer += dt * 60
            if self.cloud_timer > 50:
                self.cloud_timer = 0
                self.spawn_cloud()
            for c in self.clouds:
                c[0] -= c[3] * dt
            self.clouds = [c for c in self.clouds if c[0] + c[2] > -20]

            # Score
            self.score += int(dt * 60 * 0.75)

            # Gradual speed increase every 30 seconds
            current_time = pygame.time.get_ticks()
            if current_time - self.last_speed_increase_time > SPEED_INCREASE_INTERVAL:
                self.speed += 0.3
                self.last_speed_increase_time = current_time

            # Collision detection
            for obs in self.obstacles:
                if obs.rect().colliderect(self.dino.get_hitbox()):
                    self.game_over = True
                    self.running = False
                    if self.score > self.high_score:
                        self.high_score = self.score
                        self.save_high_score()

    def draw(self):
        self.screen.fill(SKY)

        # Clouds
        for c in self.clouds:
            pygame.draw.ellipse(self.screen, GRAY, (int(c[0]), int(c[1]), c[2], 18))
            pygame.draw.ellipse(self.screen, GRAY, (int(c[0]) + int(c[2] * 0.3), int(c[1]) - 6, int(c[2] * 0.8), 20))

        # Ground
        pygame.draw.line(self.screen, BLACK, (0, GROUND_Y), (SCREEN_W, GROUND_Y), 3)

        # Obstacles
        for obs in self.obstacles:
            obs.draw(self.screen)

        # Dino
        self.dino.draw(self.screen)

        # Score and high score
        score_surf = self.font.render(f"SCORE: {self.score}", True, BLACK)
        self.screen.blit(score_surf, (SCREEN_W - 160, 20))
        hs_surf = self.font.render(f"HIGH: {self.high_score}", True, BLACK)
        self.screen.blit(hs_surf, (SCREEN_W - 160, 40))

        if self.game_over:
            go = self.bigfont.render("GAME OVER", True, BLACK)
            rec = go.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2 - 10))
            self.screen.blit(go, rec)
            info = self.font.render("Press R to Restart", True, BLACK)
            irec = info.get_rect(center=(SCREEN_W // 2, SCREEN_H // 2 + 24))
            self.screen.blit(info, irec)

        pygame.display.flip()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                    pygame.quit()
                    sys.exit()
                if self.game_over and event.key == pygame.K_r:
                    self.reset()

    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 16.0
            self.handle_events()
            self.update(dt)
            self.draw()


if __name__ == '__main__':
    Game().run()
