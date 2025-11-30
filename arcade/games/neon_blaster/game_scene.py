from __future__ import annotations

import logging
import math
import random
from typing import List, Tuple

import pygame

from arcade.core.scene import Scene
from .config import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    COLOR_BG,
    COLOR_PLAYER,
    COLOR_TEXT,
    COLOR_ASTEROID,
    FPS,
)
from .utils import draw_text
from .entities import Player, Bullet, Asteroid, Particle, Star


class NeonBlasterScene(Scene):
    """
    Neon Blaster integrated as a Scene in the arcade hub.
    Press ESC to return to the main menu.
    """

    def __init__(self, manager, window_size: Tuple[int, int]) -> None:
        super().__init__(manager)
        self.window_width, self.window_height = window_size

        self.font_large = pygame.font.SysFont("Arial", 60, bold=True)
        self.font_small = pygame.font.SysFont("Arial", 24)

        self.game_state: str = "START"
        self.score: int = 0

        self.player: Player
        self.bullets: List[Bullet]
        self.asteroids: List[Asteroid]
        self.particles: List[Particle]
        self.stars: List[Star]
        self.camera_offset = pygame.Vector2(0, 0)

        self._reset_game()

        logging.info("Neon Blaster Scene initialized.")

    # -------- Game lifecycle helpers --------

    def _reset_game(self) -> None:
        self.score = 0
        self.player = Player()
        self.bullets = []
        self.asteroids = []
        self.particles = []
        self.stars = [Star() for _ in range(50)]
        self.game_state = "START"
        logging.info("Neon Blaster game reset.")

    def _spawn_asteroid(self) -> None:
        # Spawn them in a ring around the player in world space
        spawn_distance = max(SCREEN_WIDTH, SCREEN_HEIGHT) / 1.5 + 50
        angle = random.uniform(0, math.pi * 2)

        spawn_x = self.player.pos.x + math.cos(angle) * spawn_distance
        spawn_y = self.player.pos.y + math.sin(angle) * spawn_distance

        self.asteroids.append(Asteroid(spawn_x, spawn_y, random.choice([30, 45])))

    # -------- Scene API --------

    def handle_event(self, event: pygame.event.Event) -> None:
        # Global escape handling (go back to menu)
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            # Pop this scene, back to start menu
            self.manager.pop()
            return

        if event.type == pygame.KEYDOWN:
            if self.game_state in ("START", "GAMEOVER"):
                if event.key == pygame.K_RETURN:
                    self._reset_game()
                    self.game_state = "PLAYING"

        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.game_state == "PLAYING"
        ):
            if self.player.shoot_cooldown == 0:
                self.bullets.append(
                    Bullet(self.player.pos.x, self.player.pos.y, self.player.angle)
                )
                self.player.shoot_cooldown = 10
                # recoil
                self.player.vel.x -= math.cos(self.player.angle) * 1
                self.player.vel.y -= math.sin(self.player.angle) * 1
                logging.info("Bullet Fired (Neon Blaster).")

    def update(self, dt: float) -> None:
        # Camera follows player
        self.camera_offset = self.player.pos - pygame.Vector2(
            self.window_width / 2,
            self.window_height / 2,
        )

        # Background stars always update
        for star in self.stars:
            star.update(self.player.vel)

        if self.game_state == "PLAYING":
            # Spawn asteroids
            if len(self.asteroids) < 5 + (self.score // 500):
                if random.random() < 0.02:
                    self._spawn_asteroid()

            self.player.update()

            # Bullets
            for b in self.bullets[:]:
                b.update()
                if b.life <= 0:
                    self.bullets.remove(b)
                elif b.pos.distance_to(self.player.pos) > SCREEN_WIDTH * 1.5:
                    self.bullets.remove(b)

            # Asteroids (despawn if too far)
            for a in self.asteroids[:]:
                a.update()
                if a.pos.distance_to(self.player.pos) > SCREEN_WIDTH * 2.0:
                    self.asteroids.remove(a)

            # Particles
            for p in self.particles[:]:
                p.update()
                if p.life <= 0:
                    self.particles.remove(p)

            # Bullet vs Asteroid
            for b in self.bullets[:]:
                hit = False
                for a in self.asteroids[:]:
                    if b.pos.distance_to(a.pos) < a.radius:
                        hit = True
                        if b in self.bullets:
                            self.bullets.remove(b)
                        if a in self.asteroids:
                            self.asteroids.remove(a)

                        self.score += 100
                        logging.info(f"Asteroid Destroyed (Neon). Score: {self.score}")

                        for _ in range(8):
                            self.particles.append(
                                Particle(a.pos.x, a.pos.y, COLOR_ASTEROID)
                            )

                        if a.radius > 20:
                            for _ in range(2):
                                self.asteroids.append(
                                    Asteroid(a.pos.x, a.pos.y, a.radius / 1.5)
                                )
                        break
                if hit:
                    continue

            # Player vs Asteroid
            for a in self.asteroids[:]:
                if a.pos.distance_to(self.player.pos) < self.player.radius + a.radius:
                    if a in self.asteroids:
                        self.asteroids.remove(a)
                    self.player.hp -= 25
                    logging.warning(f"Player Hit! HP: {self.player.hp}")

                    for _ in range(15):
                        self.particles.append(
                            Particle(self.player.pos.x, self.player.pos.y, (255, 50, 50))
                        )

                    if self.player.hp <= 0:
                        self.game_state = "GAMEOVER"
                        logging.warning("Neon Blaster: GAME OVER")

    def render(self, surface: pygame.surface.Surface) -> None:
        surface.fill(COLOR_BG)

        # Background stars (no camera offset: they handle parallax internally)
        for star in self.stars:
            star.draw(surface)

        if self.game_state == "START":
            draw_text(
                surface,
                "NEON BLASTER",
                self.font_large,
                COLOR_PLAYER,
                self.window_width // 2,
                self.window_height // 2 - 50,
            )
            draw_text(
                surface,
                "Press ENTER to Launch",
                self.font_small,
                COLOR_TEXT,
                self.window_width // 2,
                self.window_height // 2 + 20,
            )
            draw_text(
                surface,
                "Infinite Space Mode",
                self.font_small,
                (150, 150, 150),
                self.window_width // 2,
                self.window_height // 2 + 60,
            )

        elif self.game_state == "PLAYING":
            # world-space layers (camera offset)
            for p in self.particles:
                p.draw(surface, self.camera_offset)
            for b in self.bullets:
                b.draw(surface, self.camera_offset)
            for a in self.asteroids:
                a.draw(surface, self.camera_offset)
            self.player.draw(surface, self.camera_offset)

            # HUD (screen space)
            draw_text(
                surface,
                f"SCORE: {self.score}",
                self.font_small,
                COLOR_TEXT,
                20,
                20,
                align="left",
            )
            draw_text(
                surface,
                f"HP: {self.player.hp}",
                self.font_small,
                COLOR_TEXT,
                self.window_width - 20,
                20,
                align="right",
            )

        elif self.game_state == "GAMEOVER":
            draw_text(
                surface,
                "CRITICAL FAILURE",
                self.font_large,
                (255, 50, 50),
                self.window_width // 2,
                self.window_height // 2 - 50,
            )
            draw_text(
                surface,
                f"Final Score: {self.score}",
                self.font_small,
                COLOR_TEXT,
                self.window_width // 2,
                self.window_height // 2 + 20,
            )
            draw_text(
                surface,
                "Press ENTER to Reboot",
                self.font_small,
                (150, 150, 150),
                self.window_width // 2,
                self.window_height // 2 + 60,
            )