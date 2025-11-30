from __future__ import annotations

import math
import random
import sys
from typing import List, Tuple, Optional

import pygame

# Utility for color interpolation
def lerp_color(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )

# ---------- STARFIELD (Slower, Deep Space) ----------

class Star:
    def __init__(self, screen_size: Tuple[int, int]) -> None:
        self.sw, self.sh = screen_size
        self.cx, self.cy = self.sw // 2, self.sh // 2
        self.reset(initial=True)

    def reset(self, initial: bool = False) -> None:
        self.x = random.uniform(-self.sw, self.sw)
        self.y = random.uniform(-self.sh, self.sh)
        self.z = random.uniform(0, self.sw) if initial else self.sw
        self.pz = self.z
        # Palette: Pale Cyan, White, Lavender
        self.color_base = random.choice([(180, 255, 255), (255, 255, 255), (220, 200, 255)])

    def update(self, dt: float) -> None:
        # Reduced speed for a more majestic feel
        speed = 300 * dt 
        self.pz = self.z
        self.z -= speed
        
        if self.z < 1:
            self.reset()
            self.z = self.sw
            self.pz = self.z

    def draw(self, surface: pygame.surface.Surface) -> None:
        factor = 200.0 / max(0.1, self.z)
        sx = int(self.cx + self.x * factor)
        sy = int(self.cy + self.y * factor)

        p_factor = 200.0 / max(0.1, self.pz)
        psx = int(self.cx + self.x * p_factor)
        psy = int(self.cy + self.y * p_factor)

        # Draw streak
        if 0 <= sx < self.sw and 0 <= sy < self.sh:
            # Distance fade
            dist_alpha = max(0, min(1.0, (1 - self.z / self.sw)))
            
            # Draw simple dot for distant stars, line for close ones
            if dist_alpha > 0.1:
                color = (
                    int(self.color_base[0] * dist_alpha),
                    int(self.color_base[1] * dist_alpha),
                    int(self.color_base[2] * dist_alpha)
                )
                pygame.draw.line(surface, color, (psx, psy), (sx, sy), max(1, int(2 * factor)))


class StarField:
    def __init__(self, screen_size: Tuple[int, int], num_stars: int = 150) -> None:
        self.stars: List[Star] = [Star(screen_size) for _ in range(num_stars)]

    def update(self, dt: float) -> None:
        for s in self.stars:
            s.update(dt)

    def draw(self, surface: pygame.surface.Surface) -> None:
        for s in self.stars:
            s.draw(surface)


# ---------- PHYSICAL PARTICLES + SHOCKWAVE + METEOR EXPLOSIONS ----------

class Particle:
    """
    Generic particle with simple physics.
    - vel: pygame.Vector2 velocity
    - drag: 0..1 applied each frame (air resistance)
    - gravity: downward acceleration (px/s^2)
    - start_color -> end_color over lifetime
    - radius shrinks if shrink=True
    """

    def __init__(
        self,
        pos: Tuple[float, float],
        vel: pygame.Vector2,
        life: float,
        radius: float,
        start_color: Tuple[int, int, int],
        end_color: Tuple[int, int, int],
        drag: float = 1.0,
        gravity: float = 0.0,
        shrink: bool = True,
    ) -> None:
        self.pos = pygame.Vector2(pos)
        self.vel = pygame.Vector2(vel)
        self.life = life
        self.age = 0.0
        self.radius = radius
        self.start_color = start_color
        self.end_color = end_color
        self.drag = drag
        self.gravity = gravity
        self.shrink = shrink

    @property
    def alive(self) -> bool:
        return self.age < self.life

    def update(self, dt: float) -> None:
        if not self.alive:
            return

        self.age += dt
        # Apply gravity + drag
        self.vel.y += self.gravity * dt
        self.vel.x *= self.drag
        self.vel.y *= self.drag
        self.pos += self.vel * dt

    def draw(self, surface: pygame.surface.Surface) -> None:
        if not self.alive:
            return

        t = self.age / self.life
        t = max(0.0, min(1.0, t))

        if self.shrink:
            radius = max(1.0, self.radius * (1.0 - t))
        else:
            radius = self.radius

        color = lerp_color(self.start_color, self.end_color, t)

        pygame.draw.circle(
            surface,
            color,
            (int(self.pos.x), int(self.pos.y)),
            int(radius),
        )


