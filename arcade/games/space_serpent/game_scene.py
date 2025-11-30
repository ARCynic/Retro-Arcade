from __future__ import annotations

from typing import Tuple

import pygame

from arcade.core.scene import Scene
from .config import (
    SCREEN_WIDTH,
    SCREEN_HEIGHT,
    FPS,
    COLOR_BG,
    COLOR_GRID,
    COLOR_UI_TEXT,
    WORLD_WIDTH,
    WORLD_HEIGHT,
    HUNGER_THRESHOLD,
    COLOR_POTION_INV,
    COLOR_POTION_SPD,
    COLOR_PARTICLE_EAT,
    PLAYER_START_SEGMENTS,
    COLOR_P_HEAD,
    COLOR_P_BODY,
)
from .entities import Player
from .managers import EntityManager, HungerSystem


class SpaceSerpentScene(Scene):
    """
    Space Serpent integrated as an arcade Scene.
    ESC: back to Game Select
    R: reboot run when game over
    Right-click: invisibility (unchanged)
    Hold L-click: speed boost
    """

    def __init__(self, manager, window_size: Tuple[int, int]) -> None:
        super().__init__(manager)
        self.window_width, self.window_height = window_size

        self.screen_rect = pygame.Rect(0, 0, self.window_width, self.window_height)
        self.clock_font = pygame.font.SysFont("Courier", 18, bold=True)
        self.game_over_font = pygame.font.SysFont("Impact", 60)

        self._init_state()

    def _init_state(self) -> None:
        # Match original main() initialisation
        self.player = Player(
            WORLD_WIDTH // 2,
            WORLD_HEIGHT // 2,
            PLAYER_START_SEGMENTS,
            COLOR_P_HEAD,
            COLOR_P_BODY,
        )
        self.entity_manager = EntityManager()
        self.entity_manager.spawn_jellyfish(25)
        self.hunger_system = HungerSystem(self.player)

        self.game_over = False
        self.cam_x, self.cam_y = 0.0, 0.0

    # ---------- Scene API ----------

    def handle_event(self, event: pygame.event.Event) -> None:
        # Global ESC → back to Game Select
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.manager.pop()
            return

        if event.type == pygame.KEYDOWN and event.key == pygame.K_r and self.game_over:
            # reboot run
            self._init_state()
            return

        if event.type == pygame.MOUSEBUTTONDOWN and not self.game_over:
            if event.button == 3:  # right-click
                self.player.use_invisibility()

    def update(self, dt: float) -> None:
        mouse_buttons = pygame.mouse.get_pressed()
        is_throttling = mouse_buttons[0]

        if not self.game_over:
            # --- Camera smooth follow (same as original main) ---
            target_cam_x = self.player.segments[0].x - SCREEN_WIDTH // 2
            target_cam_y = self.player.segments[0].y - SCREEN_HEIGHT // 2

            self.cam_x += (target_cam_x - self.cam_x) * 0.08
            self.cam_y += (target_cam_y - self.cam_y) * 0.08

            self.cam_x = max(0, min(self.cam_x, WORLD_WIDTH - SCREEN_WIDTH))
            self.cam_y = max(0, min(self.cam_y, WORLD_HEIGHT - SCREEN_HEIGHT))

            # --- Logic ---
            mx_screen, my_screen = pygame.mouse.get_pos()
            self.player.update_player_logic(
                mx_screen + self.cam_x,
                my_screen + self.cam_y,
                dt,
                is_throttling,
            )
            self.entity_manager.update_entities(dt)
            self.entity_manager.update_dragon(self.player, dt)
            self.hunger_system.update(dt)

            # --- Collision ---
            p_rect = self.player.head_rect

            # Jellyfish
            for jelly in self.entity_manager.jellyfish_list[:]:
                if p_rect.colliderect(jelly.rect):
                    self.entity_manager.jellyfish_list.remove(jelly)
                    self.entity_manager.trigger_eat_effect(
                        jelly.x, jelly.y, COLOR_PARTICLE_EAT
                    )
                    self.hunger_system.feed()

            # Potions
            for pot in self.entity_manager.potions_list[:]:
                if p_rect.colliderect(pot.rect):
                    if self.player.add_potion(pot.type):
                        self.entity_manager.trigger_eat_effect(
                            pot.x, pot.y, COLOR_POTION_SPD
                        )
                        self.entity_manager.potions_list.remove(pot)

            # Dragon collisions
            if self.entity_manager.dragon:
                d_rect = self.entity_manager.dragon.head_rect
                if p_rect.colliderect(d_rect):
                    self.game_over = True

                for seg in self.player.segments:
                    s_rect = pygame.Rect(
                        seg.x - seg.size,
                        seg.y - seg.size,
                        seg.size * 2,
                        seg.size * 2,
                    )
                    if d_rect.colliderect(s_rect):
                        self.game_over = True

            if len(self.player.segments) == 0:
                self.game_over = True

    def render(self, surface: pygame.surface.Surface) -> None:
        surface.fill(COLOR_BG)

        # Parallax Grid (same logic as original main)
        grid_spacing = 120
        off_x, off_y = int(self.cam_x) % grid_spacing, int(self.cam_y) % grid_spacing
        for x in range(-grid_spacing, SCREEN_WIDTH + grid_spacing, grid_spacing):
            pygame.draw.line(
                surface,
                COLOR_GRID,
                (x - off_x, 0),
                (x - off_x, SCREEN_HEIGHT),
            )
        for y in range(-grid_spacing, SCREEN_HEIGHT + grid_spacing, grid_spacing):
            pygame.draw.line(
                surface,
                COLOR_GRID,
                (0, y - off_y),
                (SCREEN_WIDTH, y - off_y),
            )

        # World Border
        pygame.draw.rect(
            surface,
            (30, 0, 50),
            (-self.cam_x, -self.cam_y, WORLD_WIDTH, WORLD_HEIGHT),
            4,
        )

        # Entities
        self.entity_manager.draw(surface, self.cam_x, self.cam_y)
        self.player.draw(surface, self.cam_x, self.cam_y)

        # UI Overlay
        # Survival Time
        time_surf = self.clock_font.render(
            f"SURVIVED: {self.hunger_system.survival_time:.1f}s",
            True,
            COLOR_UI_TEXT,
        )
        surface.blit(time_surf, (20, 20))

        # Hunger Bar
        bar_w, bar_h = 250, 12
        fill_pct = max(
            0,
            1.0 - (self.hunger_system.hunger_clock / HUNGER_THRESHOLD),
        )
        pygame.draw.rect(
            surface,
            (40, 10, 10),
            (20, 50, bar_w, bar_h),
            border_radius=4,
        )
        pygame.draw.rect(
            surface,
            (255, 50, 50),
            (20, 50, bar_w * fill_pct, bar_h),
            border_radius=4,
        )
        pygame.draw.rect(
            surface,
            (255, 255, 255),
            (20, 50, bar_w, bar_h),
            1,
            border_radius=4,
        )

        # Inventory icons
        inv_y = SCREEN_HEIGHT - 50

        # Invis
        col_i = COLOR_POTION_INV if self.player.inv_invis > 0 else (60, 60, 60)
        pygame.draw.circle(surface, col_i, (40, inv_y), 15)
        if self.player.inv_invis > 0:
            pygame.draw.circle(surface, (255, 255, 255), (40, inv_y), 15, 2)
        surface.blit(
            self.clock_font.render(
                f"x{self.player.inv_invis} (R-Click)", True, (200, 200, 200)
            ),
            (65, inv_y - 10),
        )

        # Speed
        col_s = COLOR_POTION_SPD if self.player.inv_speed > 0 else (60, 60, 60)
        pygame.draw.circle(surface, col_s, (220, inv_y), 15)
        if self.player.inv_speed > 0:
            pygame.draw.circle(surface, (255, 255, 255), (220, inv_y), 15, 2)
        surface.blit(
            self.clock_font.render(
                f"x{self.player.inv_speed} (Hold L-Click)", True, (200, 200, 200)
            ),
            (245, inv_y - 10),
        )

        # Game Over overlay
        if self.game_over:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.set_alpha(150)
            overlay.fill((0, 0, 0))
            surface.blit(overlay, (0, 0))

            txt = self.game_over_font.render("CRITICAL FAILURE", True, (255, 50, 50))
            surface.blit(
                txt,
                (
                    SCREEN_WIDTH // 2 - txt.get_width() // 2,
                    SCREEN_HEIGHT // 2 - 50,
                ),
            )

            sub_txt = self.clock_font.render(
                "Press 'R' to Reboot System", True, (200, 200, 200)
            )
            surface.blit(
                sub_txt,
                (
                    SCREEN_WIDTH // 2 - sub_txt.get_width() // 2,
                    SCREEN_HEIGHT // 2 + 20,
                ),
            )