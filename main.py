import io, json, math, os, random, struct, sys, wave, pygame

pygame.init()
try:
  pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
  AUDIO_ENABLED = True
except pygame.error:
  AUDIO_ENABLED = False

BASE_WIDTH, BASE_HEIGHT = 800, 600
fullscreen = True
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
pygame.display.set_caption(
    "Top-Down Space Shooter - Rogue-Lite Lobby & 50. Hullámos Végső Boss"
)
clock = pygame.time.Clock()


def get_data_dir():
  base = sys.executable if getattr(sys, "frozen", False) else __file__
  return os.path.dirname(os.path.abspath(base))


DATA_DIR = get_data_dir()
HIGHSCORE_FILE = os.path.join(DATA_DIR, "highscores.json")
META_FILE = os.path.join(DATA_DIR, "meta.json")
META_BACKUP_FILE = os.path.join(DATA_DIR, "meta_backup.json")

MAX_WAVES, MAX_WEAPON_LEVEL = 50, 5
FAST_WIN_THRESHOLD_SECONDS, FAST_WIN_BONUS_GOLD, FAST_WIN_BONUS_DAMAGE = (
    110.0,
    200,
    1,
)
TIME_STOP_DURATION_FRAMES = 7 * 60
DRONE_WEAPON_MODES = ["normal", "pierce", "explosive"]

low_fx_mode = False
muted = False
completed_runs = 0
selected_difficulty = "medium"

DIFFICULTY_ORDER = ["easy", "medium", "hard"]
DIFFICULTY_CONFIGS = {
    "easy": {
        "label": "Easy",
        "color": (100, 255, 140),
        "start_health": 4,
        "max_health_cap": 6,
        "enemy_hp_mult": 0.95,
        "enemy_speed_mult": 0.98,
        "powerup_chance_mult": 1.05,
        "gold_mult": 0.75,
    },
    "medium": {
        "label": "Medium",
        "color": (255, 215, 0),
        "start_health": 3,
        "max_health_cap": 5,
        "enemy_hp_mult": 1.3,
        "enemy_speed_mult": 1.18,
        "powerup_chance_mult": 0.78,
        "gold_mult": 0.75,
    },
    "hard": {
        "label": "Hard",
        "color": (255, 85, 85),
        "start_health": 2,
        "max_health_cap": 4,
        "enemy_hp_mult": 1.75,
        "enemy_speed_mult": 1.38,
        "powerup_chance_mult": 0.55,
        "gold_mult": 1.05,
    },
}

BG_COLOR = (10, 13, 28)
PLAYER_COLOR = (65, 175, 255)
BULLET_COLOR = (255, 240, 110)
PIERCE_BULLET_COLOR = (60, 245, 215)
EXPLOSIVE_BULLET_COLOR = (255, 110, 40)
BOUNCE_BULLET_COLOR = (130, 255, 80)
DICE_BULLET_COLOR = (255, 215, 70)
PLASMA_BULLET_COLOR = (180, 115, 255)
ENEMY_BULLET_COLOR = (255, 70, 115)
ENEMY_COLOR = (235, 70, 85)
FAST_ENEMY_COLOR = (20, 235, 200)
TURRET_ENEMY_COLOR = (255, 155, 45)
TEXT_COLOR = (240, 246, 255)
GOLD_COLOR = (255, 210, 55)
DRONE_COLOR = (110, 235, 255)
TANK_COLOR = (235, 95, 175)
BOSS_COLOR = (45, 140, 255)
FINAL_BOSS_COLOR = (255, 210, 45)
HALFWAY_BOSS_COLOR = (255, 90, 45)
ULTIMATE_BOSS_COLOR = (150, 60, 245)

DAMAGE_POWERUP_COLOR = (255, 50, 180)
HEAL_POWERUP_COLOR = (60, 235, 110)
MAX_HEAL_POWERUP_COLOR = (255, 130, 210)
SHIELD_POWERUP_COLOR = (80, 200, 255)
SPREAD_POWERUP_COLOR = (0, 220, 255)
PIERCE_POWERUP_COLOR = PIERCE_BULLET_COLOR
EXPLOSIVE_POWERUP_COLOR = EXPLOSIVE_BULLET_COLOR
BOUNCE_POWERUP_COLOR = BOUNCE_BULLET_COLOR
TIME_STOP_POWERUP_COLOR = (145, 85, 255)
MAGNET_POWERUP_COLOR = (255, 75, 130)
NOVA_POWERUP_COLOR = (110, 235, 255)
OVERCHARGE_POWERUP_COLOR = (255, 185, 35)

POWERUP_SPECS = {
    "speed": (255, 215, 40),
    "rapid": (255, 145, 30),
    "damage": DAMAGE_POWERUP_COLOR,
    "heal": HEAL_POWERUP_COLOR,
    "max_heal": MAX_HEAL_POWERUP_COLOR,
    "shield": SHIELD_POWERUP_COLOR,
    "spread": SPREAD_POWERUP_COLOR,
    "pierce": PIERCE_POWERUP_COLOR,
    "explosive": EXPLOSIVE_POWERUP_COLOR,
    "bounce": BOUNCE_POWERUP_COLOR,
    "time_stop": TIME_STOP_POWERUP_COLOR,
    "magnet": MAGNET_POWERUP_COLOR,
    "nova": NOVA_POWERUP_COLOR,
    "overcharge": OVERCHARGE_POWERUP_COLOR,
}
POWERUP_TYPES = list(POWERUP_SPECS.keys())

WEAPONS = {
    "standard": {
        "id": "standard",
        "name": "Alap",
        "short": "Alap",
        "cost": 0,
        "upgrade_base_cost": 40,
        "cooldown": 14,
        "rapid_cooldown": 7,
        "dmg_mult": 1.0,
        "color": BULLET_COLOR,
    },
    "dice": {
        "id": "dice",
        "name": "Kocka",
        "short": "Kocka",
        "cost": 80,
        "upgrade_base_cost": 65,
        "cooldown": 16,
        "rapid_cooldown": 9,
        "dmg_mult": 0.9,
        "color": DICE_BULLET_COLOR,
    },
    "plasma": {
        "id": "plasma",
        "name": "Plazma",
        "short": "Plazma",
        "cost": 100,
        "upgrade_base_cost": 75,
        "cooldown": 8,
        "rapid_cooldown": 4,
        "dmg_mult": 0.65,
        "color": PLASMA_BULLET_COLOR,
    },
    "rail": {
        "id": "rail",
        "name": "Railgun",
        "short": "Railgun",
        "cost": 140,
        "upgrade_base_cost": 95,
        "cooldown": 24,
        "rapid_cooldown": 13,
        "dmg_mult": 1.95,
        "color": PIERCE_BULLET_COLOR,
    },
}
WEAPON_ORDER = ["standard", "dice", "plasma", "rail"]
UPGRADEABLE_WEAPON_ORDER = ["dice", "plasma", "rail"]


def clamp_rgb(r, g, b):
  return (
      max(0, min(255, int(r))),
      max(0, min(255, int(g))),
      max(0, min(255, int(b))),
  )


def read_json(path, default):
  if not os.path.exists(path):
    return default
  try:
    with open(path, "r", encoding="utf-8") as f:
      data = json.load(f)
      return data if isinstance(data, type(default)) else default
  except (OSError, json.JSONDecodeError):
    return default


def write_json(path, data):
  try:
    with open(path, "w", encoding="utf-8") as f:
      json.dump(data, f, ensure_ascii=False, indent=2)
  except OSError:
    pass


def get_run_multiplier():
  return 1.12**completed_runs


def get_diff_cfg(diff_key=None):
  return DIFFICULTY_CONFIGS[
      diff_key if diff_key in DIFFICULTY_CONFIGS else selected_difficulty
  ]


