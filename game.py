"""Firefly Herder - original game.
A firefly flies on its own. You can't touch it. Place bumpers with the mouse
to bounce it into the jar before time runs out.
"""
import math
import random
import sys

import pygame

W, H = 900, 600
FPS = 60

LEVELS = {
    "EASY": {"speed": 230, "bumpers": 9, "time": 60, "jar_r": 42, "rocks": 2},
    "HARD": {"speed": 380, "bumpers": 5, "time": 40, "jar_r": 30, "rocks": 5},
}

BG = (14, 18, 38)
WHITE = (240, 240, 245)
YELLOW = (255, 225, 90)
GREEN = (90, 220, 140)
RED = (240, 90, 90)
BLUE = (90, 160, 255)
GREY = (110, 115, 140)

pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Firefly Herder")
clock = pygame.time.Clock()
f_big = pygame.font.Font(None, 72)
f_mid = pygame.font.Font(None, 34)
f_small = pygame.font.Font(None, 26)


def text(surf, s, font, color, x, y, center=True):
    img = font.render(s, True, color)
    r = img.get_rect(center=(x, y)) if center else img.get_rect(topleft=(x, y))
    surf.blit(img, r)


def bounce(pos, vel, center, radius, ball_r):
    """Reflect velocity off a static circle. Returns (pos, vel, hit)."""
    dx, dy = pos[0] - center[0], pos[1] - center[1]
    dist = math.hypot(dx, dy) or 0.001
    if dist < radius + ball_r:
        nx, ny = dx / dist, dy / dist
        dot = vel[0] * nx + vel[1] * ny
        if dot < 0:
            vel = [vel[0] - 2 * dot * nx, vel[1] - 2 * dot * ny]
        pos = [center[0] + nx * (radius + ball_r), center[1] + ny * (radius + ball_r)]
        return pos, vel, True
    return pos, vel, False