class Shockwave:
    """
    Expanding ring, scaled by explosion size & energy.
    """

    def __init__(
        self,
        pos: Tuple[float, float],
        max_radius: float,
        life: float = 0.6,
        color: Tuple[int, int, int] = (0, 255, 255),
    ) -> None:
        self.x, self.y = pos
        self.radius = 10.0
        self.max_radius = max_radius
        self.life = life
        self.age = 0.0
        self.color = color

    @property
    def alive(self) -> bool:
        return self.age < self.life

    def update(self, dt: float) -> None:
        self.age += dt
        # Ease-out expansion
        t = max(0.0, min(1.0, self.age / self.life))
        self.radius = 10 + (self.max_radius - 10) * t

    def draw(self, surface: pygame.surface.Surface) -> None:
        if not self.alive:
            return

        t = self.age / self.life
        alpha = int(255 * (1.0 - t))
        alpha = max(0, min(255, alpha))
        width = max(1, int(10 * (1.0 - t)))  # thick early, thin later

        size = int(self.radius * 2)
        s = pygame.Surface((size, size), pygame.SRCALPHA)
        pygame.draw.circle(
            s,
            (*self.color, alpha),
            (int(self.radius), int(self.radius)),
            int(self.radius),
            width,
        )
        surface.blit(s, (int(self.x - self.radius), int(self.y - self.radius)))


