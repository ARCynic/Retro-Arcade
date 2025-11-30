import pygame
import math
import random
import logging
from .config import *

class Star:
    def __init__(self):
        self.x = random.randint(0, SCREEN_WIDTH)
        self.y = random.randint(0, SCREEN_HEIGHT)
        self.size = random.randint(1, 3)
        # Parallax factor: Closer stars (brighter) move faster than distant ones
        self.brightness = random.randint(50, 255)
        self.parallax = (self.brightness / 255) * 0.5 

    def update(self, player_vel):
        # Move stars opposite to player direction to create movement illusion
        self.x -= player_vel.x * self.parallax
        self.y -= player_vel.y * self.parallax

        # Infinite looping logic for stars
        if self.x < 0: self.x += SCREEN_WIDTH
        if self.x > SCREEN_WIDTH: self.x -= SCREEN_WIDTH
        if self.y < 0: self.y += SCREEN_HEIGHT
        if self.y > SCREEN_HEIGHT: self.y -= SCREEN_HEIGHT
    
    def draw(self, surface):
        pygame.draw.circle(surface, (self.brightness, self.brightness, self.brightness), (int(self.x), int(self.y)), 1)

class Particle:
    def __init__(self, x, y, color):
        self.pos = pygame.Vector2(x, y)
        angle = random.uniform(0, math.pi * 2)
        speed = random.uniform(1, 4)
        self.vel = pygame.Vector2(math.cos(angle) * speed, math.sin(angle) * speed)
        self.color = color
        self.life = random.randint(20, 40)
        self.size = random.randint(2, 4)

    def update(self):
        self.pos += self.vel
        self.life -= 1
        self.size = max(0, self.size - 0.05)

    def draw(self, surface, camera_offset):
        # Apply camera offset to convert World Space to Screen Space
        screen_pos = self.pos - camera_offset
        if self.life > 0:
            pygame.draw.circle(surface, self.color, (int(screen_pos.x), int(screen_pos.y)), int(self.size))

class Bullet:
    def __init__(self, x, y, angle):
        self.pos = pygame.Vector2(x, y)
        self.vel = pygame.Vector2(math.cos(angle) * BULLET_SPEED, math.sin(angle) * BULLET_SPEED)
        self.life = BULLET_LIFETIME

    def update(self):
        self.pos += self.vel
        self.life -= 1

    def draw(self, surface, camera_offset):
        screen_pos = self.pos - camera_offset
        # Simple line for bullet
        end_pos = screen_pos - self.vel * 0.5
        pygame.draw.line(surface, COLOR_BULLET, screen_pos, end_pos, 2)

class Asteroid:
    def __init__(self, x, y, radius):
        self.pos = pygame.Vector2(x, y)
        self.radius = radius
        
        angle = random.uniform(0, math.pi * 2)
        speed = random.uniform(1, 3)
        self.vel = pygame.Vector2(math.cos(angle) * speed, math.sin(angle) * speed)
        
        self.vertices = []
        num_points = random.randint(7, 12)
        for i in range(num_points):
            theta = (i / num_points) * math.pi * 2
            r = self.radius * random.uniform(0.8, 1.2)
            self.vertices.append((math.cos(theta) * r, math.sin(theta) * r))
            
        self.rotation = 0
        self.rotation_speed = random.uniform(-0.05, 0.05)
        
        logging.info(f"Spawned Asteroid at World Coords ({int(x)}, {int(y)})")

    def update(self):
        self.pos += self.vel
        self.rotation += self.rotation_speed
        # Removed screen wrapping logic here; they exist in infinite space now

    def draw(self, surface, camera_offset):
        # Calculate screen position based on camera
        screen_pos = self.pos - camera_offset

        # Check if onscreen before drawing (Optimization)
        if -50 < screen_pos.x < SCREEN_WIDTH + 50 and -50 < screen_pos.y < SCREEN_HEIGHT + 50:
            transformed_points = []
            for x, y in self.vertices:
                rx = x * math.cos(self.rotation) - y * math.sin(self.rotation)
                ry = x * math.sin(self.rotation) + y * math.cos(self.rotation)
                transformed_points.append((screen_pos.x + rx, screen_pos.y + ry))
            
            pygame.draw.polygon(surface, COLOR_ASTEROID, transformed_points, 2)

