import pygame

# --- Display ---
SCREEN_WIDTH = 1200
SCREEN_HEIGHT = 900
FPS = 60

# --- Open World ---
WORLD_WIDTH = 3000
WORLD_HEIGHT = 3000

# --- Colors (Bioluminescent Theme) ---
COLOR_BG = (8, 8, 20)             # Deep Ocean/Space Blue
COLOR_GRID = (25, 30, 50)         # Subtle Tech Grid
COLOR_UI_TEXT = (200, 240, 255)

# Player (Electric Blue/Cyan)
COLOR_P_HEAD = (0, 255, 255)
COLOR_P_BODY = (0, 180, 220)
COLOR_P_GLOW = (0, 100, 150)

# Dragon (Magma/Crimson)
COLOR_D_HEAD = (255, 60, 60)
COLOR_D_BODY = (180, 40, 40)
COLOR_D_GLOW = (255, 100, 0)
COLOR_D_DETECT = (255, 50, 50, 40)
COLOR_D_EVADE = (255, 200, 0, 40)

# Food & Items
COLOR_JELLY_CORE = (220, 100, 255) # Neon Purple
COLOR_JELLY_OUTER = (150, 50, 200)
COLOR_POTION_INV = (50, 255, 100)  # Toxic Green
COLOR_POTION_SPD = (255, 220, 50)  # Electric Gold

# Particles
COLOR_PARTICLE_BOOST = (100, 255, 255)
COLOR_PARTICLE_EAT = (255, 100, 255)
COLOR_PARTICLE_SMOKE = (100, 100, 100)

# --- Entity Scaling ---
SCALE_FACTOR = 0.7
BASE_SEGMENT_SIZE = 14 * SCALE_FACTOR
SEGMENT_DIST = 9 * SCALE_FACTOR

# --- Gameplay Physics ---
PLAYER_START_SEGMENTS = 20
PLAYER_SPEED = 6
PLAYER_BOOST_SPEED = 14          # Significant burst
PLAYER_TURN_SPEED = 0.08         # Lower = More "Weight"/Inertia (Drifty feel)

# Hunger
HUNGER_DRAIN_RATE = 1.0
HUNGER_THRESHOLD = 6.0
FOOD_NUTRITION = 2               # Grow faster to make up for difficulty

# Potions
POTION_MAX_CARRY = 2
POTION_DURATION_INV = 6.0
POTION_SPAWN_CHANCE = 0.002

# Dragon AI
DRAGON_SPAWN_CHANCE = 0.002
DRAGON_MIN_INTERVAL = 900        # Slower spawn rate
DRAGON_SPEED_ROAM = 4.0
DRAGON_SPEED_CHASE = 6.5         # Very fast, requires boost to escape
DRAGON_SIZE_MULTIPLIER = 2.2     # Boss size
DRAGON_DETECT_RADIUS = 450
DRAGON_ESCAPE_RADIUS = 700
DRAGON_EVADE_TIMER = 3.0