class Explosion:
    """
    Meteor impact explosion:
    - core "plasma" particles
    - long, directional sparks aligned with impact velocity
    - heavier rock fragments with gravity
    - cyan shockwave
    """

    def __init__(
        self,
        pos: Tuple[float, float],
        impact_velocity: Optional[pygame.Vector2] = None,
        size: float = 40.0,
    ) -> None:
        self.pos = pygame.Vector2(pos)

        if impact_velocity is None:
            impact_velocity = pygame.Vector2(random.uniform(-1, 1), random.uniform(-1, 1))

        impact_speed = impact_velocity.length()
        if impact_speed <= 0.01:
            impact_dir = pygame.Vector2(1, 0)
            impact_speed = 150.0
        else:
            impact_dir = impact_velocity.normalize()

        # Energy & scale drive counts and lifetimes
        # Clamp to reasonable range
        energy = max(0.4, min(impact_speed / 250.0, 1.6))
        scale = max(0.5, min(size / 40.0, 2.0))

        self.energy = energy
        self.scale = scale

        self.particles: List[Particle] = []
        self.fragments: List[Particle] = []  # treat fragments as bigger, heavier particles

        # --- Core plasma: bright ball that expands & fades ---
        num_core = int(25 * scale * energy) + 20
        for _ in range(num_core):
            # small radial variance
            angle = random.uniform(0, 2 * math.pi)
            dir_vec = pygame.Vector2(math.cos(angle), math.sin(angle))
            speed = random.uniform(80, 220) * energy
            vel = dir_vec * speed
            life = random.uniform(0.3, 0.7) * (0.7 + energy * 0.6)
            radius = random.uniform(3, 6) * scale

            start_color = (255, 255, 255)
            mid_color = (255, 40, 220)   # magenta
            end_color = (40, 10, 80)     # deep purple

            # Blend towards mid then end over lifetime for a "hot" center.
            p = Particle(
                pos=self.pos,
                vel=vel,
                life=life,
                radius=radius,
                start_color=start_color,
                end_color=end_color,
                drag=0.90,
                gravity=0.0,
                shrink=True,
            )
            # Store mid color as a hint in the start_color for early phase
            p.start_color = lerp_color(start_color, mid_color, 0.3)
            self.particles.append(p)

        # --- Sparks: longer-lived, directional streaks along impact dir ---
        num_sparks = int(20 * scale * energy) + 10
        for _ in range(num_sparks):
            spread = math.radians(45)
            angle = math.atan2(impact_dir.y, impact_dir.x) + random.uniform(-spread, spread)
            dir_vec = pygame.Vector2(math.cos(angle), math.sin(angle))
            speed = random.uniform(200, 420) * energy
            vel = dir_vec * speed
            life = random.uniform(0.4, 1.0) * (0.7 + energy * 0.5)
            radius = random.uniform(2, 4) * scale

            start_color = (255, 240, 160)  # bright warm
            end_color = (120, 0, 80)       # dark magenta

            spark = Particle(
                pos=self.pos,
                vel=vel,
                life=life,
                radius=radius,
                start_color=start_color,
                end_color=end_color,
                drag=0.93,
                gravity=40.0,   # slight downward arc
                shrink=True,
            )
            self.particles.append(spark)

        # --- Rock fragments: chunky debris, heavier & slower ---
        num_frag = int(10 * scale) + 4
        for _ in range(num_frag):
            angle = random.uniform(0, 2 * math.pi)
            dir_vec = pygame.Vector2(math.cos(angle), math.sin(angle))
            speed = random.uniform(80, 200) * energy
            vel = dir_vec * speed
            life = random.uniform(0.7, 1.4)
            radius = random.uniform(4, 9) * scale

            shade = random.randint(90, 140)
            start_color = (shade, shade, shade)
            end_color = (40, 40, 40)

            frag = Particle(
                pos=self.pos,
                vel=vel,
                life=life,
                radius=radius,
                start_color=start_color,
                end_color=end_color,
                drag=0.96,
                gravity=80.0,
                shrink=False,    # rocks stay roughly same size
            )
            self.fragments.append(frag)

        # Shockwave based on explosion size/energy
        max_radius = size * 3.0 * (0.7 + energy * 0.6)
        self.shockwave = Shockwave(self.pos, max_radius=max_radius, life=0.5 + 0.3 * energy)

    @property
    def alive(self) -> bool:
        return (
            self.shockwave.alive
            or any(p.alive for p in self.particles)
            or any(f.alive for f in self.fragments)
        )

    def update(self, dt: float) -> None:
        if self.shockwave.alive:
            self.shockwave.update(dt)

        for p in self.particles:
            if p.alive:
                p.update(dt)

        for f in self.fragments:
            if f.alive:
                f.update(dt)

    def draw(self, surface: pygame.surface.Surface) -> None:
        # Draw shockwave first (behind)
        if self.shockwave.alive:
            self.shockwave.draw(surface)

        # Then hot plasma + sparks
        for p in self.particles:
            if p.alive:
                p.draw(surface)

        # Then heavier fragments on top
        for f in self.fragments:
            if f.alive:
                f.draw(surface)


# ---------- POLYGON METEORS (Rocky Asteroids - No Glow) ----------