class Player:
    def __init__(self):
        self.pos = pygame.Vector2(0, 0) # Start at world origin (0,0)
        self.vel = pygame.Vector2(0, 0)
        self.radius = 15
        self.angle = 0
        self.hp = 100
        self.shoot_cooldown = 0
        logging.info("Player entity created at world origin (0,0).")

    def update(self):
        keys = pygame.key.get_pressed()
        accel = pygame.Vector2(0, 0)

        if keys[pygame.K_w] or keys[pygame.K_UP]: accel.y -= PLAYER_ACCEL
        if keys[pygame.K_s] or keys[pygame.K_DOWN]: accel.y += PLAYER_ACCEL
        if keys[pygame.K_a] or keys[pygame.K_LEFT]: accel.x -= PLAYER_ACCEL
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]: accel.x += PLAYER_ACCEL

        self.vel += accel
        self.vel *= PLAYER_FRICTION
        
        if self.vel.length() > PLAYER_MAX_SPEED:
            self.vel.scale_to_length(PLAYER_MAX_SPEED)
            
        self.pos += self.vel

        # Removed Screen Boundary Checks (Infinite Space)

        # Aiming (Need to adjust mouse calculation because player is centered)
        # In this camera mode, player is always at center of screen, so we compare mouse to center
        mouse_x, mouse_y = pygame.mouse.get_pos()
        center_x, center_y = SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2
        self.angle = math.atan2(mouse_y - center_y, mouse_x - center_x)

        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1

    def draw(self, surface, camera_offset):
        # Convert world pos to screen pos
        screen_pos = self.pos - camera_offset

        # Space Jet Shape
        p1 = (self.radius + 10, 0) 
        p2 = (-self.radius + 5, self.radius + 5)
        p3 = (-self.radius, 5)
        p4 = (-self.radius - 5, 0)
        p5 = (-self.radius, -5)
        p6 = (-self.radius + 5, -self.radius - 5)

        points = [p1, p2, p3, p4, p5, p6]
        
        transformed_points = []
        for x, y in points:
            rx = x * math.cos(self.angle) - y * math.sin(self.angle)
            ry = x * math.sin(self.angle) + y * math.cos(self.angle)
            transformed_points.append((screen_pos.x + rx, screen_pos.y + ry))

        pygame.draw.polygon(surface, COLOR_PLAYER, transformed_points, 2)
        
        # Cockpit
        c1, c2, c3 = (5, 0), (-5, 3), (-5, -3)
        cockpit_points = []
        for x, y in [c1, c2, c3]:
             rx = x * math.cos(self.angle) - y * math.sin(self.angle)
             ry = x * math.sin(self.angle) + y * math.cos(self.angle)
             cockpit_points.append((screen_pos.x + rx, screen_pos.y + ry))
        pygame.draw.polygon(surface, COLOR_PLAYER, cockpit_points, 0)

        # Engine Thruster
        if self.vel.length() > 0.5:
            thrust_len = random.randint(10, 20)
            t1, t2, t3 = (-self.radius - 5, 0), (-self.radius - 5 - thrust_len, 3), (-self.radius - 5 - thrust_len, -3)
            thrust_points = []
            for x, y in [t1, t2, t3]:
                rx = x * math.cos(self.angle) - y * math.sin(self.angle)
                ry = x * math.sin(self.angle) + y * math.cos(self.angle)
                thrust_points.append((screen_pos.x + rx, screen_pos.y + ry))
            pygame.draw.polygon(surface, (0, 150, 255), thrust_points, 1)