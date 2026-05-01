# ─── Display ──────────────────────────────────────────────────────────────────
SCREEN_WIDTH  = 1280
SCREEN_HEIGHT = 800
FPS           = 60
TITLE         = "Dungeon Crawler"

# ─── Tile ─────────────────────────────────────────────────────────────────────
TILE_SIZE = 32

# Map in tiles
MAP_WIDTH  = 80
MAP_HEIGHT = 50

# Viewport in tiles (what the camera shows)
VIEWPORT_W = 30
VIEWPORT_H = 22

# ─── Dungeon Generation ───────────────────────────────────────────────────────
BSP_MIN_ROOM_SIZE   = 6
BSP_MAX_ROOM_SIZE   = 14
BSP_ITERATIONS      = 5
MAX_ROOMS           = 30
MIN_ROOM_SIZE       = 5
MAX_ROOM_SIZE       = 12

# ─── FOV ──────────────────────────────────────────────────────────────────────
FOV_RADIUS = 10

# ─── Physics (pixel space) ────────────────────────────────────────────────────
PLAYER_RADIUS    = 10
ENEMY_RADIUS     = 10
PLAYER_SPEED     = 180      # pixels per second
ENEMY_SPEED_BASE = 70

# ─── Combat ───────────────────────────────────────────────────────────────────
PLAYER_MAX_HP    = 100
PLAYER_ATTACK    = 18
PLAYER_DEFENSE   = 2

# ─── Projectiles ──────────────────────────────────────────────────────────────
ORB_SPEED          = 380
ORB_RADIUS         = 6
ORB_LIFETIME       = 1.8
PLAYER_FIRE_RATE   = 0.25
ENEMY_FIRE_RATE    = 1.8
ENEMY_SIGHT_PX     = 320

# ─── Floors ───────────────────────────────────────────────────────────────────
MAX_FLOOR = 10

# ─── Colours ──────────────────────────────────────────────────────────────────
BLACK        = (0,   0,   0)
WHITE        = (255, 255, 255)
DARK_GRAY    = (30,  30,  30)
MID_GRAY     = (60,  60,  60)
LIGHT_GRAY   = (120, 120, 120)

# Tiles
COL_WALL_LIT     = (130, 110, 90)
COL_WALL_DARK    = (40,  35,  30)
COL_FLOOR_LIT    = (200, 180, 140)
COL_FLOOR_DARK   = (55,  50,  40)
COL_VOID         = (10,  10,  10)

# UI
COL_HP_BAR_FG  = (200, 60,  60)
COL_HP_BAR_BG  = (80,  20,  20)
COL_XP_BAR_FG  = (60,  150, 220)
COL_XP_BAR_BG  = (20,  50,  80)
COL_PANEL_BG   = (20,  18,  15)
COL_MSG_WHITE  = (255, 255, 255)
COL_MSG_RED    = (255, 100, 100)
COL_MSG_GREEN  = (100, 255, 100)
COL_MSG_YELLOW = (255, 220, 80)
COL_MSG_GRAY   = (160, 160, 160)

# Entities
COL_PLAYER    = (240, 220, 120)
COL_GOBLIN    = (80,  160, 80)
COL_ORC       = (100, 180, 80)
COL_TROLL     = (60,  120, 60)
COL_SKELETON  = (200, 200, 180)
COL_ITEM      = (200, 180, 60)
COL_STAIRS    = (180, 160, 240)
COL_POTION    = (180, 80,  180)
COL_SWORD     = (180, 200, 240)
COL_SHIELD    = (200, 160, 80)

# Orbs
COL_ORB_PLAYER   = (120, 200, 255)
COL_ORB_ENEMY    = (255, 100, 60)

# ─── Tile type IDs ────────────────────────────────────────────────────────────
TILE_VOID        = 0
TILE_WALL        = 1
TILE_FLOOR       = 2
TILE_STAIRS_DOWN = 3