def get_wave_modifier(wave_num):
  if wave_num % 5 != 0:
    return None
  pool = [
      {
          "id": "haste",
          "label": "1.4x SPD",
          "color": (110, 245, 255),
          "speed_mult": 1.4,
          "gold_mult": 1.0,
          "extra_boss": 0,
      },
      {
          "id": "gold_rush",
          "label": "1.75x GOLD",
          "color": (255, 210, 55),
          "speed_mult": 1.15,
          "gold_mult": 1.75,
          "extra_boss": 0,
      },
      {
          "id": "boss_surge",
          "label": "+1 BOSS",
          "color": (255, 130, 215),
          "speed_mult": 1.15,
          "gold_mult": 1.2,
          "extra_boss": 1,
      },
  ]
  return pool[(wave_num // 5 - 1) % len(pool)]


def get_weapon_upgrade_cost(weapon_id, lvl):
  base = WEAPONS.get(weapon_id, WEAPONS["standard"]).get("upgrade_base_cost", 50)
  return base + max(0, lvl - 1) * int(round(base * 0.55))


def get_weapon_level_mult(lvl):
  return 1.0 + (max(1, min(MAX_WEAPON_LEVEL, lvl)) - 1) * 0.18


def get_weapon_cooldown_reduction(lvl):
  return (max(1, min(MAX_WEAPON_LEVEL, lvl)) - 1) // 2


def default_meta():
  return {
      "bonus_damage": 0,
      "bonus_max_hp": 0,
      "dash_upgrades": 0,
      "drone_count": 0,
      "drone_damage": 1,
      "drone_weapon_idx": 0,
      "start_wave": 1,
      "completed_runs": 0,
      "total_kills": 0,
      "total_gold": 0,
      "highest_wave": 1,
      "owned_weapons": ["standard"],
      "equipped_weapon": "standard",
      "weapon_levels": {w: 1 for w in WEAPON_ORDER},
  }


def load_meta():
  base = default_meta()
  data = read_json(META_FILE, {})
  for k, v in base.items():
    if k in data and type(data[k]) is type(v):
      base[k] = data[k]
  base["drone_weapon_idx"] = max(
      0, min(len(DRONE_WEAPON_MODES) - 1, base["drone_weapon_idx"])
  )
  base["start_wave"] = max(1, min(MAX_WAVES - 4, base["start_wave"]))
  owned = ["standard"] + [
      w
      for w in base["owned_weapons"]
      if w in WEAPONS and w != "standard"
  ]
  base["owned_weapons"] = list(dict.fromkeys(owned))
  if base["equipped_weapon"] not in base["owned_weapons"]:
    base["equipped_weapon"] = "standard"
  levels = {w: 1 for w in WEAPON_ORDER}
  for w in WEAPON_ORDER:
    val = base["weapon_levels"].get(w, 1)
    if isinstance(val, int):
      levels[w] = max(1, min(MAX_WEAPON_LEVEL, val))
  base["weapon_levels"] = levels
  return base


def cycle_equipped_weapon(meta):
  owned = [w for w in WEAPON_ORDER if w in meta["owned_weapons"]]
  if len(owned) <= 1:
    return meta["equipped_weapon"]
  idx = (
      owned.index(meta["equipped_weapon"])
      if meta["equipped_weapon"] in owned
      else 0
  )
  meta["equipped_weapon"] = owned[(idx + 1) % len(owned)]
  write_json(META_FILE, meta)
  return meta["equipped_weapon"]


def create_space_arena_texture(width, height, cell_size=50):
  surf = pygame.Surface((width, height))
  surf.fill(BG_COLOR)
  rng = random.Random(2026)
  for cx, cy, rad, col in [
      (int(width * 0.22), int(height * 0.28), 135, (24, 34, 68)),
      (int(width * 0.76), int(height * 0.68), 155, (44, 22, 66)),
      (int(width * 0.52), int(height * 0.18), 110, (16, 48, 64)),
  ]:
    cloud = pygame.Surface((rad * 2, rad * 2), pygame.SRCALPHA)
    for step in range(4, 0, -1):
      pygame.draw.circle(
          cloud,
          (*col, 18 * (5 - step)),
          (rad, rad),
          int(rad * step / 4.0),
      )
    surf.blit(cloud, (cx - rad, cy - rad))
  for gx in range(0, width + 1, cell_size):
    pygame.draw.line(surf, (22, 29, 54), (gx, 0), (gx, height), 1)
  for gy in range(0, height + 1, cell_size):
    pygame.draw.line(surf, (22, 29, 54), (0, gy), (width, gy), 1)
  palette = [
      (190, 215, 255),
      (255, 245, 210),
      (165, 245, 255),
      (255, 195, 220),
  ]
  for _ in range(130):
    sx, sy, mag, star = (
        rng.randint(2, width - 3),
        rng.randint(2, height - 3),
        rng.random(),
        rng.choice(palette),
    )
    if mag < 0.72:
      surf.set_at(
          (sx, sy), clamp_rgb(star[0] * 0.55, star[1] * 0.55, star[2] * 0.65)
      )
    elif mag < 0.92:
      pygame.draw.circle(surf, star, (sx, sy), 1)
    else:
      pygame.draw.circle(surf, (255, 255, 255), (sx, sy), 2)
      pygame.draw.line(surf, star, (sx - 5, sy), (sx + 5, sy), 1)
      pygame.draw.line(surf, star, (sx, sy - 5), (sx, sy + 5), 1)
  pygame.draw.rect(surf, (58, 92, 148), pygame.Rect(0, 0, width, height), 2)
  return surf


def create_spaceship_texture(radius, hull, canopy, thruster):
  size = radius * 2 + 12
  surf = pygame.Surface((size, size), pygame.SRCALPHA)
  cx, cy = size // 2, size // 2
  hi = clamp_rgb(hull[0] + 50, hull[1] + 50, hull[2] + 50)
  lo = clamp_rgb(hull[0] - 55, hull[1] - 55, hull[2] - 55)
  for dy in (-9, 4):
    pygame.draw.rect(
        surf, thruster, pygame.Rect(cx - radius - 2, cy + dy, 6, 5), border_radius=2
    )
  poly = [
      (cx + radius + 2, cy),
      (cx + 2, cy - radius + 2),
      (cx - radius + 3, cy - radius + 6),
      (cx - radius + 6, cy),
      (cx - radius + 3, cy + radius - 6),
      (cx + 2, cy + radius - 2),
  ]
  pygame.draw.polygon(surf, hull, poly)
  pygame.draw.polygon(surf, lo, poly, 2)
  pygame.draw.line(
      surf, hi, (cx + radius - 4, cy), (cx - radius + 7, cy - radius + 8), 2
  )
  pygame.draw.ellipse(surf, canopy, pygame.Rect(cx - 3, cy - 6, 12, 12))
  pygame.draw.ellipse(surf, (255, 255, 255), pygame.Rect(cx, cy - 4, 5, 4))
  return surf


def create_space_enemy_texture(
    radius,
    base,
    ring=None,
    core=None,
    craters=False,
    boss_spikes=False,
    turret_style=False,
):
  size = radius * 2 + 16
  surf = pygame.Surface((size, size), pygame.SRCALPHA)
  cx, cy = size // 2, size // 2
  hi = clamp_rgb(base[0] + 45, base[1] + 45, base[2] + 45)
  lo = clamp_rgb(base[0] - 50, base[1] - 50, base[2] - 50)
  if boss_spikes:
    pts = [
        (
            cx + math.cos(2 * math.pi * i / 16) * (radius + 5 if i % 2 == 0 else radius - 3),
            cy + math.sin(2 * math.pi * i / 16) * (radius + 5 if i % 2 == 0 else radius - 3),
        )
        for i in range(16)
    ]
    pygame.draw.polygon(surf, lo, pts)
    pygame.draw.polygon(surf, hi, pts, 2)
  if turret_style:
    r = pygame.Rect(
        cx - radius + 2, cy - radius + 2, (radius - 2) * 2, (radius - 2) * 2
    )
    pygame.draw.rect(surf, lo, r, border_radius=5)
    pygame.draw.rect(surf, hi, r, 2, border_radius=5)
  pygame.draw.circle(surf, base, (cx, cy), radius - 3 if turret_style else radius)
  pygame.draw.arc(
      surf,
      hi,
      pygame.Rect(
          cx - radius + 2, cy - radius + 2, (radius - 2) * 2, (radius - 2) * 2
      ),
      math.radians(30),
      math.radians(160),
      max(2, radius // 6),
  )
  if craters:
    for ox, oy, rr in [(-0.35, -0.25, 0.22), (0.32, -0.20, 0.18), (0.08, 0.36, 0.24)]:
      cr_x, cr_y, cr_r = (
          int(cx + radius * ox),
          int(cy + radius * oy),
          max(2, int(radius * rr)),
      )
      pygame.draw.circle(surf, lo, (cr_x, cr_y), cr_r)
      pygame.draw.circle(surf, hi, (cr_x, cr_y), cr_r, 1)
  if ring:
    pygame.draw.circle(
        surf, ring, (cx, cy), max(4, int(radius * 0.56)), max(2, radius // 11)
    )
  if core:
    pygame.draw.circle(surf, core, (cx, cy), max(3, int(radius * 0.24)))
  pygame.draw.circle(surf, (12, 15, 28), (cx, cy), radius, 2)
  return surf


def create_powerup_texture(radius, base, kind):
  size = radius * 2 + 14
  surf = pygame.Surface((size, size), pygame.SRCALPHA)
  cx, cy = size // 2, size // 2
  hi = clamp_rgb(base[0] + 65, base[1] + 65, base[2] + 65)
  lo = clamp_rgb(base[0] - 60, base[1] - 60, base[2] - 60)
  glow = pygame.Surface((size, size), pygame.SRCALPHA)
  pygame.draw.circle(glow, (*base, 70), (cx, cy), radius + 5)
  surf.blit(glow, (0, 0))
  pygame.draw.circle(surf, base, (cx, cy), radius)
  pygame.draw.circle(surf, lo, (cx, cy), radius, 2)
  pygame.draw.arc(
      surf,
      hi,
      pygame.Rect(
          cx - radius + 2, cy - radius + 2, (radius - 2) * 2, (radius - 2) * 2
      ),
      math.radians(30),
      math.radians(150),
      2,
  )
  w = (255, 255, 255)
  if kind in ("heal", "max_heal"):
    pygame.draw.line(surf, w, (cx - 5, cy), (cx + 5, cy), 3)
    pygame.draw.line(surf, w, (cx, cy - 5), (cx, cy + 5), 3)
    if kind == "max_heal":
      pygame.draw.circle(surf, w, (cx, cy), radius - 3, 1)
  elif kind == "shield":
    pygame.draw.polygon(
        surf,
        w,
        [
            (cx, cy - 6),
            (cx + 6, cy - 3),
            (cx + 4, cy + 5),
            (cx, cy + 7),
            (cx - 4, cy + 5),
            (cx - 6, cy - 3),
        ],
        2,
    )
  elif kind in ("speed", "overcharge"):
    pygame.draw.polygon(
        surf,
        (255, 255, 190) if kind == "speed" else w,
        [
            (cx + 2, cy - 7),
            (cx - 4, cy),
            (cx + 1, cy),
            (cx - 2, cy + 7),
            (cx + 4, cy),
            (cx - 1, cy),
        ],
    )
  elif kind == "rapid":
    for dx in (-3, 3):
      pygame.draw.line(surf, w, (cx + dx, cy + 5), (cx + dx, cy - 5), 2)
      pygame.draw.line(surf, w, (cx + dx, cy - 5), (cx + dx - 3, cy - 1), 2)
      pygame.draw.line(surf, w, (cx + dx, cy - 5), (cx + dx + 3, cy - 1), 2)
  elif kind == "damage":
    pygame.draw.polygon(
        surf, w, [(cx, cy - 6), (cx + 6, cy + 4), (cx, cy + 1), (cx - 6, cy + 4)]
    )
  elif kind == "spread":
    for off in (-0.45, 0.0, 0.45):
      pygame.draw.line(
          surf,
          w,
          (cx, cy + 3),
          (cx + math.cos(off - math.pi / 2) * 7, cy + math.sin(off - math.pi / 2) * 7),
          2,
      )
  elif kind == "pierce":
    pygame.draw.line(surf, w, (cx - 6, cy), (cx + 6, cy), 2)
    for dy in (-4, 4):
      pygame.draw.line(surf, w, (cx + 2, cy + dy), (cx + 6, cy), 2)
  elif kind == "explosive":
    pygame.draw.circle(surf, (255, 245, 150), (cx, cy), 4)
    for deg in range(0, 360, 60):
      r = math.radians(deg)
      pygame.draw.line(
          surf,
          w,
          (cx + math.cos(r) * 4, cy + math.sin(r) * 4),
          (cx + math.cos(r) * 7, cy + math.sin(r) * 7),
          2,
      )
  elif kind == "bounce":
    pygame.draw.line(surf, w, (cx - 6, cy + 4), (cx, cy - 4), 2)
    pygame.draw.line(surf, w, (cx, cy - 4), (cx + 6, cy + 4), 2)
  elif kind == "time_stop":
    pygame.draw.circle(surf, w, (cx, cy), 6, 2)
    pygame.draw.line(surf, w, (cx, cy), (cx, cy - 4), 2)
    pygame.draw.line(surf, w, (cx, cy), (cx + 3, cy), 2)
  elif kind == "magnet":
    pygame.draw.arc(surf, w, pygame.Rect(cx - 5, cy - 5, 10, 10), 0, math.pi, 2)
    for dx in (-5, 5):
      pygame.draw.line(surf, w, (cx + dx, cy), (cx + dx, cy + 5), 2)
  elif kind == "nova":
    pygame.draw.circle(surf, w, (cx, cy), 3)
    pygame.draw.circle(surf, w, (cx, cy), 7, 1)
  return surf


def build_space_textures():
  tex = {
      "arena": create_space_arena_texture(BASE_WIDTH, BASE_HEIGHT),
      "player_base": create_spaceship_texture(
          20, PLAYER_COLOR, (165, 235, 255), (255, 155, 55)
      ),
      "player_speed": create_spaceship_texture(
          20, (30, 235, 130), (200, 255, 225), (120, 255, 240)
      ),
      "player_dash": create_spaceship_texture(
          20, (130, 230, 255), (255, 255, 255), (90, 200, 255)
      ),
      "enemy": create_space_enemy_texture(
          15, ENEMY_COLOR, core=(255, 195, 120), craters=True
      ),
      "fast_enemy": create_space_enemy_texture(
          11, FAST_ENEMY_COLOR, ring=(180, 255, 240), core=(255, 255, 255)
      ),
      "turret_enemy": create_space_enemy_texture(
          18,
          TURRET_ENEMY_COLOR,
          ring=(255, 230, 120),
          core=(255, 65, 95),
          turret_style=True,
      ),
      "tank_enemy": create_space_enemy_texture(
          25,
          TANK_COLOR,
          ring=(255, 190, 225),
          core=(120, 25, 80),
          craters=True,
      ),
      "boss": create_space_enemy_texture(
          40,
          BOSS_COLOR,
          ring=(140, 215, 255),
          core=(255, 255, 255),
          boss_spikes=True,
      ),
      "final_boss": create_space_enemy_texture(
          55,
          FINAL_BOSS_COLOR,
          ring=(255, 65, 65),
          core=(255, 255, 255),
          boss_spikes=True,
      ),
      "halfway_boss": create_space_enemy_texture(
          65,
          HALFWAY_BOSS_COLOR,
          ring=(255, 225, 70),
          core=(145, 55, 240),
          boss_spikes=True,
      ),
      "ultimate_boss": create_space_enemy_texture(
          75,
          ULTIMATE_BOSS_COLOR,
          ring=(255, 215, 0),
          core=(255, 75, 95),
          boss_spikes=True,
      ),
  }
  for k, col in POWERUP_SPECS.items():
    tex[f"powerup_{k}"] = create_powerup_texture(12, col, k)
  return tex


TEXTURES = build_space_textures()


def toggle_fullscreen():
  global fullscreen, screen
  fullscreen = not fullscreen
  screen = pygame.display.set_mode(
      (0, 0) if fullscreen else (BASE_WIDTH, BASE_HEIGHT),
      pygame.FULLSCREEN if fullscreen else 0,
  )


def get_scaled_mouse_pos():
  mx, my = pygame.mouse.get_pos()
  sw, sh = screen.get_size()
  if sw <= 0 or sh <= 0:
    return (BASE_WIDTH // 2, BASE_HEIGHT // 2)
  scale = min(sw / BASE_WIDTH, sh / BASE_HEIGHT)
  ox, oy = (sw - BASE_WIDTH * scale) / 2, (sh - BASE_HEIGHT * scale) / 2
  return (
      max(0.0, min(float(BASE_WIDTH), (mx - ox) / scale)),
      max(0.0, min(float(BASE_HEIGHT), (my - oy) / scale)),
  )


def samples_to_sound(samples, sr=22050):
  if not AUDIO_ENABLED:
    return None
  buf = io.BytesIO()
  with wave.open(buf, "wb") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(sr)
    wf.writeframes(
        bytearray().join(
            struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767))
            for s in samples
        )
    )
  buf.seek(0)
  return pygame.mixer.Sound(file=buf)


def create_tone_sound(f0, f1, dur, vol=0.25, wave_type="square", sr=22050):
  n = int(sr * dur)
  samples, phase = [], 0.0
  for i in range(n):
    t = i / max(1, n - 1)
    phase += (2.0 * math.pi * (f0 + (f1 - f0) * t)) / sr
    cyc = (phase / (2.0 * math.pi)) % 1.0
    val = (
        math.sin(phase)
        if wave_type == "sine"
        else (
            2.0 * abs(2.0 * cyc - 1.0) - 1.0
            if wave_type == "triangle"
            else (
                2.0 * cyc - 1.0
                if wave_type == "saw"
                else (1.0 if math.sin(phase) >= 0 else -1.0)
            )
        )
    )
    samples.append(val * vol * (1.0 - t))
  return samples_to_sound(samples, sr)


def create_explosion_sound(dur=0.22, vol=0.3, step=4, sr=22050):
  n = int(sr * dur)
  samples, noise = [], random.uniform(-1.0, 1.0)
  for i in range(n):
    t = i / max(1, n - 1)
    if i % step == 0:
      noise = random.uniform(-1.0, 1.0)
    samples.append(noise * vol * ((1.0 - t) ** 1.5))
  return samples_to_sound(samples, sr)


def build_sound_effects():
  if not AUDIO_ENABLED:
    return {}
  custom_ts = None
  for fname in os.listdir(DATA_DIR) if os.path.isdir(DATA_DIR) else []:
    low = fname.lower()
    if low.endswith((".mp3", ".wav", ".ogg")) and any(
        k in low for k in ("warudo", "time_stop", "time stop")
    ):
      try:
        custom_ts = pygame.mixer.Sound(os.path.join(DATA_DIR, fname))
        custom_ts.set_volume(0.8)
      except pygame.error:
        custom_ts = None
      break
  return {
      "shoot": create_tone_sound(680, 220, 0.07, 0.14, "square"),
      "shoot_dice": create_tone_sound(420, 920, 0.08, 0.14, "triangle"),
      "shoot_plasma": create_tone_sound(980, 360, 0.05, 0.12, "sine"),
      "shoot_rail": create_tone_sound(1250, 160, 0.12, 0.17, "saw"),
      "dash": create_tone_sound(320, 760, 0.09, 0.16, "triangle"),
      "hit": create_tone_sound(280, 140, 0.05, 0.12, "triangle"),
      "bounce": create_tone_sound(540, 820, 0.05, 0.11, "sine"),
      "kill": create_explosion_sound(0.16, 0.2, 3),
      "boom": create_explosion_sound(0.24, 0.26, 5),
      "powerup": create_tone_sound(440, 880, 0.14, 0.2, "sine"),
      "buy": create_tone_sound(520, 1040, 0.15, 0.22, "triangle"),
      "error": create_tone_sound(190, 115, 0.14, 0.2, "saw"),
      "time_stop": custom_ts
      or create_tone_sound(520, 180, 0.45, 0.9, "sine"),
      "hurt": create_explosion_sound(0.26, 0.32, 6),
      "win": create_tone_sound(523, 1046, 0.35, 0.25, "triangle"),
  }


SOUNDS = build_sound_effects()


def play_sfx(name):
  if AUDIO_ENABLED and not muted and SOUNDS.get(name):
    SOUNDS[name].play()


def load_speedrun_board():
  data = read_json(HIGHSCORE_FILE, {"speedruns": []})
  runs = data.get("speedruns", []) if isinstance(data, dict) else []
  return {"speedruns": runs[:5]}


def save_speedrun_result(name, wave_num, elapsed_seconds, won, difficulty):
  board = load_speedrun_board()
  if not won:
    return board
  board["speedruns"].append({
      "name": (name or "").strip()[:16] or "Player",
      "wave": wave_num,
      "seconds": elapsed_seconds,
      "difficulty": get_diff_cfg(difficulty)["label"],
  })
  board["speedruns"].sort(key=lambda item: item.get("seconds", float("inf")))
  board["speedruns"] = board["speedruns"][:5]
  write_json(HIGHSCORE_FILE, board)
  return board


def format_time(sec):
  sec = max(0, int(sec))
  return f"{sec // 60:02d}:{sec % 60:02d}"


def scale_enemy_hp(base_hp):
  return max(
      1,
      int(round(base_hp * get_diff_cfg()["enemy_hp_mult"] * get_run_multiplier())),
  )


def get_enemy_move_speed(base_speed, wave_num, rage=False, mod_speed_mult=1.0):
  if base_speed <= 0.0:
    return 0.0
  wave_boost = (
      1.65 if (wave_num >= 8 and base_speed > 2.0) else (1.95 if wave_num >= 8 else 1.0)
  )
  return (
      base_speed
      * wave_boost
      * (1.45 if rage else 1.0)
      * mod_speed_mult
      * get_diff_cfg()["enemy_speed_mult"]
      * get_run_multiplier()
  )


def blit_centered(surface, tex, x, y, angle_deg=0.0):
  rot = pygame.transform.rotozoom(tex, angle_deg, 1.0) if angle_deg else tex
  surface.blit(rot, rot.get_rect(center=(int(x), int(y))))


def draw_sci_fi_corners(surface, rect, color, length=12, width=2):
  x, y, w, h = rect.x, rect.y, rect.width, rect.height
  for px, py, dx, dy in (
      (x, y, 1, 1),
      (x + w, y, -1, 1),
      (x, y + h, 1, -1),
      (x + w, y + h, -1, -1),
  ):
    pygame.draw.line(surface, color, (px, py), (px + dx * length, py), width)
    pygame.draw.line(surface, color, (px, py), (px, py + dy * length), width)


def draw_centered(surface, text, font, color, cx, cy):
  surf = font.render(text, True, color)
  surface.blit(surf, (int(cx - surf.get_width() // 2), int(cy - surf.get_height() // 2)))
  return surf


class DamagePopup:

  def __init__(self, x, y, amount, color=(255, 245, 160), label=None):
    self.x, self.y = float(x) + random.uniform(-8, 8), float(y) - 10
    self.amount, self.color, self.label, self.life = amount, color, label, 28

  def update(self):
    self.y -= 0.85
    self.life -= 1

  def draw(self, surface, small_font):
    if self.life > 0:
      txt = f"-{self.amount}" if not self.label else f"{self.label} -{self.amount}"
      draw_centered(surface, txt, small_font, self.color, self.x, self.y)


class Particle:

  def __init__(self, x, y, color, speed_scale=1.0):
    ang, spd = random.uniform(0, 2 * math.pi), random.uniform(1.5, 5.5) * speed_scale
    self.x, self.y = x, y
    self.vx, self.vy = math.cos(ang) * spd, math.sin(ang) * spd
    self.radius, self.color = random.randint(2, 5), color
    self.life = self.max_life = random.randint(14, 28)

  def update(self):
    self.x += self.vx
    self.y += self.vy
    self.vx *= 0.94
    self.vy *= 0.94
    self.life -= 1

  def draw(self, surface):
    if self.life > 0:
      pygame.draw.circle(
          surface,
          self.color,
          (int(self.x), int(self.y)),
          max(1, int(self.radius * self.life / self.max_life)),
      )


def spawn_explosion(particles, x, y, color, count=12, speed_scale=1.0):
  eff = max(2, count // 3) if low_fx_mode else count
  particles.extend(Particle(x, y, color, speed_scale) for _ in range(eff))


class EnemyBullet:

  def __init__(self, x, y, angle, speed=4.2, damage=1):
    self.x, self.y, self.damage, self.radius = float(x), float(y), damage, 6
    self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed

  def update(self, time_stopped=False):
    if time_stopped:
      return False
    self.x += self.vx
    self.y += self.vy
    return not (-20 <= self.x <= BASE_WIDTH + 20 and -20 <= self.y <= BASE_HEIGHT + 20)

  def draw(self, surface):
    cx, cy = int(self.x), int(self.y)
    pygame.draw.circle(surface, ENEMY_BULLET_COLOR, (cx, cy), self.radius)
    pygame.draw.circle(surface, (255, 220, 230), (cx, cy), 2)


class Drone:

  def __init__(self, orbit_index=0, total_drones=1, damage=1, weapon_kind="normal"):
    self.total_drones = max(1, total_drones)
    self.damage, self.weapon_kind = max(1, damage), weapon_kind
    self.angle = (2 * math.pi * orbit_index) / self.total_drones
    self.cooldown = 0
    self.x = self.y = 0.0

  def update(self, player, enemies, bullets):
    self.angle += 0.045
    self.x = player.x + math.cos(self.angle) * 42
    self.y = player.y + math.sin(self.angle) * 42
    if self.cooldown > 0:
      self.cooldown -= 1
    active = [e for e in enemies if getattr(e, "spawn_warning", 0) <= 0]
    if not active or self.cooldown > 0:
      return
    nearest = min(active, key=lambda e: math.hypot(e.x - self.x, e.y - self.y))
    bullets.append(
        Bullet(
            self.x,
            self.y,
            math.atan2(nearest.y - self.y, nearest.x - self.x),
            damage=self.damage,
            kind=self.weapon_kind,
        )
    )
    self.cooldown = 32 if self.weapon_kind == "normal" else 38

  def draw(self, surface):
    col = (
        PIERCE_BULLET_COLOR
        if self.weapon_kind == "pierce"
        else (EXPLOSIVE_BULLET_COLOR if self.weapon_kind == "explosive" else DRONE_COLOR)
    )
    pygame.draw.circle(surface, col, (int(self.x), int(self.y)), 7)
    pygame.draw.circle(surface, (255, 255, 255), (int(self.x), int(self.y)), 3)


class Player:

  def __init__(self, x, y, start_health=3):
    self.x, self.y, self.radius = x, y, 20
    self.base_speed = self.speed = 5
    self.angle, self.damage, self.last_dice_roll = 0, 1, None
    for attr in (
        "speed_timer",
        "rapid_timer",
        "spread_timer",
        "pierce_timer",
        "explosive_timer",
        "bounce_timer",
        "time_stop_timer",
        "magnet_timer",
        "overcharge_timer",
        "invulnerable_timer",
        "dash_timer",
        "dash_cooldown",
    ):
      setattr(self, attr, 0)
    self.shield = False
    self.max_health = self.health = start_health
    self.dash_cooldown_max = 55
    self.dash_dx = self.dash_dy = 0.0

  @property
  def weapon_mode(self):
    mods = [
        name
        for name, t in (
            ("pierce", self.pierce_timer),
            ("explosive", self.explosive_timer),
            ("bounce", self.bounce_timer),
        )
        if t > 0
    ]
    return "+".join(mods) if mods else "normal"

  def try_dash(self, keys):
    if self.dash_cooldown > 0 or self.dash_timer > 0:
      return False
    dx = (1 if keys[pygame.K_d] or keys[pygame.K_RIGHT] else 0) - (
        1 if keys[pygame.K_a] or keys[pygame.K_LEFT] else 0
    )
    dy = (1 if keys[pygame.K_s] or keys[pygame.K_DOWN] else 0) - (
        1 if keys[pygame.K_w] or keys[pygame.K_UP] else 0
    )
    if dx == 0 and dy == 0:
      dx, dy = math.cos(self.angle), math.sin(self.angle)
    else:
      ln = math.hypot(dx, dy)
      dx, dy = dx / ln, dy / ln
    self.dash_dx, self.dash_dy = dx, dy
    self.dash_timer, self.dash_cooldown = 9, self.dash_cooldown_max
    self.invulnerable_timer = max(self.invulnerable_timer, 12)
    return True

  def update_powerups(self):
    for attr in (
        "speed_timer",
        "rapid_timer",
        "spread_timer",
        "pierce_timer",
        "explosive_timer",
        "bounce_timer",
        "time_stop_timer",
        "magnet_timer",
        "overcharge_timer",
        "invulnerable_timer",
        "dash_cooldown",
    ):
      v = getattr(self, attr)
      if v > 0:
        setattr(self, attr, v - 1)
    self.speed = 8 if self.speed_timer > 0 else self.base_speed

  def move(self, keys):
    if self.dash_timer > 0:
      self.dash_timer -= 1
      spd, dx, dy = 15, self.dash_dx, self.dash_dy
    else:
      spd = self.speed
      dx = (1 if keys[pygame.K_d] or keys[pygame.K_RIGHT] else 0) - (
          1 if keys[pygame.K_a] or keys[pygame.K_LEFT] else 0
      )
      dy = (1 if keys[pygame.K_s] or keys[pygame.K_DOWN] else 0) - (
          1 if keys[pygame.K_w] or keys[pygame.K_UP] else 0
      )
    self.x = max(self.radius, min(BASE_WIDTH - self.radius, self.x + dx * spd))
    self.y = max(self.radius, min(BASE_HEIGHT - self.radius, self.y + dy * spd))

  def update_angle(self, mouse_pos):
    self.angle = math.atan2(mouse_pos[1] - self.y, mouse_pos[0] - self.x)

  def draw(self, surface):
    tex = (
        TEXTURES["player_dash"]
        if self.dash_timer > 0
        else (TEXTURES["player_speed"] if self.speed_timer > 0 else TEXTURES["player_base"])
    )
    blink = (
        self.invulnerable_timer > 0
        and self.dash_timer == 0
        and (self.invulnerable_timer // 6) % 2 == 1
    )
    if not blink:
      blit_centered(surface, tex, self.x, self.y, -math.degrees(self.angle))
    if self.shield:
      pygame.draw.circle(surface, SHIELD_POWERUP_COLOR, (int(self.x), int(self.y)), self.radius + 6, 2)
    if self.magnet_timer > 0:
      pygame.draw.circle(surface, MAGNET_POWERUP_COLOR, (int(self.x), int(self.y)), self.radius + 11, 1)
    pygame.draw.line(
        surface,
        (255, 255, 255),
        (self.x, self.y),
        (self.x + math.cos(self.angle) * (self.radius + 10), self.y + math.sin(self.angle) * (self.radius + 10)),
        3,
    )


class Bullet:

  def __init__(self, x, y, angle, damage=1, kind="normal", weapon_id="standard", dice_roll=None):
    self.x, self.y, self.angle, self.weapon_id, self.dice_roll = x, y, angle, weapon_id, dice_roll
    self.damage = max(1, int(round(damage)))
    self.hit_enemies = set()
    tokens = set(kind.split("+")) if kind else set()
    self.has_pierce = "pierce" in tokens or weapon_id == "rail"
    self.has_explosive = "explosive" in tokens or (weapon_id == "dice" and dice_roll == 6)
    self.has_bounce = "bounce" in tokens
    self.speed = (
        10.5 if self.has_bounce else (9.5 if self.has_explosive else (12 if (self.has_pierce or weapon_id == "plasma") else 10))
    )
    base_r = 4 if weapon_id == "plasma" else (7 if weapon_id == "rail" else 5)
    if self.has_explosive:
      base_r = max(base_r, 7)
    elif self.has_pierce or self.has_bounce:
      base_r = max(base_r, 6)
    self.radius = base_r if self.damage == 1 else min(11, base_r + self.damage)
    self.pierce_left = 3 if self.has_pierce else 1
    self.explosion_radius = 65 if self.has_explosive else 0
    self.bounces_left = 3 if self.has_bounce else 0
    self.vx, self.vy = math.cos(angle) * self.speed, math.sin(angle) * self.speed

  def update(self, particles):
    self.x += self.vx
    self.y += self.vy
    bounced = False
    if self.bounces_left > 0:
      if self.x < self.radius:
        self.x, self.vx, bounced = self.radius, abs(self.vx), True
      elif self.x > BASE_WIDTH - self.radius:
        self.x, self.vx, bounced = BASE_WIDTH - self.radius, -abs(self.vx), True
      if self.y < self.radius:
        self.y, self.vy, bounced = self.radius, abs(self.vy), True
      elif self.y > BASE_HEIGHT - self.radius:
        self.y, self.vy, bounced = BASE_HEIGHT - self.radius, -abs(self.vy), True
      if bounced:
        self.bounces_left -= 1
        self.angle = math.atan2(self.vy, self.vx)
        self.hit_enemies.clear()
        play_sfx("bounce")
        spawn_explosion(particles, self.x, self.y, BOUNCE_BULLET_COLOR, 5, 0.6)
        return False
    return not (-self.radius <= self.x <= BASE_WIDTH + self.radius and -self.radius <= self.y <= BASE_HEIGHT + self.radius)

  def draw(self, surface):
    cx, cy = int(self.x), int(self.y)
    if self.weapon_id == "dice" and not (self.has_pierce or self.has_explosive or self.has_bounce):
      roll = self.dice_roll or 1
      sz = 15 + min(6, roll)
      rect = pygame.Rect(cx - sz // 2, cy - sz // 2, sz, sz)
      pygame.draw.rect(surface, (255, 220, 65) if roll == 6 else (238, 243, 252), rect, border_radius=3)
      pygame.draw.rect(surface, (255, 85, 85) if roll == 6 else (25, 28, 42), rect, 2, border_radius=3)
      pips = {
          1: [(0, 0)],
          2: [(-3, -3), (3, 3)],
          3: [(-3, -3), (0, 0), (3, 3)],
          4: [(-3, -3), (3, -3), (-3, 3), (3, 3)],
          5: [(-3, -3), (3, -3), (0, 0), (-3, 3), (3, 3)],
          6: [(-3, -3), (3, -3), (-3, 0), (3, 0), (-3, 3), (3, 3)],
      }
      for px, py in pips.get(roll, [(0, 0)]):
        pygame.draw.circle(surface, (20, 24, 38), (cx + px, cy + py), 2)
      return
    combo = int(self.has_pierce) + int(self.has_explosive) + int(self.has_bounce)
    if combo >= 2:
      base_col = EXPLOSIVE_BULLET_COLOR if self.has_explosive else (PIERCE_BULLET_COLOR if self.has_pierce else BOUNCE_BULLET_COLOR)
      ring_col = BOUNCE_BULLET_COLOR if self.has_bounce else PIERCE_BULLET_COLOR
      pygame.draw.circle(surface, base_col, (cx, cy), self.radius)
      pygame.draw.circle(surface, ring_col, (cx, cy), self.radius + 2, 2)
      pygame.draw.circle(surface, (255, 255, 255), (cx, cy), max(2, self.radius // 2))
      return
    if self.has_explosive:
      pygame.draw.circle(surface, EXPLOSIVE_BULLET_COLOR, (cx, cy), self.radius)
      pygame.draw.circle(surface, (255, 230, 80), (cx, cy), self.radius, 2)
    elif self.has_pierce or self.weapon_id == "rail":
      pygame.draw.circle(surface, PIERCE_BULLET_COLOR, (cx, cy), self.radius)
      pygame.draw.circle(surface, (255, 255, 255), (cx, cy), 3 if self.weapon_id == "rail" else max(2, self.radius // 2))
    elif self.has_bounce:
      pygame.draw.circle(surface, BOUNCE_BULLET_COLOR, (cx, cy), self.radius)
      pygame.draw.circle(surface, (20, 35, 20), (cx, cy), self.radius, 2)
      pygame.draw.circle(surface, (255, 255, 255), (cx, cy), 2)
    elif self.weapon_id == "plasma":
      pygame.draw.circle(surface, PLASMA_BULLET_COLOR, (cx, cy), self.radius)
      pygame.draw.circle(surface, (240, 215, 255), (cx, cy), 2)
    else:
      pygame.draw.circle(surface, BULLET_COLOR if self.damage == 1 else (255, 120, 220), (cx, cy), self.radius)


class PowerUp:

  def __init__(self, x, y, powerup_type=None):
    self.x = self.base_y = self.y = float(x)
    self.base_y = self.y = float(y)
    self.radius = 12
    self.type = powerup_type or random.choice(POWERUP_TYPES)
    self.color = POWERUP_SPECS.get(self.type, (255, 255, 255))

  def update(self, player=None):
    if player and player.magnet_timer > 0:
      dx, dy = player.x - self.x, player.y - self.y
      dist = math.hypot(dx, dy)
      if 0 < dist < 340:
        self.x += (dx / dist) * 6.5
        self.base_y = self.y = self.y + (dy / dist) * 6.5
        return
    self.y = self.base_y + math.sin(pygame.time.get_ticks() * 0.006 + self.x * 0.02) * 3.0

  def draw(self, surface):
    tex = TEXTURES.get(f"powerup_{self.type}")
    if tex:
      blit_centered(surface, tex, self.x, self.y)
    else:
      pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), self.radius)


class BaseEnemy:

  def __init__(self, x, y, radius, base_speed, hp, color, texture_key, is_boss=False, stationary=False, spawn_warning=0):
    self.x, self.y, self.radius = float(x), float(y), radius
    self.base_speed = 0.0 if stationary else base_speed
    self.health = self.max_health = hp
    self.color, self.texture_key = color, texture_key
    self.is_boss, self.stationary = is_boss, stationary
    self.spawn_warning = max(0, int(spawn_warning))
    self.spawn_warning_max = max(1, int(spawn_warning)) if spawn_warning > 0 else 1
    self.attack_cooldown = random.randint(60, 120)
    self.burst_remaining = self.burst_timer = self.pattern_step = self.hit_flash = 0

  def trigger_hit_flash(self, frames=4):
    self.hit_flash = max(self.hit_flash, frames)

  def update(self, px, py, wave_num, time_stopped=False, enemy_bullets=None, mod_speed_mult=1.0):
    if self.hit_flash > 0:
      self.hit_flash -= 1
    if time_stopped:
      return
    if self.spawn_warning > 0:
      self.spawn_warning -= 1
      return
    rage = self.is_boss and (self.health <= self.max_health * 0.45)
    if not self.stationary:
      spd = get_enemy_move_speed(self.base_speed, wave_num, rage, mod_speed_mult)
      dx, dy = px - self.x, py - self.y
      dist = math.hypot(dx, dy)
      if dist:
        nx, ny = dx / dist, dy / dist
        sb = self.update_strafe(wave_num) if hasattr(self, "update_strafe") else 0.0
        if sb:
          mx, my = nx - ny * sb, ny + nx * sb
          ml = math.hypot(mx, my)
          if ml:
            nx, ny = mx / ml, my / ml
        self.x += nx * spd
        self.y += ny * spd
    if enemy_bullets is None:
      return
    if self.texture_key == "tank_enemy" and wave_num > 15:
      if self.burst_remaining > 0:
        if self.burst_timer > 0:
          self.burst_timer -= 1
        else:
          enemy_bullets.append(EnemyBullet(self.x, self.y, math.atan2(py - self.y, px - self.x), 4.1))
          self.burst_remaining -= 1
          self.burst_timer = 10
          if self.burst_remaining == 0:
            self.attack_cooldown = random.randint(135, 195)
      else:
        self.attack_cooldown -= 1
        if self.attack_cooldown <= 0:
          self.burst_remaining, self.burst_timer = 3, 0
      return
    self.attack_cooldown -= 1
    if self.attack_cooldown > 0:
      return
    ang = math.atan2(py - self.y, px - self.x)
    if self.stationary:
      enemy_bullets.append(EnemyBullet(self.x, self.y, ang, 4.0))
      if wave_num >= 15:
        enemy_bullets.extend([EnemyBullet(self.x, self.y, ang + 0.25, 3.8), EnemyBullet(self.x, self.y, ang - 0.25, 3.8)])
      self.attack_cooldown = max(55, 95 - wave_num)
    elif self.is_boss:
      if self.texture_key == "ultimate_boss":
        cnt = 10 if rage else 6
        for i in range(cnt):
          enemy_bullets.append(EnemyBullet(self.x, self.y, ang + 2 * math.pi * i / cnt + self.pattern_step * 0.25, 4.6))
        self.attack_cooldown = 58 if rage else 85
      elif self.texture_key in ("halfway_boss", "final_boss"):
        cnt = 5 if rage else 3
        for i in range(cnt):
          enemy_bullets.append(EnemyBullet(self.x, self.y, ang + (i - cnt // 2) * 0.22, 4.3))
        self.attack_cooldown = 72 if rage else 105
      else:
        enemy_bullets.append(EnemyBullet(self.x, self.y, ang, 3.8))
        self.attack_cooldown = 95 if rage else 130
      self.pattern_step += 1

  def draw(self, surface):
    if self.spawn_warning > 0:
      col = (255, 210, 90) if (self.spawn_warning // 6) % 2 == 0 else TURRET_ENEMY_COLOR
      pygame.draw.circle(surface, col, (int(self.x), int(self.y)), max(self.radius, int(self.radius + 16 * self.spawn_warning / self.spawn_warning_max)), 2)
      return
    blit_centered(surface, TEXTURES[self.texture_key], self.x, self.y)
    if self.hit_flash > 0:
      pygame.draw.circle(surface, (255, 255, 255), (int(self.x), int(self.y)), self.radius + 2, 2)
    if self.health > 0 and self.max_health > 0:
      bw, bh = max(int(self.radius * 1.8), 60 if self.is_boss else 28), 8 if self.is_boss else 5
      bx, by = int(self.x - bw / 2), max(4, int(self.y - self.radius - bh - 8))
      ratio = max(0.0, min(1.0, self.health / self.max_health))
      col = (50, 220, 70) if ratio > 0.5 else ((240, 200, 40) if ratio > 0.25 else (230, 50, 50))
      bg = pygame.Rect(bx, by, bw, bh)
      pygame.draw.rect(surface, (35, 35, 45), bg)
      pygame.draw.rect(surface, col, pygame.Rect(bx, by, int(bw * ratio), bh))
      pygame.draw.rect(surface, (15, 15, 15), bg, 1)


def _edge_pos(margin):
  side = random.choice(["top", "bottom", "left", "right"])
  return {
      "top": (random.randint(0, BASE_WIDTH), -margin),
      "bottom": (random.randint(0, BASE_WIDTH), BASE_HEIGHT + margin),
      "left": (-margin, random.randint(0, BASE_HEIGHT)),
      "right": (BASE_WIDTH + margin, random.randint(0, BASE_HEIGHT)),
  }[side]


def _center_pos(avoid_pos=None):
  cx, cy = BASE_WIDTH // 2 + random.randint(-75, 75), BASE_HEIGHT // 2 + random.randint(-75, 75)
  if avoid_pos and math.hypot(cx - avoid_pos[0], cy - avoid_pos[1]) < 110:
    cx = max(60, min(BASE_WIDTH - 60, cx + (120 if cx < avoid_pos[0] else -120)))
    cy = max(60, min(BASE_HEIGHT - 60, cy + (120 if cy < avoid_pos[1] else -120)))
  return cx, cy


class Enemy(BaseEnemy):

  def __init__(self, w, h, wave):
    super().__init__(*_edge_pos(20), 15, 1.0, scale_enemy_hp(2 + wave // 3 + (wave // 10) * 2), ENEMY_COLOR, "enemy")


class FastEnemy(BaseEnemy):

  def __init__(self, w, h, wave):
    super().__init__(*_edge_pos(16), 11, 2.2, scale_enemy_hp(1 + wave // 5), FAST_ENEMY_COLOR, "fast_enemy")
    self.strafe_dir, self.strafe_timer = random.choice([-1.0, 1.0]), random.randint(28, 55)

  def update_strafe(self, wave):
    if wave <= 15:
      return 0.0
    self.strafe_timer -= 1
    if self.strafe_timer <= 0:
      self.strafe_dir, self.strafe_timer = -self.strafe_dir, random.randint(28, 55)
    return 0.65 * self.strafe_dir


class TurretEnemy(BaseEnemy):

  def __init__(self, w, h, wave, avoid_pos=None):
    super().__init__(*_center_pos(avoid_pos), 18, 0.0, scale_enemy_hp(6 + wave // 3 + (wave // 10) * 3), TURRET_ENEMY_COLOR, "turret_enemy", stationary=True, spawn_warning=45)


class TankEnemy(BaseEnemy):

  def __init__(self, w, h, wave):
    super().__init__(*_edge_pos(30), 25, 0.5, scale_enemy_hp(5 + wave // 3 + (wave // 10) * 4), TANK_COLOR, "tank_enemy")


class Boss(BaseEnemy):

  def __init__(self, w, h, wave):
    super().__init__(*_edge_pos(40), 40, 1.2, scale_enemy_hp(18 + (wave // 2) * 2 + (wave // 10) * 10), BOSS_COLOR, "boss", is_boss=True)


class FinalBoss(BaseEnemy):

  def __init__(self, w, h):
    super().__init__(w // 2, -60, 55, 0.9, scale_enemy_hp(90), FINAL_BOSS_COLOR, "final_boss", is_boss=True)


class HalfwayBoss(BaseEnemy):

  def __init__(self, w, h):
    super().__init__(w // 2, -70, 65, 0.85, scale_enemy_hp(230), HALFWAY_BOSS_COLOR, "halfway_boss", is_boss=True)


class UltimateBoss(BaseEnemy):

  def __init__(self, w, h):
    super().__init__(w // 2, -80, 75, 0.8, scale_enemy_hp(560), ULTIMATE_BOSS_COLOR, "ultimate_boss", is_boss=True)


def spawn_wave_enemies(wave_num, player_pos=None):
  mod = get_wave_modifier(wave_num)
  extra = mod["extra_boss"] if mod else 0
  if wave_num == MAX_WAVES:
    return [UltimateBoss(BASE_WIDTH, BASE_HEIGHT), TurretEnemy(BASE_WIDTH, BASE_HEIGHT, wave_num, player_pos)] + [Boss(BASE_WIDTH, BASE_HEIGHT, wave_num) for _ in range(3 + extra)]
  if wave_num == 25:
    return [HalfwayBoss(BASE_WIDTH, BASE_HEIGHT), TurretEnemy(BASE_WIDTH, BASE_HEIGHT, wave_num, player_pos)] + [Boss(BASE_WIDTH, BASE_HEIGHT, wave_num) for _ in range(1 + extra)]
  if wave_num == 10:
    return [FinalBoss(BASE_WIDTH, BASE_HEIGHT)] + [Boss(BASE_WIDTH, BASE_HEIGHT, wave_num) for _ in range(extra)]
  enemies, turret_spawned = [], False
  for _ in range(3 + wave_num * 2):
    r = random.random()
    if wave_num >= 4 and not turret_spawned and r < 0.14:
      enemies.append(TurretEnemy(BASE_WIDTH, BASE_HEIGHT, wave_num, player_pos))
      turret_spawned = True
    elif wave_num >= 6 and r < 0.28:
      enemies.append(TankEnemy(BASE_WIDTH, BASE_HEIGHT, wave_num))
    elif wave_num >= 2 and r < 0.52:
      enemies.append(FastEnemy(BASE_WIDTH, BASE_HEIGHT, wave_num))
    else:
      enemies.append(Enemy(BASE_WIDTH, BASE_HEIGHT, wave_num))
  if wave_num >= 4 and not turret_spawned:
    enemies.append(TurretEnemy(BASE_WIDTH, BASE_HEIGHT, wave_num, player_pos))
  if wave_num % 5 == 0:
    enemies.extend(Boss(BASE_WIDTH, BASE_HEIGHT, wave_num) for _ in range(max(1, wave_num // 20 + 1) + extra))
  return enemies


def apply_powerup(player, p_type, gold, enemies=None, particles=None, popups=None, shake_fn=None):
  cap = get_diff_cfg()["max_health_cap"]
  if p_type == "speed":
    player.speed_timer = 420
  elif p_type == "rapid":
    player.rapid_timer = 420
  elif p_type == "damage":
    player.damage += 1
  elif p_type == "heal":
    player.health = min(player.max_health, player.health + 1)
  elif p_type == "max_heal":
    player.max_health = min(cap, player.max_health + 1)
    player.health = min(player.max_health, player.health + 1)
  elif p_type == "shield":
    player.shield = True
  elif p_type == "spread":
    player.spread_timer = 480
  elif p_type in ("pierce", "explosive", "bounce"):
    setattr(player, f"{p_type}_timer", max(getattr(player, f"{p_type}_timer"), 480))
  elif p_type == "time_stop":
    player.time_stop_timer = TIME_STOP_DURATION_FRAMES
    play_sfx("time_stop")
    return gold + 10
  elif p_type == "magnet":
    player.magnet_timer = 480
  elif p_type == "nova":
    play_sfx("boom")
    if shake_fn:
      shake_fn(4, 7)
    if particles is not None:
      spawn_explosion(particles, player.x, player.y, NOVA_POWERUP_COLOR, 28, 1.4)
    for e in enemies or []:
      if getattr(e, "spawn_warning", 0) <= 0 and math.hypot(e.x - player.x, e.y - player.y) <= 170:
        e.health -= 4
        e.trigger_hit_flash(4)
        if popups is not None:
          popups.append(DamagePopup(e.x, e.y, 4, color=NOVA_POWERUP_COLOR))
  elif p_type == "overcharge":
    player.overcharge_timer = 420
    player.rapid_timer = max(player.rapid_timer, 420)
    player.spread_timer = max(player.spread_timer, 420)
  play_sfx("powerup")
  return gold + 3


def present_frame(virtual_surface, shake_x=0, shake_y=0):
  sw, sh = screen.get_size()
  screen.fill((5, 7, 16))
  scale = min(sw / BASE_WIDTH, sh / BASE_HEIGHT)
  dw, dh = int(BASE_WIDTH * scale), int(BASE_HEIGHT * scale)
  screen.blit(pygame.transform.smoothscale(virtual_surface, (dw, dh)), ((sw - dw) // 2 + shake_x, (sh - dh) // 2 + shake_y))
  pygame.display.flip()


def draw_speedrun_panel(surface, board, font, small_font, top_y):
  pw, ph = 540, 188
  px = (BASE_WIDTH - pw) // 2
  rect = pygame.Rect(px, top_y, pw, ph)
  pygame.draw.rect(surface, (14, 19, 36), rect, border_radius=8)
  pygame.draw.rect(surface, (68, 108, 178), rect, 2, border_radius=8)
  draw_sci_fi_corners(surface, rect, (125, 225, 255), 12, 2)
  draw_centered(surface, f"TOP 5 ({MAX_WAVES}W)", font, (110, 240, 255), px + pw // 2, top_y + 20)
  pygame.draw.line(surface, (45, 75, 130), (px + 20, top_y + 32), (px + pw - 20, top_y + 32), 1)
  runs = board.get("speedruns", [])[:5]
  for i in range(5):
    y_pos = top_y + 39 + i * 27
    pygame.draw.rect(surface, (22, 30, 54) if i % 2 == 0 else (18, 24, 44), pygame.Rect(px + 16, y_pos - 2, pw - 32, 23), border_radius=4)
    if i < len(runs):
      item = runs[i]
      col = GOLD_COLOR if i == 0 else ((210, 220, 235) if i == 1 else ((215, 145, 90) if i == 2 else TEXT_COLOR))
      txt = f"#{i + 1}  {item.get('name', 'Player')[:14]:<14}  {format_time(item.get('seconds', 0))}  |  {item.get('difficulty', 'Medium')}"
    else:
      col, txt = (115, 128, 155), f"#{i + 1}   ---"
    surface.blit(small_font.render(txt, True, col), (px + 26, y_pos + 1))


def draw_button(surface, rect, label, font, bg, border, fg, width=2):
  pygame.draw.rect(surface, bg, rect, border_radius=8)
  pygame.draw.rect(surface, border, rect, width, border_radius=8)
  draw_centered(surface, label, font, fg, rect.centerx, rect.centery)


def draw_start_menu(surface, board, meta, big_font, font, small_font, mouse_pos, confirm_reset=False):
  now_s = pygame.time.get_ticks() / 1000.0
  dim = pygame.Surface((BASE_WIDTH, BASE_HEIGHT), pygame.SRCALPHA)
  dim.fill((6, 9, 20, 145))
  surface.blit(dim, (0, 0))
  outer = pygame.Rect(22, 16, BASE_WIDTH - 44, BASE_HEIGHT - 32)
  pygame.draw.rect(surface, (42, 72, 125), outer, 1, border_radius=12)
  draw_sci_fi_corners(surface, outer, (105, 205, 255), 18, 2)

  ship_x, bob_y = BASE_WIDTH // 2, BASE_HEIGHT // 2 + 12 + math.sin(now_s * 2.4) * 5
  blit_centered(surface, TEXTURES["player_base"], ship_x, bob_y, math.sin(now_s * 1.4) * 8)
  d_cnt = max(1, meta["drone_count"])
  for i in range(d_cnt):
    ang = now_s * 1.8 + 2 * math.pi * i / d_cnt
    dx, dy = int(ship_x + math.cos(ang) * 42), int(bob_y + math.sin(ang) * 42)
    pygame.draw.circle(surface, DRONE_COLOR, (dx, dy), 6)
    pygame.draw.circle(surface, (255, 255, 255), (dx, dy), 2)

  title_s = draw_centered(surface, "SPACE SHOOTER", big_font, (120, 215, 255), BASE_WIDTH // 2, 47)
  pygame.draw.line(surface, (85, 165, 235), (BASE_WIDTH // 2 - title_s.get_width() // 2 + 12, 69), (BASE_WIDTH // 2 + title_s.get_width() // 2 - 12, 69), 2)
  draw_centered(surface, f"RUN #{completed_runs + 1}  •  W{meta['highest_wave']}  •  {meta['total_gold']}G", small_font, (205, 225, 250), BASE_WIDTH // 2, 86)

  for idx, key in enumerate(DIFFICULTY_ORDER):
    cfg = DIFFICULTY_CONFIGS[key]
    rect = pygame.Rect(165 + idx * 165, 104, 145, 30)
    active, hov = key == selected_difficulty, rect.collidepoint(mouse_pos)
    draw_button(surface, rect, f"[{idx + 1}] {cfg['label']}", font, (42, 56, 94) if active else ((28, 36, 60) if hov else (18, 23, 40)), cfg["color"] if (active or hov) else (68, 84, 120), cfg["color"], 3 if active else (2 if hov else 1))

  start_rect = pygame.Rect(150, 144, 195, 36)
  fx_rect = pygame.Rect(355, 144, 125, 36)
  reset_rect = pygame.Rect(490, 144, 165, 36)
  draw_button(surface, start_rect, "START [ENTER]", small_font, (65, 155, 245) if start_rect.collidepoint(mouse_pos) else (42, 122, 210), (195, 240, 255), (255, 255, 255))
  draw_button(surface, fx_rect, f"{'FPS' if low_fx_mode else 'NORM'} [V]", small_font, (42, 58, 88) if fx_rect.collidepoint(mouse_pos) else (24, 34, 56), (140, 255, 175) if low_fx_mode else (130, 235, 255), (140, 255, 175) if low_fx_mode else (180, 235, 255))
  r_hot = reset_rect.collidepoint(mouse_pos) or confirm_reset
  draw_button(surface, reset_rect, "BIZTOS? [X]" if confirm_reset else "TÖRLÉS [X]", small_font, (165, 42, 56) if r_hot else (88, 28, 38), (255, 140, 140) if r_hot else (185, 70, 85), (255, 225, 230))
  draw_speedrun_panel(surface, board, font, small_font, 232)
  return start_rect, fx_rect, reset_rect


def get_lobby_items(meta, state):
  max_sw, cap = MAX_WAVES - 4, get_diff_cfg()["max_health_cap"]
  hp = min(cap, get_diff_cfg()["start_health"] + meta["bonus_max_hp"])
  costs = [
      25 + meta["bonus_damage"] * 20,
      35 + meta["bonus_max_hp"] * 25,
      25 + meta["dash_upgrades"] * 20,
      45 + meta["drone_count"] * 35,
      30 + (meta["drone_damage"] - 1) * 25,
      55 + meta["drone_weapon_idx"] * 45,
      30 + ((meta["start_wave"] - 1) // 5) * 20,
  ]
  unowned = [w for w in WEAPON_ORDER if w not in meta["owned_weapons"]]
  nxt_wep = WEAPONS[unowned[0]] if unowned else None
  cur_d, nxt_d = (
      DRONE_WEAPON_MODES[meta["drone_weapon_idx"]].upper(),
      DRONE_WEAPON_MODES[min(len(DRONE_WEAPON_MODES) - 1, meta["drone_weapon_idx"] + 1)].upper(),
  )

  def buy_wep():
    if nxt_wep and nxt_wep["id"] not in meta["owned_weapons"]:
      meta["owned_weapons"].append(nxt_wep["id"])
      meta["equipped_weapon"] = nxt_wep["id"]

  return [
      {"key": "1", "name": "DMG", "detail": f"{1 + meta['bonus_damage']} -> {2 + meta['bonus_damage']}", "accent": DAMAGE_POWERUP_COLOR, "cost": costs[0], "can_buy": lambda c=costs[0]: state["gold"] >= c, "buy": lambda: meta.__setitem__("bonus_damage", meta["bonus_damage"] + 1)},
      {"key": "2", "name": "Max HP", "detail": f"{hp}/{cap}" if hp >= cap else f"{hp} -> {hp + 1}", "accent": HEAL_POWERUP_COLOR, "cost": costs[1], "can_buy": lambda c=costs[1]: state["gold"] >= c and hp < cap, "buy": lambda: meta.__setitem__("bonus_max_hp", meta["bonus_max_hp"] + 1)},
      {"key": "3", "name": "Dash CD", "detail": "MAX" if meta["dash_upgrades"] >= 4 else f"Lv.{meta['dash_upgrades']}", "accent": SHIELD_POWERUP_COLOR, "cost": costs[2], "can_buy": lambda c=costs[2]: state["gold"] >= c and meta["dash_upgrades"] < 4, "buy": lambda: meta.__setitem__("dash_upgrades", meta["dash_upgrades"] + 1)},
      {"key": "4", "name": "Drón", "detail": f"{meta['drone_count']}/4", "accent": DRONE_COLOR, "cost": costs[3], "can_buy": lambda c=costs[3]: state["gold"] >= c and meta["drone_count"] < 4, "buy": lambda: meta.__setitem__("drone_count", meta["drone_count"] + 1)},
      {"key": "5", "name": "Drón DMG", "detail": f"{meta['drone_damage']} -> {meta['drone_damage'] + 1}", "accent": PIERCE_POWERUP_COLOR, "cost": costs[4], "can_buy": lambda c=costs[4]: state["gold"] >= c, "buy": lambda: meta.__setitem__("drone_damage", meta["drone_damage"] + 1)},
      {"key": "6", "name": "Drón mód", "detail": cur_d if meta["drone_weapon_idx"] >= len(DRONE_WEAPON_MODES) - 1 else f"{cur_d} -> {nxt_d}", "accent": EXPLOSIVE_POWERUP_COLOR, "cost": costs[5], "can_buy": lambda c=costs[5]: state["gold"] >= c and meta["drone_weapon_idx"] < len(DRONE_WEAPON_MODES) - 1, "buy": lambda: meta.__setitem__("drone_weapon_idx", min(len(DRONE_WEAPON_MODES) - 1, meta["drone_weapon_idx"] + 1))},
      {"key": "7", "name": "Start Wave", "detail": f"W{meta['start_wave']}", "accent": OVERCHARGE_POWERUP_COLOR, "cost": costs[6], "can_buy": lambda c=costs[6]: state["gold"] >= c and meta["start_wave"] < max_sw, "buy": lambda: meta.__setitem__("start_wave", min(max_sw, meta["start_wave"] + 5))},
      {"key": "8", "name": "Fegyver", "detail": nxt_wep["short"] if nxt_wep else WEAPONS[meta["equipped_weapon"]]["short"], "accent": DICE_BULLET_COLOR, "cost": nxt_wep["cost"] if nxt_wep else 0, "can_buy": lambda: bool(nxt_wep) and state["gold"] >= nxt_wep["cost"], "buy": buy_wep},
  ]


def lobby_btn_rects(box_rect, order, y_off, h):
  gap, total_w = 8, box_rect.width - 36
  bw = (total_w - gap * (len(order) - 1)) // len(order)
  return [(w, pygame.Rect(box_rect.x + 18 + i * (bw + gap), box_rect.y + y_off, bw, h)) for i, w in enumerate(order)]


def draw_lobby_overlay(surface, meta, state, big_font, font, small_font, mouse_pos):
  dim = pygame.Surface((BASE_WIDTH, BASE_HEIGHT), pygame.SRCALPHA)
  dim.fill((7, 11, 24, 228))
  surface.blit(dim, (0, 0))
  box = pygame.Rect(38, 12, BASE_WIDTH - 76, BASE_HEIGHT - 24)
  pygame.draw.rect(surface, (14, 20, 38), box, border_radius=12)
  pygame.draw.rect(surface, (215, 175, 55), box, 2, border_radius=12)
  draw_sci_fi_corners(surface, box, GOLD_COLOR, 16, 2)
  draw_centered(surface, "LOBBY", big_font, GOLD_COLOR, box.centerx, 35)
  draw_centered(surface, f"{state['gold']}G  •  RUN #{completed_runs + 1}  •  W{meta['highest_wave']}", small_font, (225, 235, 250), box.centerx, 61)

  items = get_lobby_items(meta, state)
  for idx, item in enumerate(items):
    r = pygame.Rect(box.x + 18, 76 + idx * 30, box.width - 36, 26)
    ok, hov = item["can_buy"](), r.collidepoint(mouse_pos)
    pygame.draw.rect(surface, (36, 46, 76) if (ok and hov) else ((26, 34, 58) if ok else (18, 22, 36)), r, border_radius=6)
    pygame.draw.rect(surface, item["accent"] if (ok and hov) else (GOLD_COLOR if ok else (68, 78, 102)), r, 2 if ok else 1, border_radius=6)
    pygame.draw.rect(surface, item["accent"], pygame.Rect(r.x + 6, r.y + 5, 4, r.height - 10), border_radius=2)
    surface.blit(small_font.render(f"[{item['key']}] {item['name']}", True, TEXT_COLOR), (r.x + 16, r.centery - 7))
    surface.blit(small_font.render(item["detail"], True, item["accent"]), (r.right - 180, r.centery - 7))
    rt = small_font.render(f"{item['cost']}G" if item["cost"] > 0 else "MAX", True, GOLD_COLOR if ok else (130, 138, 160))
    surface.blit(rt, (r.right - rt.get_width() - 12, r.centery - 7))

  owned, eq, levels = meta["owned_weapons"], meta["equipped_weapon"], meta["weapon_levels"]
  for w_id, r in lobby_btn_rects(box, WEAPON_ORDER, 324, 24):
    cfg = WEAPONS[w_id]
    is_own, is_eq, hov = w_id in owned, w_id == eq, r.collidepoint(mouse_pos)
    can_buy = (not is_own) and state["gold"] >= cfg["cost"]
    lbl = f"*{cfg['short']} L{levels[w_id]}" if is_eq else (f"{cfg['short']} L{levels[w_id]}" if is_own else f"{cfg['short']} {cfg['cost']}G")
    draw_button(surface, r, lbl, small_font, (38, 62, 92) if is_eq else ((32, 42, 68) if (is_own or can_buy) else (19, 23, 38)), cfg["color"] if is_eq else ((160, 210, 255) if (is_own or can_buy) and hov else (75, 88, 118)), cfg["color"] if (is_own or can_buy) else (140, 148, 170), 2 if is_eq else 1)

  for w_id, r in lobby_btn_rects(box, UPGRADEABLE_WEAPON_ORDER, 353, 25):
    cfg, lvl = WEAPONS[w_id], levels[w_id]
    cost = get_weapon_upgrade_cost(w_id, lvl)
    can_up, hov = (w_id in owned) and lvl < MAX_WEAPON_LEVEL and state["gold"] >= cost, r.collidepoint(mouse_pos)
    lbl = f"{cfg['short']} LOCK" if w_id not in owned else (f"{cfg['short']} MAX" if lvl >= MAX_WEAPON_LEVEL else f"+{cfg['short']} {cost}G")
    col = (115, 125, 145) if w_id not in owned else ((140, 255, 175) if lvl >= MAX_WEAPON_LEVEL else (GOLD_COLOR if can_up else (150, 158, 178)))
    draw_button(surface, r, lbl, small_font, (46, 40, 20) if (can_up and hov) else ((28, 34, 52) if can_up else (18, 22, 34)), GOLD_COLOR if can_up else (65, 75, 96), col, 2 if (can_up and hov) else 1)

  run_rect = pygame.Rect(BASE_WIDTH // 2 - 155, 396, 310, 34)
  draw_button(surface, run_rect, "ÚJ FUTÁS [R]", font, (62, 175, 115) if run_rect.collidepoint(mouse_pos) else (42, 138, 90), (180, 255, 210), (255, 255, 255))
  return run_rect


def main():
  global selected_difficulty, muted, completed_runs, low_fx_mode
  virtual_screen = pygame.Surface((BASE_WIDTH, BASE_HEIGHT))
  small_font = pygame.font.SysFont("consolas", 15, bold=True)
  font = pygame.font.SysFont("consolas", 18, bold=True)
  big_font = pygame.font.SysFont("consolas", 36, bold=True)

  meta = load_meta()
  completed_runs = meta["completed_runs"]
  confirm_reset = False

  def set_banner(text, color, timer):
    state["banner_text"], state["banner_color"], state["banner_timer"] = text, color, timer

  def trigger_shake(intensity=3, duration=6):
    state["shake_mag"] = max(state.get("shake_mag", 0), 1 if low_fx_mode else min(4, max(1, intensity)))
    state["shake_timer"] = max(state.get("shake_timer", 0), 2 if low_fx_mode else min(8, max(2, duration)))

  def toggle_fx():
    global low_fx_mode
    low_fx_mode = not low_fx_mode
    if low_fx_mode:
      state["shake_mag"], state["shake_timer"], state["particles"] = min(state.get("shake_mag", 0), 1), min(state.get("shake_timer", 0), 2), state["particles"][:20]
    play_sfx("powerup")
    set_banner("FX: FPS" if low_fx_mode else "FX: NORM", (140, 255, 175) if low_fx_mode else (140, 225, 255), 50)

  def create_game_state(in_menu=False, keep_gold=0):
    cfg = get_diff_cfg()
    start_hp = min(cfg["max_health_cap"], cfg["start_health"] + meta["bonus_max_hp"])
    start_w = max(1, min(MAX_WAVES, meta["start_wave"]))
    meta["highest_wave"] = max(meta["highest_wave"], start_w)
    write_json(META_FILE, meta)
    player = Player(BASE_WIDTH // 2, BASE_HEIGHT // 2, start_hp)
    player.damage, player.dash_cooldown_max = 1 + meta["bonus_damage"], max(23, 55 - meta["dash_upgrades"] * 8)
    drones = [Drone(i, meta["drone_count"], meta["drone_damage"], DRONE_WEAPON_MODES[meta["drone_weapon_idx"]]) for i in range(meta["drone_count"])]
    st = {
        "player": player, "drones": drones, "bullets": [], "enemy_bullets": [],
        "enemies": spawn_wave_enemies(start_w, (player.x, player.y)), "powerups": [], "particles": [], "popups": [],
        "wave": start_w, "gold": keep_gold, "shoot_cooldown": 0, "start_ticks": pygame.time.get_ticks(),
        "pause_start_ticks": 0, "elapsed_seconds": 0.0, "in_menu": in_menu, "in_lobby": False, "paused": False,
        "game_over": False, "won": False, "entering_name": False, "player_name": "Player",
        "shake_mag": 0, "shake_timer": 0, "banner_text": "", "banner_color": TEXT_COLOR, "banner_timer": 0,
        "leaderboard": load_speedrun_board(),
    }
    if not in_menu:
      mod = get_wave_modifier(start_w)
      maj = start_w in (10, 25, MAX_WAVES) or start_w % 5 == 0
      lbl = f"W{start_w} BOSS" if maj else f"W{start_w}"
      st["banner_text"] = f"{lbl} · {mod['label']}" if mod else lbl
      st["banner_color"] = mod["color"] if mod else (GOLD_COLOR if maj else (140, 225, 255))
      st["banner_timer"] = 75 if (maj or mod) else 50
    return st

  def finalize_run(won):
    global completed_runs
    if state["game_over"]:
      return
    state.update({"game_over": True, "in_lobby": False, "won": won})
    completed_runs += 1
    meta["completed_runs"] = completed_runs
    if won:
      if state["elapsed_seconds"] <= FAST_WIN_THRESHOLD_SECONDS:
        state["gold"] += FAST_WIN_BONUS_GOLD
        meta["total_gold"] += FAST_WIN_BONUS_GOLD
        meta["bonus_damage"] += FAST_WIN_BONUS_DAMAGE
      play_sfx("win")
      state.update({"entering_name": True, "player_name": ""})
    else:
      trigger_shake(4, 8)
    write_json(META_FILE, meta)

  def handle_enemy_death(target):
    if target in state["enemies"]:
      state["enemies"].remove(target)
    meta["total_kills"] += 1
    play_sfx("kill")
    if target.is_boss:
      trigger_shake(4, 7)
    spawn_explosion(state["particles"], target.x, target.y, target.color, 24 if target.is_boss else 12)
    mod = get_wave_modifier(state["wave"])
    gained = max(1, int(round((18 if target.is_boss else 2) * get_diff_cfg()["gold_mult"] * (mod["gold_mult"] if mod else 1.0))))
    state["gold"] += gained
    meta["total_gold"] += gained
    write_json(META_FILE, meta)
    if random.random() < (0.85 if target.is_boss else 0.16) * get_diff_cfg()["powerup_chance_mult"]:
      state["powerups"].append(PowerUp(target.x, target.y))

  def damage_player(dmg):
    player = state["player"]
    if player.shield:
      player.shield, player.invulnerable_timer = False, 45
      trigger_shake(2, 4)
      play_sfx("hit")
      return
    player.health -= dmg
    player.invulnerable_timer = 60
    trigger_shake(4, 7)
    play_sfx("hurt")
    spawn_explosion(state["particles"], player.x, player.y, PLAYER_COLOR, 15)
    if player.health <= 0:
      finalize_run(False)

  def lobby_buy_item(idx):
    items = get_lobby_items(meta, state)
    if 0 <= idx < len(items) and items[idx]["can_buy"]():
      state["gold"] -= items[idx]["cost"]
      items[idx]["buy"]()
      write_json(META_FILE, meta)
      play_sfx("buy")
    else:
      play_sfx("error")

  def lobby_weapon_click(w_id):
    cfg = WEAPONS[w_id]
    if w_id in meta["owned_weapons"]:
      meta["equipped_weapon"] = w_id
      write_json(META_FILE, meta)
      play_sfx("powerup")
    elif state["gold"] >= cfg["cost"]:
      state["gold"] -= cfg["cost"]
      meta["owned_weapons"].append(w_id)
      meta["equipped_weapon"] = w_id
      write_json(META_FILE, meta)
      play_sfx("buy")
    else:
      play_sfx("error")

  def lobby_upgrade_click(w_id):
    lvl = meta["weapon_levels"][w_id]
    cost = get_weapon_upgrade_cost(w_id, lvl)
    if w_id in meta["owned_weapons"] and lvl < MAX_WEAPON_LEVEL and state["gold"] >= cost:
      state["gold"] -= cost
      meta["weapon_levels"][w_id] = lvl + 1
      write_json(META_FILE, meta)
      play_sfx("buy")
    else:
      play_sfx("error")

  state = create_game_state(in_menu=True)
  start_rect = fx_rect = reset_rect = lobby_btn_rect = run_rect = pygame.Rect(0, 0, 0, 0)
  lobby_box = pygame.Rect(38, 12, BASE_WIDTH - 76, BASE_HEIGHT - 24)
  weapon_hud_rect = pygame.Rect(12, 34, 150, 22)

  while True:
    clock.tick(60)
    player, mouse_pos = state["player"], get_scaled_mouse_pos()
    if not state["in_menu"] and not state["game_over"] and not state["paused"]:
      state["elapsed_seconds"] = (pygame.time.get_ticks() - state["start_ticks"]) / 1000.0

    shake_x = shake_y = 0
    if state.get("shake_timer", 0) > 0:
      state["shake_timer"] -= 1
      mag = state["shake_mag"]
      shake_x, shake_y = random.randint(-mag, mag), random.randint(-mag, mag)
      if state["shake_timer"] == 0:
        state["shake_mag"] = 0

    for event in pygame.event.get():
      if event.type == pygame.QUIT:
        pygame.quit()
        sys.exit()
      if event.type == pygame.KEYDOWN:
        if state.get("entering_name"):
          if event.key == pygame.K_RETURN:
            state["leaderboard"] = save_speedrun_result(state["player_name"], state["wave"], round(state["elapsed_seconds"], 2), True, selected_difficulty)
            state["entering_name"] = False
          elif event.key == pygame.K_BACKSPACE:
            state["player_name"] = state["player_name"][:-1]
          elif event.unicode and event.unicode.isprintable() and len(state["player_name"]) < 14:
            state["player_name"] += event.unicode
          continue
        if event.key == pygame.K_F11:
          toggle_fullscreen()
        elif event.key == pygame.K_n:
          muted = not muted
        elif event.key == pygame.K_v and not state["paused"]:
          toggle_fx()
        elif event.key == pygame.K_q and not state["paused"]:
          cycle_equipped_weapon(meta)
          play_sfx("powerup")
        elif event.key == pygame.K_x and not state["paused"] and state["in_menu"]:
          if not confirm_reset:
            confirm_reset = True
            play_sfx("error")
          else:
            write_json(META_BACKUP_FILE, meta)
            meta, completed_runs, confirm_reset = default_meta(), 0, False
            write_json(META_FILE, meta)
            write_json(HIGHSCORE_FILE, {"speedruns": []})
            play_sfx("buy")
            state = create_game_state(in_menu=True)
            set_banner("RESET", (120, 255, 160), 60)
        elif state["in_lobby"]:
          if event.key == pygame.K_ESCAPE:
            state["in_lobby"] = False
          elif event.key in (pygame.K_r, pygame.K_RETURN):
            state = create_game_state(keep_gold=state["gold"])
          elif pygame.K_1 <= event.key <= pygame.K_8:
            lobby_buy_item(event.key - pygame.K_1)
        elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3) and (state["in_menu"] or (state["game_over"] and not state["won"])):
          selected_difficulty = DIFFICULTY_ORDER[event.key - pygame.K_1]
          if state["game_over"] and not state["won"]:
            state = create_game_state(keep_gold=state["gold"])
        elif state["in_menu"]:
          if event.key in (pygame.K_RETURN, pygame.K_SPACE):
            confirm_reset, state = False, create_game_state()
          elif event.key == pygame.K_ESCAPE:
            pygame.quit()
            sys.exit()
        elif state["game_over"]:
          if not state["won"] and event.key == pygame.K_l:
            state["in_lobby"] = True
          elif event.key in (pygame.K_r, pygame.K_RETURN):
            state = create_game_state(keep_gold=state["gold"] if not state["won"] else 0)
          elif event.key == pygame.K_m:
            state = create_game_state(in_menu=True, keep_gold=state["gold"] if not state["won"] else 0)
          elif event.key == pygame.K_ESCAPE:
            pygame.quit()
            sys.exit()
        else:
          if event.key == pygame.K_ESCAPE:
            if not state["paused"]:
              state["paused"], state["pause_start_ticks"] = True, pygame.time.get_ticks()
            else:
              state["start_ticks"] += pygame.time.get_ticks() - state["pause_start_ticks"]
              state["paused"] = False
          elif event.key == pygame.K_q and state["paused"]:
            pygame.quit()
            sys.exit()
          elif event.key == pygame.K_m and state["paused"]:
            state = create_game_state(in_menu=True)
          elif event.key == pygame.K_SPACE and not state["paused"] and player.try_dash(pygame.key.get_pressed()):
            play_sfx("dash")
      elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and not state.get("entering_name"):
        mx, my = mouse_pos
        if state["in_lobby"]:
          if any(pygame.Rect(lobby_box.x + 18, 76 + i * 30, lobby_box.width - 36, 26).collidepoint(mx, my) and (lobby_buy_item(i) or True) for i in range(8)):
            continue
          if any(r.collidepoint(mx, my) and (lobby_weapon_click(w) or True) for w, r in lobby_btn_rects(lobby_box, WEAPON_ORDER, 324, 24)):
            continue
          if any(r.collidepoint(mx, my) and (lobby_upgrade_click(w) or True) for w, r in lobby_btn_rects(lobby_box, UPGRADEABLE_WEAPON_ORDER, 353, 25)):
            continue
          if run_rect.collidepoint(mx, my):
            state = create_game_state(keep_gold=state["gold"])
        elif state["in_menu"]:
          for i, k in enumerate(DIFFICULTY_ORDER):
            if pygame.Rect(165 + i * 165, 104, 145, 30).collidepoint(mx, my):
              selected_difficulty, confirm_reset = k, False
          if start_rect.collidepoint(mx, my):
            confirm_reset, state = False, create_game_state()
          elif fx_rect.collidepoint(mx, my):
            confirm_reset = False
            toggle_fx()
          elif reset_rect.collidepoint(mx, my):
            if not confirm_reset:
              confirm_reset = True
              play_sfx("error")
            else:
              write_json(META_BACKUP_FILE, meta)
              meta, completed_runs, confirm_reset = default_meta(), 0, False
              write_json(META_FILE, meta)
              write_json(HIGHSCORE_FILE, {"speedruns": []})
              play_sfx("buy")
              state = create_game_state(in_menu=True)
              set_banner("RESET", (120, 255, 160), 60)
          else:
            confirm_reset = False
        elif state["game_over"]:
          if not state["won"] and lobby_btn_rect.collidepoint(mx, my):
            state["in_lobby"] = True
          else:
            state = create_game_state(keep_gold=state["gold"] if not state["won"] else 0)
        elif not state["paused"] and weapon_hud_rect.collidepoint(mx, my):
          cycle_equipped_weapon(meta)
          play_sfx("powerup")

    if not (state["in_menu"] or state["in_lobby"] or state["game_over"] or state["paused"]):
      keys = pygame.key.get_pressed()
      if state.get("banner_timer", 0) > 0:
        state["banner_timer"] -= 1
      player.update_powerups()
      player.move(keys)
      player.update_angle(mouse_pos)
      for d in state["drones"]:
        d.total_drones = len(state["drones"])
        d.update(player, state["enemies"], state["bullets"])
      if state["shoot_cooldown"] > 0:
        state["shoot_cooldown"] -= 1
      if pygame.mouse.get_pressed()[0] and state["shoot_cooldown"] == 0:
        cfg = WEAPONS[meta["equipped_weapon"]]
        lvl = meta["weapon_levels"][cfg["id"]]
        mult, cd_red = get_weapon_level_mult(lvl), get_weapon_cooldown_reduction(lvl)
        angles = [player.angle - 0.18, player.angle, player.angle + 0.18] if player.spread_timer > 0 else [player.angle]
        for ang in angles:
          roll = random.randint(1, 6) if cfg["id"] == "dice" else None
          if roll:
            player.last_dice_roll = roll
          dmg = max(1, int(round(player.damage * (roll if roll else cfg["dmg_mult"]) * mult)))
          state["bullets"].append(Bullet(player.x + math.cos(ang) * (player.radius + 8), player.y + math.sin(ang) * (player.radius + 8), ang, dmg, player.weapon_mode, cfg["id"], roll))
        state["shoot_cooldown"] = max(3, (cfg["rapid_cooldown"] if player.rapid_timer > 0 else cfg["cooldown"]) - cd_red)
        play_sfx({"dice": "shoot_dice", "plasma": "shoot_plasma", "rail": "shoot_rail"}.get(cfg["id"], "shoot"))

      state["bullets"] = [b for b in state["bullets"] if not b.update(state["particles"])]
      for pu in state["powerups"][:]:
        pu.update(player)
        if math.hypot(player.x - pu.x, player.y - pu.y) <= player.radius + pu.radius:
          prev_g = state["gold"]
          state["gold"] = apply_powerup(player, pu.type, state["gold"], state["enemies"], state["particles"], state["popups"], trigger_shake)
          meta["total_gold"] += max(0, state["gold"] - prev_g)
          write_json(META_FILE, meta)
          spawn_explosion(state["particles"], pu.x, pu.y, pu.color, 10)
          state["powerups"].remove(pu)

      for e in [x for x in state["enemies"] if x.health <= 0]:
        handle_enemy_death(e)

      time_stopped = player.time_stop_timer > 0
      mod = get_wave_modifier(state["wave"])
      mod_spd = mod["speed_mult"] if mod else 1.0
      for enemy in state["enemies"][:]:
        if enemy not in state["enemies"]:
          continue
        enemy.update(player.x, player.y, state["wave"], time_stopped, state["enemy_bullets"], mod_spd)
        if getattr(enemy, "spawn_warning", 0) > 0:
          continue
        for b in state["bullets"][:]:
          if id(enemy) in b.hit_enemies or math.hypot(enemy.x - b.x, enemy.y - b.y) > enemy.radius + b.radius:
            continue
          b.hit_enemies.add(id(enemy))
          enemy.health -= b.damage
          enemy.trigger_hit_flash(4)
          pop_col = (255, 225, 70) if (b.weapon_id == "dice" and b.dice_roll == 6) else ((180, 240, 255) if b.weapon_id == "dice" else ((255, 150, 225) if b.damage > 1 else (255, 245, 160)))
          pop_lbl = "6!" if (b.weapon_id == "dice" and b.dice_roll == 6) else (f"[{b.dice_roll}]" if b.weapon_id == "dice" else None)
          state["popups"].append(DamagePopup(enemy.x, enemy.y, b.damage, pop_col, pop_lbl))
          play_sfx("hit")
          if b.explosion_radius > 0:
            play_sfx("boom")
            trigger_shake(3, 5)
            spawn_explosion(state["particles"], b.x, b.y, EXPLOSIVE_BULLET_COLOR, 16)
            splash = max(1, b.damage // 2)
            for other in state["enemies"]:
              if other is not enemy and getattr(other, "spawn_warning", 0) <= 0 and id(other) not in b.hit_enemies and math.hypot(other.x - b.x, other.y - b.y) <= b.explosion_radius:
                b.hit_enemies.add(id(other))
                other.health -= splash
                other.trigger_hit_flash(4)
                state["popups"].append(DamagePopup(other.x, other.y, splash, EXPLOSIVE_BULLET_COLOR))
          b.pierce_left -= 1
          if b.pierce_left <= 0 and b in state["bullets"]:
            state["bullets"].remove(b)
        for dead in [x for x in state["enemies"] if x.health <= 0]:
          handle_enemy_death(dead)
          if dead is enemy:
            enemy = None
            break
        if enemy and enemy in state["enemies"] and not time_stopped and player.invulnerable_timer == 0 and math.hypot(enemy.x - player.x, enemy.y - player.y) <= enemy.radius + player.radius:
          damage_player(1)
          if state["game_over"]:
            break

      for eb in state["enemy_bullets"][:]:
        if eb.update(time_stopped):
          state["enemy_bullets"].remove(eb)
        elif not time_stopped and player.invulnerable_timer == 0 and math.hypot(eb.x - player.x, eb.y - player.y) <= eb.radius + player.radius:
          state["enemy_bullets"].remove(eb)
          damage_player(eb.damage)
          if state["game_over"]:
            break

      state["particles"] = [p for p in state["particles"] if (p.update(), p.life > 0)[1]]
      state["popups"] = [p for p in state["popups"] if (p.update(), p.life > 0)[1]]

      if not state["enemies"] and not state["game_over"]:
        cleared = state["wave"]
        if cleared >= MAX_WAVES:
          finalize_run(True)
        else:
          bonus_g, healed = 0, False
          if cleared % 10 == 0:
            bonus_g = max(8, int(round(20 * get_diff_cfg()["gold_mult"])))
            state["gold"] += bonus_g
            meta["total_gold"] += bonus_g
            if player.health < player.max_health:
              player.health, healed = player.health + 1, True
            play_sfx("powerup")
          state["wave"] = cleared + 1
          meta["highest_wave"] = max(meta["highest_wave"], state["wave"])
          write_json(META_FILE, meta)
          state["enemy_bullets"].clear()
          state["enemies"] = spawn_wave_enemies(state["wave"], (player.x, player.y))
          mod = get_wave_modifier(state["wave"])
          maj = state["wave"] in (10, 25, MAX_WAVES) or state["wave"] % 5 == 0
          msg = f"W{state['wave']} BOSS" if maj else f"W{state['wave']}"
          col = mod["color"] if mod else (HALFWAY_BOSS_COLOR if state["wave"] == 25 else (BOSS_COLOR if maj else (140, 225, 255)))
          if mod:
            msg = f"{msg} · {mod['label']}"
          if bonus_g:
            msg, col = f"{msg} +{bonus_g}G{' +1HP' if healed else ''}", GOLD_COLOR
          set_banner(msg, col, 85 if (bonus_g or mod or state["wave"] % 5 == 0) else 55)

    virtual_screen.blit(TEXTURES["arena"], (0, 0))
    if state["in_menu"]:
      start_rect, fx_rect, reset_rect = draw_start_menu(virtual_screen, state["leaderboard"], meta, big_font, font, small_font, mouse_pos, confirm_reset)
      if state.get("banner_timer", 0) > 0:
        state["banner_timer"] -= 1
        draw_centered(virtual_screen, state["banner_text"], small_font, state["banner_color"], BASE_WIDTH // 2, 214)
    else:
      for grp in ("powerups", "enemies", "enemy_bullets", "bullets", "drones"):
        for obj in state[grp]:
          obj.draw(virtual_screen)
      player.draw(virtual_screen)
      for p in state["particles"]:
        p.draw(virtual_screen)
      for p in state["popups"]:
        p.draw(virtual_screen, small_font)
      if player.time_stop_timer > 0:
        ov = pygame.Surface((BASE_WIDTH, BASE_HEIGHT), pygame.SRCALPHA)
        ov.fill((95, 45, 200, 42))
        virtual_screen.blit(ov, (0, 0))
        draw_centered(virtual_screen, f"{player.time_stop_timer / 60:.1f}s", font, (220, 195, 255), BASE_WIDTH // 2, 51)
      if state.get("banner_timer", 0) > 0 and not state["game_over"]:
        draw_centered(virtual_screen, state["banner_text"], font, state["banner_color"], BASE_WIDTH // 2, 83)
      virtual_screen.blit(font.render(f"HP {player.health}/{player.max_health} · DMG {player.damage} · W{state['wave']}/{MAX_WAVES}", True, TEXT_COLOR), (12, 10))
      hr = font.render(f"{state['gold']}G · {format_time(state['elapsed_seconds'])}", True, GOLD_COLOR)
      virtual_screen.blit(hr, (BASE_WIDTH - hr.get_width() - 12, 10))
      cfg = WEAPONS[meta["equipped_weapon"]]
      dice_s = f" {player.last_dice_roll}" if cfg["id"] == "dice" and player.last_dice_roll else ""
      wt = small_font.render(f"[Q] {cfg['name']} Lv.{meta['weapon_levels'][cfg['id']]}{dice_s}", True, cfg["color"])
      weapon_hud_rect = pygame.Rect(10, 34, wt.get_width() + 8, 20)
      virtual_screen.blit(wt, (12, 35))

      if state["paused"] and not state["game_over"]:
        dim = pygame.Surface((BASE_WIDTH, BASE_HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 165))
        virtual_screen.blit(dim, (0, 0))
        draw_centered(virtual_screen, "PAUSED", big_font, (255, 225, 90), BASE_WIDTH // 2, 248)
        draw_centered(virtual_screen, "[ESC]  [M]  [Q]", font, TEXT_COLOR, BASE_WIDTH // 2, 289)

      if state["game_over"]:
        dim = pygame.Surface((BASE_WIDTH, BASE_HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 180))
        virtual_screen.blit(dim, (0, 0))
        draw_centered(virtual_screen, "WIN" if state["won"] else "GAME OVER", big_font, (120, 255, 160) if state["won"] else (255, 90, 90), BASE_WIDTH // 2, 64)
        draw_centered(virtual_screen, f"{state['gold']}G · {format_time(state['elapsed_seconds'])} · [R]", font, TEXT_COLOR, BASE_WIDTH // 2, 97)
        if state.get("entering_name"):
          box = pygame.Rect(BASE_WIDTH // 2 - 190, 146, 380, 74)
          pygame.draw.rect(virtual_screen, (18, 26, 48), box, border_radius=8)
          pygame.draw.rect(virtual_screen, (120, 255, 160), box, 2, border_radius=8)
          draw_centered(virtual_screen, (state["player_name"] or "_") + ("_" if (pygame.time.get_ticks() // 400) % 2 == 0 else ""), font, GOLD_COLOR, box.centerx, box.centery)
          panel_top = box.bottom + 14
        elif not state["won"]:
          lobby_btn_rect = pygame.Rect(BASE_WIDTH // 2 - 110, 134, 220, 34)
          draw_button(virtual_screen, lobby_btn_rect, "LOBBY [L]", small_font, (75, 58, 16) if lobby_btn_rect.collidepoint(mouse_pos) else (52, 40, 12), GOLD_COLOR, GOLD_COLOR)
          panel_top = 186
        else:
          panel_top = 156
        draw_speedrun_panel(virtual_screen, state["leaderboard"], font, small_font, panel_top)
        if state["in_lobby"] and not state["won"]:
          run_rect = draw_lobby_overlay(virtual_screen, meta, state, big_font, font, small_font, mouse_pos)

    present_frame(virtual_screen, shake_x, shake_y)


if __name__ == "__main__":
  main()