class Game:
    def __init__(self):
        self.state = "MENU"
        self.level = "EASY"

    def start(self, level):
        self.level = level
        cfg = LEVELS[level]
        self.cfg = cfg
        self.jar = (W - 110, H // 2)
        self.rocks = []
        tries = 0
        while len(self.rocks) < cfg["rocks"] and tries < 500:
            tries += 1
            p = (random.randint(250, W - 250), random.randint(80, H - 80))
            if all(math.hypot(p[0] - r[0], p[1] - r[1]) > 110 for r in self.rocks):
                self.rocks.append(p)
        self.pos = [90.0, float(random.randint(120, H - 120))]
        ang = random.uniform(-0.6, 0.6)
        self.vel = [cfg["speed"] * math.cos(ang), cfg["speed"] * math.sin(ang)]
        self.bumpers = []
        self.left = cfg["bumpers"]
        self.time = float(cfg["time"])
        self.bounces = 0
        self.flash = 0.0
        self.msg = "Click to place a bumper!"
        self.trail = []
        self.state = "PLAY"
        self.won = False

    def update(self, dt):
        if self.state != "PLAY":
            return
        self.time -= dt
        self.flash = max(0, self.flash - dt)
        self.pos[0] += self.vel[0] * dt
        self.pos[1] += self.vel[1] * dt
        self.trail.append((self.pos[0], self.pos[1]))
        self.trail = self.trail[-18:]
        br = 9
        # walls
        if self.pos[0] < br:
            self.pos[0] = br
            self.vel[0] *= -1
        if self.pos[0] > W - br:
            self.pos[0] = W - br
            self.vel[0] *= -1
        if self.pos[1] < br + 60:
            self.pos[1] = br + 60
            self.vel[1] *= -1
        if self.pos[1] > H - br:
            self.pos[1] = H - br
            self.vel[1] *= -1
        # rocks & bumpers
        for r in self.rocks:
            self.pos, self.vel, _ = bounce(self.pos, self.vel, r, 28, br)
        for b in self.bumpers:
            self.pos, self.vel, hit = bounce(self.pos, self.vel, b, 20, br)
            if hit:
                self.bounces += 1
                self.flash = 0.15
        # keep constant speed
        sp = math.hypot(*self.vel) or 1
        k = self.cfg["speed"] / sp
        self.vel = [self.vel[0] * k, self.vel[1] * k]
        # win / lose
        if math.hypot(self.pos[0] - self.jar[0], self.pos[1] - self.jar[1]) < self.cfg["jar_r"] - 4:
            self.won = True
            self.score = int(self.time * 10 + self.left * 50)
            self.state = "END"
        elif self.time <= 0:
            self.time = 0
            self.won = False
            self.score = 0
            self.state = "END"

    def click(self, p):
        if self.state != "PLAY" or self.left <= 0:
            if self.state == "PLAY":
                self.msg = "No bumpers left! Watch and hope..."
            return
        if p[1] < 70:
            return
        if math.hypot(p[0] - self.jar[0], p[1] - self.jar[1]) < self.cfg["jar_r"] + 25:
            self.msg = "Too close to the jar!"
            return
        if any(math.hypot(p[0] - r[0], p[1] - r[1]) < 55 for r in self.rocks):
            self.msg = "Can't place on a rock!"
            return
        self.bumpers.append(p)
        self.left -= 1
        self.msg = "Bumper placed!"

    def undo(self):
        if self.state == "PLAY" and self.bumpers:
            self.bumpers.pop()
            self.left += 1
            self.msg = "Bumper removed."

    def draw(self):
        screen.fill(BG)
        if self.state == "MENU":
            text(screen, "FIREFLY HERDER", f_big, YELLOW, W // 2, 110)
            lines = [
                "A firefly flies on its own - you cannot touch it.",
                "Place bumpers with LEFT CLICK to bounce it into the jar.",
                "Right click: remove last bumper.  R: restart.  ESC: menu.",
                "Fewer bumpers used + more time left = higher score.",
            ]
            for i, s in enumerate(lines):
                text(screen, s, f_mid, WHITE, W // 2, 210 + i * 42)
            text(screen, "Press 1 = EASY (slow, 9 bumpers, 60s, big jar)", f_mid, GREEN, W // 2, 430)
            text(screen, "Press 2 = HARD (fast, 5 bumpers, 40s, small jar)", f_mid, RED, W // 2, 475)
            pygame.display.flip()
            return
        # HUD
        pygame.draw.rect(screen, (24, 30, 60), (0, 0, W, 60))
        text(screen, f"Level: {self.level}", f_mid, WHITE, 15, 20, False)
        text(screen, f"Time: {self.time:4.1f}", f_mid, YELLOW if self.time > 10 else RED, 250, 20, False)
        text(screen, f"Bumpers: {self.left}", f_mid, BLUE, 420, 20, False)
        text(screen, f"Bounces: {self.bounces}", f_mid, GREEN, 600, 20, False)
        text(screen, self.msg, f_small, GREY, W - 20 - f_small.size(self.msg)[0], 22, False)
        # jar
        pygame.draw.circle(screen, (60, 120, 90), self.jar, self.cfg["jar_r"])
        pygame.draw.circle(screen, GREEN, self.jar, self.cfg["jar_r"], 4)
        text(screen, "JAR", f_small, WHITE, self.jar[0], self.jar[1])
        # rocks
        for r in self.rocks:
            pygame.draw.circle(screen, GREY, r, 28)
            pygame.draw.circle(screen, (70, 72, 90), r, 28, 3)
        # bumpers
        for b in self.bumpers:
            pygame.draw.circle(screen, BLUE, b, 20)
            pygame.draw.circle(screen, WHITE, b, 20, 2)
        # firefly trail + body
        for i, t in enumerate(self.trail):
            pygame.draw.circle(screen, (120, 105, 40), (int(t[0]), int(t[1])), 2 + i // 6)
        col = WHITE if self.flash > 0 else YELLOW
        pygame.draw.circle(screen, col, (int(self.pos[0]), int(self.pos[1])), 9)
        # ghost preview under mouse
        if self.state == "PLAY" and self.left > 0:
            mx, my = pygame.mouse.get_pos()
            if my > 70:
                pygame.draw.circle(screen, (60, 100, 160), (mx, my), 20, 2)
        if self.state == "END":
            s = pygame.Surface((W, H), pygame.SRCALPHA)
            s.fill((0, 0, 0, 170))
            screen.blit(s, (0, 0))
            if self.won:
                text(screen, "YOU WIN!", f_big, GREEN, W // 2, 190)
                text(screen, f"Score: {self.score}", f_mid, WHITE, W // 2, 260)
                text(screen, f"Time left {self.time:.1f}s | bumpers left {self.left} | bounces {self.bounces}",
                     f_small, WHITE, W // 2, 300)
            else:
                text(screen, "TIME'S UP - the firefly escaped!", f_big, RED, W // 2, 200)
                text(screen, "Final score: 0", f_mid, WHITE, W // 2, 270)
            text(screen, f"R = play again ({self.level})   1/2 = choose level   ESC = menu",
                 f_mid, YELLOW, W // 2, 380)
        pygame.display.flip()


def main():
    g = Game()
    while True:
        dt = clock.tick(FPS) / 1000.0
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_1:
                    g.start("EASY")
                elif e.key == pygame.K_2:
                    g.start("HARD")
                elif e.key == pygame.K_r and g.state != "MENU":
                    g.start(g.level)
                elif e.key == pygame.K_ESCAPE:
                    g.state = "MENU"
            if e.type == pygame.MOUSEBUTTONDOWN:
                if e.button == 1:
                    g.click(e.pos)
                elif e.button == 3:
                    g.undo()
        g.update(min(dt, 0.05))
        g.draw()


if __name__ == "__main__":
    main()
