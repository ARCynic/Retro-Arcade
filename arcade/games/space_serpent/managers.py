import pygame
import random
import math
from .entities import Creature, Jellyfish, Potion, Particle
from .config import *


class ParticleManager:
    def __init__(self):
        self.particles = []

    def emit(self, x, y, color, count=10, speed=2.0):
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            v_spd = random.uniform(0.5, speed)
            vx = math.cos(angle) * v_spd
            vy = math.sin(angle) * v_spd
            self.particles.append(Particle(x, y, color, (vx, vy), life=random.uniform(0.5, 1.0)))

    def update(self, dt):
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]

    def draw(self, surface, cam_x, cam_y):
        for p in self.particles:
            p.draw(surface, cam_x, cam_y)


class EntityManager:
    def __init__(self):
        self.jellyfish_list = []
        self.potions_list = []
        self.dragon = None
        self.dragon_state = "ROAM"
        self.dragon_evade_counter = 0.0
        self.dragon_timer = 0
        self.dragon_cooldown = DRAGON_MIN_INTERVAL
        self.particles = ParticleManager()

    def spawn_jellyfish(self, count=1):
        for _ in range(count):
            x = random.randint(100, WORLD_WIDTH - 100)
            y = random.randint(100, WORLD_HEIGHT - 100)
            self.jellyfish_list.append(Jellyfish(x, y))

    def spawn_potion(self):
        x = random.randint(100, WORLD_WIDTH - 100)
        y = random.randint(100, WORLD_HEIGHT - 100)
        p_type = random.choice(['invisibility', 'speed'])
        self.potions_list.append(Potion(x, y, p_type))

    def update_entities(self, dt):
        # Update Particles
        self.particles.update(dt)

        # Food
        for jelly in self.jellyfish_list:
            jelly.update()
        if len(self.jellyfish_list) < 25:
            self.spawn_jellyfish()

        # Potions
        for pot in self.potions_list:
            pot.update()
        if random.random() < POTION_SPAWN_CHANCE and len(self.potions_list) < 8:
            self.spawn_potion()

    def update_dragon(self, player, dt):
        if self.dragon is None:
            self.dragon_timer += 1
            if self.dragon_timer > self.dragon_cooldown:
                if random.random() < DRAGON_SPAWN_CHANCE:
                    self._spawn_dragon()
        else:
            d_head = self.dragon.segments[0]
            p_head = player.segments[0]
            dist = math.hypot(d_head.x - p_head.x, d_head.y - p_head.y)

            target_x, target_y = p_head.x, p_head.y
            speed = DRAGON_SPEED_ROAM

            if self.dragon_state == "ROAM":
                target_x = d_head.x + math.sin(pygame.time.get_ticks() * 0.001) * 300
                target_y = d_head.y + math.cos(pygame.time.get_ticks() * 0.0007) * 300

                if dist < DRAGON_DETECT_RADIUS and not player.is_hidden:
                    self.dragon_state = "CHASE"
                    # Alert Particles
                    self.particles.emit(d_head.x, d_head.y, (255, 0, 0), count=20, speed=5)

            elif self.dragon_state == "CHASE":
                speed = DRAGON_SPEED_CHASE
                if dist > DRAGON_ESCAPE_RADIUS:
                    self.dragon_state = "ROAM"
                elif player.is_hidden:
                    lower_bound = DRAGON_DETECT_RADIUS
                    upper_bound = DRAGON_DETECT_RADIUS * 1.25
                    if lower_bound < dist < upper_bound:
                        self.dragon_evade_counter += dt
                        if self.dragon_evade_counter >= DRAGON_EVADE_TIMER:
                            self.dragon_state = "ROAM"
                            self.dragon_evade_counter = 0
                    else:
                        pass  # Do nothing (keep chasing last known pos ideally, but simplify)
                else:
                    self.dragon_evade_counter = 0

            self.dragon.update_ik(target_x, target_y, speed_override=speed)

    def _spawn_dragon(self):
        x = random.randint(0, WORLD_WIDTH)
        y = random.randint(0, WORLD_HEIGHT)
        self.dragon = Creature(x, y, 35, COLOR_D_HEAD, COLOR_D_BODY, DRAGON_SIZE_MULTIPLIER)
        self.dragon_state = "ROAM"
        self.particles.emit(x, y, COLOR_D_GLOW, count=50, speed=4)  # Spawn effect

    def trigger_eat_effect(self, x, y, color):
        self.particles.emit(x, y, color, count=8, speed=3)

    def draw(self, surface, cam_x, cam_y):
        # Draw Particles below entities? Or above? Let's do below for less clutter
        self.particles.draw(surface, cam_x, cam_y)

        for jelly in self.jellyfish_list:
            jelly.draw(surface, cam_x, cam_y)

        for pot in self.potions_list:
            pot.draw(surface, cam_x, cam_y)

        if self.dragon:
            self.dragon.draw(surface, cam_x, cam_y)

            hx, hy = self.dragon.segments[0].x - cam_x, self.dragon.segments[0].y - cam_y

            # Detection Aura
            if -200 < hx < SCREEN_WIDTH + 200 and -200 < hy < SCREEN_HEIGHT + 200:
                color = COLOR_D_DETECT
                if self.dragon_state == "CHASE":
                    color = COLOR_D_EVADE

                # Draw Aura (Transparent Surface)
                aura_surf = pygame.Surface((DRAGON_DETECT_RADIUS * 2, DRAGON_DETECT_RADIUS * 2), pygame.SRCALPHA)
                pygame.draw.circle(aura_surf, color, (DRAGON_DETECT_RADIUS, DRAGON_DETECT_RADIUS), DRAGON_DETECT_RADIUS,
                                   2)
                # Fill faint
                pygame.draw.circle(aura_surf, (*color[:3], 10), (DRAGON_DETECT_RADIUS, DRAGON_DETECT_RADIUS),
                                   DRAGON_DETECT_RADIUS)
                surface.blit(aura_surf, (hx - DRAGON_DETECT_RADIUS, hy - DRAGON_DETECT_RADIUS))

                # Evasion Zone
                if self.dragon_state == "CHASE":
                    radius_safe = int(DRAGON_DETECT_RADIUS * 1.25)
                    pygame.draw.circle(surface, (200, 200, 0), (int(hx), int(hy)), radius_safe, 1)

                    if self.dragon_evade_counter > 0:
                        pct = self.dragon_evade_counter / DRAGON_EVADE_TIMER
                        pygame.draw.rect(surface, (0, 255, 0), (hx - 50, hy - 80, 100 * pct, 6))
                        pygame.draw.rect(surface, (255, 255, 255), (hx - 50, hy - 80, 100, 6), 1)


class HungerSystem:
    def __init__(self, player):
        self.player = player
        self.hunger_clock = 0.0
        self.survival_time = 0.0

    def update(self, dt):
        self.survival_time += dt
        self.hunger_clock += dt
        if self.hunger_clock >= HUNGER_THRESHOLD:
            self.player.remove_segment()
            self.hunger_clock = 0
            return True
        return False

    def feed(self):
        self.hunger_clock = max(0, self.hunger_clock - 2.0)
        for _ in range(FOOD_NUTRITION):
            self.player.add_segment(0, 0)