class PolygonMeteor:
    def __init__(self, screen_size: Tuple[int, int]) -> None:
        self.sw, self.sh = screen_size
        self.pos = pygame.Vector2(0, 0)
        self.vel = pygame.Vector2(0, 0)
        self.radius = 0.0
        self.vertices: List[Tuple[float, float]] = []
        self.rotation = 0.0
        self.rotation_speed = 0.0
        self.reset()

    def _spawn_from_edge(self) -> None:
        margin = 100
        side = random.choice(["top", "left", "right", "bottom"])
        speed_min, speed_max = 60, 180 

        if side == "top":
            x = random.uniform(0, self.sw)
            y = -margin
            vx = random.uniform(-60, 60)
            vy = random.uniform(speed_min, speed_max)
        elif side == "left":
            x = -margin
            y = random.uniform(0, self.sh)
            vx = random.uniform(speed_min, speed_max)
            vy = random.uniform(-60, 60)
        elif side == "right":
            x = self.sw + margin
            y = random.uniform(0, self.sh)
            vx = random.uniform(-speed_max, -speed_min)
            vy = random.uniform(-60, 60)
        else: # bottom
            x = random.uniform(0, self.sw)
            y = self.sh + margin
            vx = random.uniform(-60, 60)
            vy = random.uniform(-speed_max, -speed_min)

        self.pos.update(x, y)
        self.vel.update(vx, vy)

    def _build_shape(self) -> None:
        self.vertices.clear()
        # Increased vertex count for rockier look
        num_points = random.randint(8, 12) 
        for i in range(num_points):
            theta = (i / num_points) * math.pi * 2
            # More jagged variation
            r = self.radius * random.uniform(0.7, 1.2) 
            self.vertices.append((math.cos(theta) * r, math.sin(theta) * r))

    def reset(self) -> None:
        self.radius = random.randint(30, 55)
        self._spawn_from_edge()
        self._build_shape()
        self.rotation = random.uniform(0, math.pi * 2)
        self.rotation_speed = random.uniform(-1.0, 1.0)
        
        # Solid Rock Colors (Greys)
        shade = random.randint(80, 140)
        self.color = (shade, shade, shade)
        self.edge_color = (min(255, shade + 40), min(255, shade + 40), min(255, shade + 40))

    def update(self, dt: float) -> None:
        self.pos += self.vel * dt
        self.rotation += self.rotation_speed * dt
        
        # Off screen check
        margin = 150
        if (self.pos.x < -margin or self.pos.x > self.sw + margin or 
            self.pos.y < -margin or self.pos.y > self.sh + margin):
            self.reset()

    def draw(self, surface: pygame.surface.Surface) -> None:
        cx, cy = self.pos.x, self.pos.y

        # Transform vertices
        cos_r = math.cos(self.rotation)
        sin_r = math.sin(self.rotation)
        points: list[tuple[int, int]] = []
        for x, y in self.vertices:
            rx = x * cos_r - y * sin_r
            ry = x * sin_r + y * cos_r
            points.append((int(cx + rx), int(cy + ry)))

        # Draw Solid Asteroid
        pygame.draw.polygon(surface, self.color, points, 0) 
        # Draw Lighter Outline
        pygame.draw.polygon(surface, self.edge_color, points, 2)


class MeteorExplosions:
    """
    Manages polygon meteors and their collisions.
    - On collision: spawns a physically-informed Explosion
    - Keeps track of camera shake trauma based on impact energy
    """

    def __init__(self, screen_size: Tuple[int, int]) -> None:
        self.sw, self.sh = screen_size
        count = 6
        self.meteors: List[PolygonMeteor] = [PolygonMeteor(screen_size) for _ in range(count)]
        self.explosions: List[Explosion] = []
        self.shake_trauma = 0.0

    def update(self, dt: float) -> None:
        # Decay shake over time
        self.shake_trauma = max(0.0, self.shake_trauma - dt * 0.9)

        for m in self.meteors:
            m.update(dt)

        # Collision detection
        n = len(self.meteors)
        for i in range(n):
            for j in range(i + 1, n):
                m1 = self.meteors[i]
                m2 = self.meteors[j]

                dist_sq = (m1.pos.x - m2.pos.x) ** 2 + (m1.pos.y - m2.pos.y) ** 2
                radii = m1.radius + m2.radius

                if dist_sq < radii * radii:
                    cx = (m1.pos.x + m2.pos.x) / 2
                    cy = (m1.pos.y + m2.pos.y) / 2

                    # Relative impact velocity
                    impact_vel = m1.vel - m2.vel
                    # Approximate explosion size ~ average of radii
                    size = (m1.radius + m2.radius) * 0.5

                    self.explosions.append(
                        Explosion((cx, cy), impact_velocity=impact_vel, size=size)
                    )

                    # Shake more for higher energy impacts
                    speed = impact_vel.length()
                    energy = max(0.2, min(speed / 250.0, 1.5))
                    self.shake_trauma = min(1.0, self.shake_trauma + energy * 0.7)

                    m1.reset()
                    m2.reset()

        for e in self.explosions:
            e.update(dt)

        self.explosions = [e for e in self.explosions if e.alive]

    def draw(self, surface: pygame.surface.Surface) -> None:
        for m in self.meteors:
            m.draw(surface)
        for e in self.explosions:
            e.draw(surface)

    def get_shake_offset(self) -> Tuple[int, int]:
        """
        Returns an (dx, dy) offset based on accumulated trauma.
        Use this in your render path, e.g.:
          offset = meteors.get_shake_offset()
          surface.blit(scene_surface, offset)
        """
        if self.shake_trauma <= 0:
            return (0, 0)
        amount = (self.shake_trauma ** 2) * 22.0
        dx = (random.random() * 2 - 1) * amount
        dy = (random.random() * 2 - 1) * amount
        return int(dx), int(dy)

