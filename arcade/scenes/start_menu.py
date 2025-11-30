from __future__ import annotations

import pygame
from arcade.scenes.game_select import GameSelectScene
from arcade.core.scene import Scene
from arcade.core.ui import Button
from arcade.core.effects import StarField, MeteorExplosions, FlameTrail

MENU_ITEMS = [
    "Continue",
    "New Game",
    "Co-op",
    "Vs AI",
    "Instructions",
    "High Scores",
    "Profile",
    "Exit",
]


class StartMenuScene(Scene):
    def __init__(self, manager, window_size: tuple[int, int]) -> None:
        super().__init__(manager)
        self.window_width, self.window_height = window_size

        # Fonts
        self.title_font = pygame.font.SysFont("Arial", 72, bold=True)
        self.menu_font = pygame.font.SysFont("Arial", 36)

        # Layers / effects
        self.starfield = StarField(window_size, num_stars=160)
        self.meteors = MeteorExplosions(window_size)
        self.flame_trail = FlameTrail()

        # Buttons
        self.buttons: list[Button] = []
        self.selected_index = 0
        self._create_buttons()

        # Mouse
        self._mouse_pos = (self.window_width // 2, self.window_height // 2)

    def _create_buttons(self) -> None:
        button_width = 360
        button_height = 52
        spacing = 14

        total_height = len(MENU_ITEMS) * (button_height + spacing) - spacing
        start_y = (self.window_height - total_height) // 2 + 70
        center_x = self.window_width // 2

        for i, label in enumerate(MENU_ITEMS):
            rect = pygame.Rect(0, 0, button_width, button_height)
            rect.centerx = center_x
            rect.y = start_y + i * (button_height + spacing)

            button = Button(
                rect=rect,
                text=label,
                font=self.menu_font,
                base_color=(20, 20, 60),
                hover_color=(70, 70, 160),
            )
            self.buttons.append(button)

    # -------- Event handling --------

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_UP:
                self.selected_index = (self.selected_index - 1) % len(self.buttons)
            elif event.key == pygame.K_DOWN:
                self.selected_index = (self.selected_index + 1) % len(self.buttons)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._activate_selected()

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
                self._activate_selected()
                break

    def _activate_selected(self) -> None:
        label = MENU_ITEMS[self.selected_index]
        print(f"[StartMenu] Activated: {label}")

        if label == "Continue":
            # TODO: later, load last game/profile
            pass

        elif label == "New Game":
            # Go to game selection screen in "normal" mode
            self.manager.push(
                GameSelectScene(self.manager, (self.window_width, self.window_height), mode="normal")
            )

        elif label == "Co-op":
            # Later: maybe GameSelectScene with mode="coop_llm"
            self.manager.push(
                GameSelectScene(self.manager, (self.window_width, self.window_height), mode="co-op")
            )

        elif label == "Vs AI":
            # Later: GameSelectScene with mode="vs_ai"
            self.manager.push(
                GameSelectScene(self.manager, (self.window_width, self.window_height), mode="vs ai")
            )

        elif label == "Instructions":
            # TODO: push InstructionsScene
            pass

        elif label == "High Scores":
            # TODO: push HighScoresScene
            pass

        elif label == "Profile":
            # TODO: push ProfileScene
            pass

        elif label == "Exit":
            while self.manager.current() is not None:
                self.manager.pop()

    # -------- Update & render --------

    def update(self, dt: float) -> None:
        # keep mouse position up to date even if no motion event (e.g. on some systems)
        self._mouse_pos = pygame.mouse.get_pos()

        # back: stars
        self.starfield.update(dt)
        # mid: meteors / explosions
        self.meteors.update(dt)
        # front: flame trail following cursor
        self.flame_trail.update(dt, self._mouse_pos)

    def render(self, surface: pygame.surface.Surface) -> None:
        # BACKGROUND FILL
        surface.fill((5, 5, 15))

        # 1) back layer: stars
        self.starfield.draw(surface)

        # 2) mid layer: meteor explosions
        self.meteors.draw(surface)

        # 3) UI: title + buttons
        self._draw_title(surface)
        self._draw_buttons(surface)

        # 4) front: flame trail + custom cursor
        self.flame_trail.draw(surface)
        self._draw_cursor(surface)

    def _draw_title(self, surface: pygame.surface.Surface) -> None:
        title_text = self.title_font.render("Retro Arcade", True, (255, 240, 80))
        subtitle_font = pygame.font.SysFont("Arial", 24)
        subtitle_text = subtitle_font.render("Press ENTER or click to begin", True, (200, 200, 220))

        title_rect = title_text.get_rect(center=(self.window_width // 2, self.window_height // 5))
        subtitle_rect = subtitle_text.get_rect(center=(self.window_width // 2, title_rect.bottom + 26))

        surface.blit(title_text, title_rect)
        surface.blit(subtitle_text, subtitle_rect)

    def _draw_buttons(self, surface: pygame.surface.Surface) -> None:
        for i, button in enumerate(self.buttons):
            is_selected = (i == self.selected_index)
            button.draw(surface, is_selected)

    def _draw_cursor(self, surface: pygame.surface.Surface) -> None:
        x, y = self._mouse_pos

        # simple rocket/ship-shaped cursor
        body = [
            (x, y - 4),          # tip
            (x - 10, y + 18),
            (x + 10, y + 18),
        ]
        pygame.draw.polygon(surface, (240, 240, 255), body)
        pygame.draw.polygon(surface, (80, 80, 150), body, width=2)