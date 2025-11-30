from __future__ import annotations

import pygame
from typing import Tuple

class Button:
    """
    A refined, elegant UI button with glass-morphism, 
    smooth state transitions, and procedural glow effects.
    """

    def __init__(
        self,
        rect: pygame.Rect,
        text: str,
        font: pygame.font.Font,
        base_color: Tuple[int, int, int],
        hover_color: Tuple[int, int, int],
        border_radius: int = 16,
    ) -> None:
        self.rect = rect
        self.text = text
        self.font = font
        self.base_color = base_color
        self.hover_color = hover_color
        self.border_radius = border_radius

        # Animation state (0.0 = Base, 1.0 = Hovered)
        self._anim_progress = 0.0
        self._anim_speed = 0.2  # Speed of transition per frame (0.0 to 1.0)

        # Text setup
        self._render_text()
        
        # Pre-render a soft glow texture to save performance
        self._glow_surface = self._create_glow_texture()

    def _render_text(self) -> None:
        """Renders the text surface and centers it."""
        self._text_surface = self.font.render(self.text, True, (255, 255, 255))
        self._text_rect = self._text_surface.get_rect(center=self.rect.center)
        
        # Create a soft shadow for the text for better readability
        self._text_shadow = self.font.render(self.text, True, (0, 0, 0))
        self._text_shadow.set_alpha(80)
        self._shadow_rect = self._text_shadow.get_rect(
            center=(self.rect.centerx + 1, self.rect.centery + 2)
        )

    def _create_glow_texture(self) -> pygame.Surface:
        """Creates a multi-layered alpha surface for a bloom effect."""
        padding = 20
        w, h = self.rect.width + padding * 2, self.rect.height + padding * 2
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        
        # Draw concentric rects with fading alpha to simulate gaussian blur
        center_rect = pygame.Rect(padding, padding, self.rect.width, self.rect.height)
        
        # Use the hover color for the glow
        glow_color = (*self.hover_color, 5) # Very low alpha per layer
        
        # Reduced range (15 -> 8) for a tighter, subtler glow radius
        for i in range(8, 0, -1):
            # Inflate creates the gradient effect outwards
            r = center_rect.inflate(i * 2, i * 2)
            pygame.draw.rect(surf, glow_color, r, border_radius=self.border_radius + i)
            
        return surf

    def draw(self, surface: pygame.surface.Surface, is_selected: bool) -> None:
        """
        Draws the button to the surface.
        Handles animation logic internally based on is_selected state.
        """
        # 1. Update Animation State
        target = 1.0 if is_selected else 0.0
        # Smooth interpolation (Lerp)
        self._anim_progress += (target - self._anim_progress) * self._anim_speed

        # 2. Interpolate Colors
        # Linear interpolation between base and hover colors
        r = self.base_color[0] + (self.hover_color[0] - self.base_color[0]) * self._anim_progress
        g = self.base_color[1] + (self.hover_color[1] - self.base_color[1]) * self._anim_progress
        b = self.base_color[2] + (self.hover_color[2] - self.base_color[2]) * self._anim_progress
        current_color = (int(r), int(g), int(b))

        # 3. Draw Background Glow (only visible when transitioning/selected)
        if self._anim_progress > 0.01:
            glow_x = self.rect.centerx - self._glow_surface.get_width() // 2
            glow_y = self.rect.centery - self._glow_surface.get_height() // 2
            
            # Modulate glow alpha dynamically
            glow_copy = self._glow_surface.copy()
            # Reduced max alpha (255 -> 160) for a less intense shine
            glow_copy.set_alpha(int(160 * self._anim_progress))
            # Additive blending makes it look like light
            surface.blit(glow_copy, (glow_x, glow_y), special_flags=pygame.BLEND_ADD)

        # 4. Draw Main Glass Body
        # We draw onto a temporary surface to handle alpha blending cleanly
        body_surf = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        body_rect = pygame.Rect(0, 0, self.rect.width, self.rect.height)

        # Dynamic opacity: becomes more solid/opaque when hovered
        bg_alpha = 130 + int(70 * self._anim_progress)
        pygame.draw.rect(body_surf, (*current_color, bg_alpha), body_rect, border_radius=self.border_radius)

        # 5. Glass Highlights (The "Sheen")
        # Top half sheen (white gradient simulation)
        sheen_rect = pygame.Rect(0, 0, self.rect.width, self.rect.height // 2)
        pygame.draw.rect(body_surf, (255, 255, 255, 15), sheen_rect, 
                         border_top_left_radius=self.border_radius, 
                         border_top_right_radius=self.border_radius)
        
        # Bottom reflection (subtle darker area for depth)
        inner_shadow_rect = pygame.Rect(0, self.rect.height // 2, self.rect.width, self.rect.height // 2)
        pygame.draw.rect(body_surf, (0, 0, 0, 20), inner_shadow_rect,
                         border_bottom_left_radius=self.border_radius,
                         border_bottom_right_radius=self.border_radius)

        # 6. Border
        # Border glows white/bright when hovered, dims when idle
        border_alpha = 80 + int(100 * self._anim_progress)
        border_col = (255, 255, 255, border_alpha)
        pygame.draw.rect(body_surf, border_col, body_rect, width=2, border_radius=self.border_radius)

        # Blit the composed button body to main surface
        surface.blit(body_surf, self.rect.topleft)

        # 7. Text
        # Draw shadow then text
        surface.blit(self._text_shadow, self._shadow_rect)
        surface.blit(self._text_surface, self._text_rect)

    def contains_point(self, pos: Tuple[int, int]) -> bool:
        return self.rect.collidepoint(pos)

    def set_center_x(self, x: int) -> None:
        """Helper to recenter horizontally if needed."""
        self.rect.centerx = x
        self._text_rect.center = self.rect.center
        # Update shadow position as well
        self._shadow_rect.center = (self.rect.centerx + 1, self.rect.centery + 2)