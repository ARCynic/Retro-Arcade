from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

import pygame

from arcade.core.scene import Scene
from arcade.core.ui import Button
from arcade.core.effects import StarField, MeteorExplosions, FlameTrail


@dataclass
class GameDefinition:
    id: str
    name: str
    tagline: str
    status: str


GAME_DEFINITIONS: List[GameDefinition] = [
    GameDefinition(
        id="neon_blaster",
        name="Neon Blaster",
        tagline="Neon vector space shooter in infinite space.",
        status="Playable prototype",
    ),
    GameDefinition(
        id="space_serpent",
        name="Space Serpent",
        tagline="Bioluminescent serpent survival in open space.",
        status="Playable prototype",
    ),
]


class GameSelectScene(Scene):
    """
    Game selection screen.
    For now, it just exposes Neon Blaster, but it’s designed to be extended.
    """

    def __init__(self, manager, window_size: Tuple[int, int], mode: str = "normal") -> None:
        super().__init__(manager)
        self.window_width, self.window_height = window_size
        self.mode = mode  # future use: normal / coop / vs_ai, etc.

        # Visuals / effects
        self.starfield = StarField(window_size, num_stars=160)
        self.meteors = MeteorExplosions(window_size)
        self.flame_trail = FlameTrail()

        # Fonts
        self.title_font = pygame.font.SysFont("Arial", 56, bold=True)
        self.subtitle_font = pygame.font.SysFont("Arial", 24)
        self.game_font = pygame.font.SysFont("Arial", 30)
        self.info_font = pygame.font.SysFont("Arial", 20)

        # UI
        self.buttons: List[Button] = []
        self.selected_index: int = 0
        self._mouse_pos = (self.window_width // 2, self.window_height // 2)

        self._create_buttons()

    # ---------- Setup ----------

    def _create_buttons(self) -> None:
        button_width = 500
        button_height = 60
        spacing = 16

        total_height = len(GAME_DEFINITIONS) * (button_height + spacing) - spacing
        start_y = (self.window_height - total_height) // 2 + 40
        center_x = self.window_width // 2

        self.buttons.clear()
        for i, game in enumerate(GAME_DEFINITIONS):
            rect = pygame.Rect(0, 0, button_width, button_height)
            rect.centerx = center_x
            rect.y = start_y + i * (button_height + spacing)

            label = f"{game.name}"
            button = Button(
                rect=rect,
                text=label,
                font=self.game_font,
                base_color=(20, 30, 70),
                hover_color=(80, 80, 180),
            )
            self.buttons.append(button)

    # ---------- Input Handling ----------

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                # Back to previous scene (Start Menu)
                self.manager.pop()
                return

            if event.key == pygame.K_UP:
                self.selected_index = (self.selected_index - 1) % len(self.buttons)
            elif event.key == pygame.K_DOWN:
                self.selected_index = (self.selected_index + 1) % len(self.buttons)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._launch_selected_game()

        elif event.type == pygame.MOUSEMOTION:
            self._mouse_pos = event.pos
            self._handle_mouse_motion(event.pos)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._mouse_pos = event.pos
            self._handle_mouse_click(event.pos)

    def _handle_mouse_motion(self, pos) -> None:
        for i, button in enumerate(self.buttons):
            if button.contains_point(pos):
                self.selected_index = i
                break

    def _handle_mouse_click(self, pos) -> None:
        for i, button in enumerate(self.buttons):
            if button.contains_point(pos):
                self.selected_index = i
                self._launch_selected_game()
                break

    # ---------- Game Launch ----------

    def _launch_selected_game(self) -> None:
        game = GAME_DEFINITIONS[self.selected_index]
        print(f"[GameSelect] Launching game: {game.id} ({game.name}) in mode={self.mode!r}")

        if game.id == "neon_blaster":
            from arcade.games.neon_blaster import NeonBlasterScene
            self.manager.push(
                NeonBlasterScene(self.manager, (self.window_width, self.window_height))
            )

        elif game.id == "space_serpent":
            from arcade.games.space_serpent import SpaceSerpentScene
            self.manager.push(
                SpaceSerpentScene(self.manager, (self.window_width, self.window_height))
            )

        else:
            # placeholder for future games
            pass

    # ---------- Update & Render ----------

    def update(self, dt: float) -> None:
        # Sync mouse in case some platforms don't send motion every frame
        self._mouse_pos = pygame.mouse.get_pos()

        self.starfield.update(dt)
        self.meteors.update(dt)
        self.flame_trail.update(dt, self._mouse_pos)

    def render(self, surface: pygame.surface.Surface) -> None:
        # background fill
        surface.fill((5, 5, 15))

        # back: stars
        self.starfield.draw(surface)
        # mid: asteroids & explosions
        self.meteors.draw(surface)

        # UI
        self._draw_title(surface)
        self._draw_game_list(surface)
        self._draw_footer(surface)

        # front: flame trail + cursor
        self.flame_trail.draw(surface)
        self._draw_cursor(surface)

    def _draw_title(self, surface: pygame.surface.Surface) -> None:
        title = "Select Game"
        title_txt = self.title_font.render(title, True, (255, 240, 100))
        title_rect = title_txt.get_rect(center=(self.window_width // 2, self.window_height // 6))
        surface.blit(title_txt, title_rect)

        mode_str = self.mode.capitalize()
        subtitle_txt = self.subtitle_font.render(
            f"Mode: {mode_str}", True, (190, 190, 220)
        )
        subtitle_rect = subtitle_txt.get_rect(
            center=(self.window_width // 2, title_rect.bottom + 26)
        )
        surface.blit(subtitle_txt, subtitle_rect)

    def _draw_game_list(self, surface: pygame.surface.Surface) -> None:
        for i, (button, game) in enumerate(zip(self.buttons, GAME_DEFINITIONS)):
            is_selected = i == self.selected_index
            button.draw(surface, is_selected)

            # Tagline & status under each button (nice small text)
            tagline_y = button.rect.bottom + 2
            status_y = tagline_y + 18

            tagline_surf = self.info_font.render(
                game.tagline, True, (190, 190, 220)
            )
            status_color = (120, 255, 160) if "Playable" in game.status else (220, 180, 80)
            status_surf = self.info_font.render(
                game.status, True, status_color
            )

            tagline_rect = tagline_surf.get_rect(midtop=(button.rect.centerx, tagline_y))
            status_rect = status_surf.get_rect(midtop=(button.rect.centerx, status_y))

            surface.blit(tagline_surf, tagline_rect)
            surface.blit(status_surf, status_rect)

    def _draw_footer(self, surface: pygame.surface.Surface) -> None:
        text = "ENTER: Launch   ESC: Back   ↑/↓ or Mouse: Choose"
        footer_txt = self.info_font.render(text, True, (170, 170, 200))
        footer_rect = footer_txt.get_rect(
            center=(self.window_width // 2, self.window_height - 40)
        )
        surface.blit(footer_txt, footer_rect)

    def _draw_cursor(self, surface: pygame.surface.Surface) -> None:
        x, y = self._mouse_pos

        # rocket / pointer shape reused from start menu
        body = [
            (x, y - 4),
            (x - 10, y + 18),
            (x + 10, y + 18),
        ]
        pygame.draw.polygon(surface, (240, 240, 255), body)
        pygame.draw.polygon(surface, (80, 80, 150), body, width=2)