# ---------- FLAME TRAIL (Synthwave Colors) ----------

class FlameSegment:
    def __init__(self, pos: Tuple[float, float]) -> None:
        self.x, self.y = pos
        self.age = 0.0
        self.life = 0.6
        self.vx = random.uniform(-10, 10)
        self.vy = random.uniform(-10, 10)

    @property
    def alive(self) -> bool:
        return self.age < self.life

    def update(self, dt: float) -> None:
        self.age += dt
        self.x += self.vx * dt
        self.y += self.vy * dt

    def draw(self, surface: pygame.surface.Surface, index: int) -> None:
        t = self.age / self.life
        radius = max(1, int(18 * (1 - t)))
        
        # Palette: Cyan -> Purple -> Transparent
        if t < 0.3:
            color = (0, 255, 255) # Cyan
        elif t < 0.7:
            color = (180, 0, 255) # Purple
        else:
            color = (50, 0, 100) # Dark

        pygame.draw.circle(surface, color, (int(self.x), int(self.y)), radius)


class FlameTrail:
    def __init__(self) -> None:
        self.segments: List[FlameSegment] = []
        self._emit_accumulator = 0.0
        self._emit_interval = 1 / 120

    def update(self, dt: float, pos: Tuple[int, int]) -> None:
        self._emit_accumulator += dt
        while self._emit_accumulator >= self._emit_interval:
            self._emit_accumulator -= self._emit_interval
            self.segments.append(FlameSegment(pos))

        for s in self.segments:
            if s.alive:
                s.update(dt)

        self.segments = [s for s in self.segments if s.alive]

    def draw(self, surface: pygame.surface.Surface) -> None:
        trail_surf = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        for idx, s in enumerate(self.segments):
            if s.alive:
                s.draw(trail_surf, idx)
        surface.blit(trail_surf, (0,0), special_flags=pygame.BLEND_ADD)


# ---------- MAIN EXECUTION ----------

def main():
    pygame.init()
    
    W, H = 1024, 768
    screen = pygame.display.set_mode((W, H))
    pygame.display.set_caption("Immersive Space Demo - Synth Sunset")
    
    clock = pygame.time.Clock()
    
    stars = StarField((W, H), num_stars=300)
    meteors = MeteorExplosions((W, H))
    trail = FlameTrail()
    
    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

        mx, my = pygame.mouse.get_pos()
        
        stars.update(dt)
        meteors.update(dt)
        trail.update(dt, (mx, my))
        
        shake_x, shake_y = meteors.get_shake_offset()
        
        # Deep Indigo Background
        screen.fill((15, 5, 25))
        
        world_surf = pygame.Surface((W, H))
        world_surf.fill((15, 5, 25))
        
        stars.draw(world_surf)
        meteors.draw(world_surf)
        trail.draw(world_surf)
        
        screen.blit(world_surf, (shake_x, shake_y))
        
        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()