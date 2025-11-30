import pygame
import math
import random
from .config import *


class Particle:
    def __init__(self, x, y, color, velocity, life=1.0, size=3.0):
        self.x = x
        self.y = y
        self.color = color
        self.vx, self.vy = velocity
        self.life = life
        self.max_life = life
        self.size = size

    def update(self, dt):
        self.x += self.vx * dt * 60
        self.y += self.vy * dt * 60
        self.life -= dt
        self.size = max(0, self.size - dt * 2)

    def draw(self, surface, cam_x, cam_y):
        if self.life <= 0: return
        sx, sy = self.x - cam_x, self.y - cam_y
        if -10 < sx < SCREEN_WIDTH + 10 and -10 < sy < SCREEN_HEIGHT + 10:
            alpha = int((self.life / self.max_life) * 255)
            surf = pygame.Surface((int(self.size * 2), int(self.size * 2)), pygame.SRCALPHA)
            pygame.draw.circle(surf, (*self.color, alpha), (int(self.size), int(self.size)), int(self.size))
            surface.blit(surf, (sx - self.size, sy - self.size), special_flags=pygame.BLEND_ADD)


class Segment:
    def __init__(self, x, y, size, follow_dist):
        self.x = x
        self.y = y
        self.size = size
        self.follow_dist = follow_dist
        self.angle = 0

    def follow(self, target_x, target_y):
        dx = target_x - self.x
        dy = target_y - self.y
        self.angle = math.atan2(dy, dx)
        dist = math.hypot(dx, dy)

        if dist > self.follow_dist:
            # Lerp logic for smoother trailing
            move_dist = dist - self.follow_dist
            self.x += math.cos(self.angle) * move_dist
            self.y += math.sin(self.angle) * move_dist

    def draw(self, surface, color, cam_x, cam_y, offset_x=0, offset_y=0):
        # Apply Camera Offset + Slither Offset
        sx = int(self.x - cam_x + offset_x)
        sy = int(self.y - cam_y + offset_y)

        if -50 < sx < SCREEN_WIDTH + 50 and -50 < sy < SCREEN_HEIGHT + 50:
            # Glow effect
            pygame.draw.circle(surface, (color[0] // 2, color[1] // 2, color[2] // 2), (sx, sy), int(self.size + 2))
            pygame.draw.circle(surface, color, (sx, sy), int(self.size))


class Creature:
    def __init__(self, x, y, num_segments, color_head, color_body, size_mult=1.0):
        self.segments = []
        self.color_head = color_head
        self.color_body = color_body
        self.size_mult = size_mult
        self.time = 0

        for i in range(num_segments):
            self.add_segment(x, y, i)

    def add_segment(self, x, y, index=None):
        if index is None: index = len(self.segments)
        base_s = BASE_SEGMENT_SIZE * self.size_mult
        size = max(3, base_s - (index * 0.15))
        dist = SEGMENT_DIST * self.size_mult

        if self.segments:
            prev = self.segments[-1]
            x, y = prev.x, prev.y

        self.segments.append(Segment(x, y, size, dist))

    def remove_segment(self):
        if self.segments:
            self.segments.pop()

    def update_ik(self, lead_x, lead_y, speed_override=None):
        self.time += 0.1
        head = self.segments[0]

        # Inertia Turn (Lerp angle instead of instant snap)
        dx = lead_x - head.x
        dy = lead_y - head.y
        target_angle = math.atan2(dy, dx)

        # Rotate head angle smoothly towards target
        diff = (target_angle - head.angle + math.pi) % (2 * math.pi) - math.pi
        head.angle += diff * PLAYER_TURN_SPEED

        dist = math.hypot(dx, dy)

        current_speed = speed_override if speed_override else (
            PLAYER_SPEED if self.size_mult == 1.0 else DRAGON_SPEED_ROAM)

        if dist > 5:
            head.x += math.cos(head.angle) * current_speed
            head.y += math.sin(head.angle) * current_speed

        head.x = max(0, min(head.x, WORLD_WIDTH))
        head.y = max(0, min(head.y, WORLD_HEIGHT))

        for i in range(1, len(self.segments)):
            self.segments[i].follow(self.segments[i - 1].x, self.segments[i - 1].y)

    def draw(self, surface, cam_x, cam_y):
        if not self.segments: return

        # Draw Body with Slither Offset
        for i, seg in enumerate(self.segments):
            color = self.color_head if i == 0 else self.color_body

            # Procedural Slither: Calculate lateral offset based on sine wave
            # We move perpendicular to the segment's angle
            slither_mag = 0
            if i > 0:
                # Oscillation logic
                wave = math.sin(self.time * 0.5 + i * 0.3)
                slither_mag = wave * (3 * self.size_mult)

            perp_angle = seg.angle + math.pi / 2
            off_x = math.cos(perp_angle) * slither_mag
            off_y = math.sin(perp_angle) * slither_mag

            seg.draw(surface, color, cam_x, cam_y, off_x, off_y)

            if i % 4 == 0 and i > 0:
                self.draw_fin(surface, seg, i, cam_x, cam_y, off_x, off_y)

    def draw_fin(self, surface, segment, index, cam_x, cam_y, off_x, off_y):
        fin_len = 15 * self.size_mult
        # Fin flap logic
        wave = math.sin(self.time + index) * 0.5

        sx = segment.x - cam_x + off_x
        sy = segment.y - cam_y + off_y

        if not (-50 < sx < SCREEN_WIDTH + 50 and -50 < sy < SCREEN_HEIGHT + 50): return

        angle_l = segment.angle + math.pi / 1.8 + wave
        lx = sx + math.cos(angle_l) * fin_len
        ly = sy + math.sin(angle_l) * fin_len
        pygame.draw.line(surface, (255, 255, 255), (sx, sy), (lx, ly), 1)

        angle_r = segment.angle - math.pi / 1.8 - wave
        rx = sx + math.cos(angle_r) * fin_len
        ry = sy + math.sin(angle_r) * fin_len
        pygame.draw.line(surface, (255, 255, 255), (sx, sy), (rx, ry), 1)

    @property
    def head_rect(self):
        if not self.segments: return pygame.Rect(0, 0, 0, 0)
        h = self.segments[0]
        return pygame.Rect(h.x - h.size, h.y - h.size, h.size * 2, h.size * 2)


class Player(Creature):
    def __init__(self, x, y, num_segments, color_head, color_body):
        super().__init__(x, y, num_segments, color_head, color_body, size_mult=1.0)
        self.inv_invis = 0
        self.inv_speed = 0
        self.timer_invis = 0.0
        self.is_hidden = False
        self.boost_particles = []

    def add_potion(self, p_type):
        if p_type == 'invisibility' and self.inv_invis < POTION_MAX_CARRY:
            self.inv_invis += 1
            return True
        elif p_type == 'speed' and self.inv_speed < POTION_MAX_CARRY:
            self.inv_speed += 1
            return True
        return False

    def use_invisibility(self):
        if self.inv_invis > 0 and self.timer_invis <= 0:
            self.inv_invis -= 1
            self.timer_invis = POTION_DURATION_INV
            return True
        return False

    def update_player_logic(self, target_x, target_y, dt, boost_active):
        # Invisibility Timer
        if self.timer_invis > 0:
            self.timer_invis -= dt
            prev_x, prev_y = self.segments[0].x, self.segments[0].y

            current_speed = PLAYER_SPEED
            if boost_active and self.inv_speed > 0:
                current_speed = PLAYER_BOOST_SPEED

            self.update_ik(target_x, target_y, speed_override=current_speed)

            # Check stillness
            move_delta = math.hypot(self.segments[0].x - prev_x, self.segments[0].y - prev_y)
            self.is_hidden = (move_delta < 0.5)
        else:
            self.is_hidden = False
            self.timer_invis = 0

            current_speed = PLAYER_SPEED
            if boost_active:
                current_speed = PLAYER_BOOST_SPEED
                # Add Particles for Boost
                self._emit_boost_particles()

            self.update_ik(target_x, target_y, speed_override=current_speed)

    def _emit_boost_particles(self):
        # Emit from tail
        tail = self.segments[-1]
        angle = tail.angle + math.pi  # Backward
        vx = math.cos(angle + random.uniform(-0.5, 0.5)) * 2
        vy = math.sin(angle + random.uniform(-0.5, 0.5)) * 2
        self.boost_particles.append(Particle(tail.x, tail.y, COLOR_PARTICLE_BOOST, (vx, vy), life=0.5))

    def draw(self, surface, cam_x, cam_y):
        # Draw Boost Particles
        for p in self.boost_particles:
            p.update(0.016)  # Approx dt
            p.draw(surface, cam_x, cam_y)
        self.boost_particles = [p for p in self.boost_particles if p.life > 0]

        if self.is_hidden:
            temp_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            super().draw(temp_surface, cam_x, cam_y)
            temp_surface.set_alpha(60)
            surface.blit(temp_surface, (0, 0))

            hx, hy = self.segments[0].x - cam_x, self.segments[0].y - cam_y
            font = pygame.font.SysFont("Arial", 12, bold=True)
            txt = font.render(f"HIDDEN {self.timer_invis:.1f}", True, (100, 255, 100))
            surface.blit(txt, (hx + 20, hy - 20))
        else:
            super().draw(surface, cam_x, cam_y)
            if self.timer_invis > 0:
                hx, hy = self.segments[0].x - cam_x, self.segments[0].y - cam_y
                # Draw invisibility radius indicator
                pygame.draw.circle(surface, (50, 255, 100), (int(hx), int(hy)), 25, 1)


class Jellyfish:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.radius = 10 * SCALE_FACTOR
        self.time_offset = random.random() * 10
        self.tentacles = [random.random() * 2 for _ in range(3)]

    def update(self):
        # Bioluminescent drift
        self.x += math.sin(pygame.time.get_ticks() * 0.001 + self.time_offset) * 0.3
        self.y += math.cos(pygame.time.get_ticks() * 0.001 + self.time_offset) * 0.3

    def draw(self, surface, cam_x, cam_y):
        sx, sy = self.x - cam_x, self.y - cam_y
        if not (-50 < sx < SCREEN_WIDTH + 50 and -50 < sy < SCREEN_HEIGHT + 50): return

        t = pygame.time.get_ticks() * 0.005 + self.time_offset
        pulse = math.sin(t) * 3

        # Glow Underlay
        glow_surf = pygame.Surface((60, 60), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*COLOR_JELLY_CORE, 50), (30, 30), int(self.radius + 5 + pulse))
        surface.blit(glow_surf, (sx - 30, sy - 30), special_flags=pygame.BLEND_ADD)

        # Body
        rect = (int(sx - self.radius), int(sy - self.radius), int(self.radius * 2), int(self.radius * 2))
        pygame.draw.arc(surface, COLOR_JELLY_OUTER, rect, 0, math.pi, 3)

        # Tentacles
        base_y = sy
        for i, offset in enumerate(self.tentacles):
            start_x = sx + (i - 1) * 6
            points = []
            for j in range(6):
                tx = start_x + math.sin(t + j * 0.8 + offset) * 4
                ty = base_y + j * 4
                points.append((tx, ty))
            if len(points) > 1:
                pygame.draw.lines(surface, COLOR_JELLY_CORE, False, points, 1)

    @property
    def rect(self):
        return pygame.Rect(self.x - 15, self.y - 15, 30, 30)


class Potion:
    def __init__(self, x, y, p_type):
        self.x = x
        self.y = y
        self.type = p_type
        self.time_offset = random.random() * 10

    def update(self):
        self.y += math.sin(pygame.time.get_ticks() * 0.005 + self.time_offset) * 0.5

    def draw(self, surface, cam_x, cam_y):
        sx, sy = self.x - cam_x, self.y - cam_y
        if not (-50 < sx < SCREEN_WIDTH + 50 and -50 < sy < SCREEN_HEIGHT + 50): return

        col = COLOR_POTION_INV if self.type == 'invisibility' else COLOR_POTION_SPD

        # Pulsing Glow
        glow_radius = 15 + math.sin(pygame.time.get_ticks() * 0.01) * 5
        glow_surf = pygame.Surface((50, 50), pygame.SRCALPHA)
        pygame.draw.circle(glow_surf, (*col, 60), (25, 25), int(glow_radius))
        surface.blit(glow_surf, (sx - 25, sy - 25), special_flags=pygame.BLEND_ADD)

        # Icon
        rect = pygame.Rect(sx - 6, sy - 6, 12, 12)
        pygame.draw.rect(surface, col, rect, border_radius=3)
        pygame.draw.rect(surface, (255, 255, 255), rect, 1, border_radius=3)

        label = "S" if self.type == 'speed' else "I"
        font = pygame.font.SysFont("Arial", 10, bold=True)
        txt = font.render(label, True, (0, 0, 0))
        surface.blit(txt, (sx - 3, sy - 5))

    @property
    def rect(self):
        return pygame.Rect(self.x - 15, self.y - 15, 30, 30)