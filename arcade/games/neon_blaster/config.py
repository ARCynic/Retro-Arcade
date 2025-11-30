import pygame

# --- Constants & Configuration ---
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 900
FPS = 60

# Colors (Neon Palette)
COLOR_BG = (5, 5, 10)
COLOR_PLAYER = (0, 255, 255)      # Cyan
COLOR_BULLET = (255, 255, 0)      # Yellow
COLOR_ASTEROID = (255, 0, 255)    # Magenta
COLOR_PARTICLE = (255, 255, 255)  # White
COLOR_TEXT = (255, 255, 255)

# Game Settings
PLAYER_ACCEL = 0.5
PLAYER_FRICTION = 0.95
PLAYER_MAX_SPEED = 6
BULLET_SPEED = 12
BULLET_LIFETIME = 60