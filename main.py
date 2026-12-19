import asyncio  # WEB: needed for pygbag (browser version)
import os
os.environ["SDL_HINT_ENABLE_SCREEN_KEYBOARD"] = "0"
os.environ["SDL_ENABLE_SCREEN_KEYBOARD"] = "0"

import json
import random
import sys
import traceback
import pygame

GAME_W, GAME_H = 480, 800
FPS = 120

ROAD_SCALE_M_PER_PX = 0.08
KMH_TO_MPS = 1000.0 / 3600.0
KMH_TO_PX_PER_SEC = KMH_TO_MPS / ROAD_SCALE_M_PER_PX

START_SPEED_KMH = 60.0
MAX_SPEED_KMH = 2200000.0
SPEED_GAIN_PER_CAR_KMH = 10.0

CAR_W, CAR_H = 62, 96
MARGIN = 18

SLIDER_MARGIN_X = 28
SLIDER_TRACK_H = 18
SLIDER_KNOB_W = 86
SLIDER_KNOB_H = 54
SLIDER_CENTER_Y = GAME_H - 84
SLIDER_MIN_X = SLIDER_MARGIN_X + SLIDER_KNOB_W // 2
SLIDER_MAX_X = GAME_W - SLIDER_MARGIN_X - SLIDER_KNOB_W // 2
SLIDER_ZONE_TOP = SLIDER_CENTER_Y - 58

BG_COLOR = (18, 22, 33)
ROAD_LINE_COLOR = (40, 50, 76)
SHOULDER_COLOR = (24, 30, 44)

MCLAREN_PAPAYA = (255, 118, 18)
MCLAREN_PAPAYA_DARK = (176, 62, 6)
MCLAREN_PAPAYA_HI = (255, 186, 92)
MCLAREN_CARBON = (20, 22, 28)
MCLAREN_GLASS = (22, 30, 44)
MCLAREN_GLASS_REFLECT = (155, 200, 235)
MCLAREN_LED_FRONT = (245, 250, 255)
MCLAREN_LED_TAIL = (255, 34, 46)

ACCENT_ORANGE = (255, 132, 32)
ACCENT_ORANGE_DARK = (165, 58, 8)
TAILLIGHT_RED = (225, 36, 48)

NITRO_OUTER = (255, 86, 16)
NITRO_MID = (255, 198, 42)
NITRO_CORE = (175, 245, 255)

STREET_CAR_THEMES = [
    ((235, 240, 248), (155, 164, 180), (255, 255, 255), (34, 42, 56), (110, 145, 175)),
    ((58, 128, 232), (30, 74, 152), (125, 182, 255), (22, 34, 54), (105, 150, 195)),
    ((242, 168, 38), (168, 105, 16), (255, 212, 110), (46, 34, 20), (130, 140, 155)),
    ((72, 186, 128), (38, 122, 80), (140, 232, 184), (22, 44, 34), (110, 155, 165)),
    ((155, 104, 242), (96, 54, 168), (205, 168, 255), (36, 26, 56), (125, 130, 175)),
]

SLIDER_BG = (28, 35, 52)
SLIDER_TRACK = (52, 65, 94)
SLIDER_KNOB = (245, 108, 16)
SLIDER_KNOB_ACTIVE = (255, 152, 56)
TEXT_COLOR = (240, 244, 248)
MUTED_COLOR = (148, 163, 184)
BTN_COLOR = (45, 55, 78)
BTN_HOVER = (65, 80, 112)


def get_save_path():
    try:
        base_dir = os.path.dirname(os.path.abspath(__file__))
    except Exception:
        base_dir = os.getcwd()
    return os.path.join(base_dir, "f40_nitro_highscore.json")


def load_records():
    path = get_save_path()
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        best_score = max(0, int(data.get("best_score", 0)))
        top_speed_kmh = max(START_SPEED_KMH, float(data.get("top_speed_kmh", START_SPEED_KMH)))
        return best_score, top_speed_kmh
    except Exception:
        return 0, START_SPEED_KMH


def save_records(best_score, top_speed_kmh):
    path = get_save_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "best_score": int(best_score),
                    "top_speed_kmh": float(top_speed_kmh),
                },
                f,
            )
    except Exception:
        pass


def kmh_to_px_per_sec(speed_kmh):
    return speed_kmh * KMH_TO_PX_PER_SEC


def make_font(size):
    try:
        return pygame.font.Font(None, size)
    except Exception:
        return pygame.font.SysFont(None, size)


def draw_wheel(surface, x, y, w, h, arch_color):
    arch = pygame.Rect(x - 2, y - 2, w + 4, h + 4)
    pygame.draw.rect(surface, arch_color, arch, border_radius=4)
    tire = pygame.Rect(x, y, w, h)
    pygame.draw.rect(surface, (12, 14, 19), tire, border_radius=3)
    pygame.draw.line(surface, (58, 64, 78), (x + 2, y + 3), (x + 2, y + h - 3), 1)


def build_mclaren_surface(w, h):
    pad_x, pad_y = 10, 10
    surf = pygame.Surface((w + pad_x * 2, h + pad_y * 2), pygame.SRCALPHA)
    ox, oy = pad_x, pad_y

    pygame.draw.rect(surf, (0, 0, 0, 135), (ox + 2, oy + 6, w - 4, h - 2), border_radius=18)

    ww, wh = 8, 21
    for wx, wy in (
        (ox - 2, oy + 14),
        (ox + w - ww + 2, oy + 14),
        (ox - 2, oy + h - wh - 12),
        (ox + w - ww + 2, oy + h - wh - 12),
    ):
        pygame.draw.rect(surf, (10, 12, 16), (wx, wy, ww, wh), border_radius=3)
        pygame.draw.line(surf, (78, 86, 102), (wx + ww // 2, wy + 3), (wx + ww // 2, wy + wh - 3), 1)

    body_outer = [
        (ox + 16, oy + 2),
        (ox + w - 16, oy + 2),
        (ox + w - 4, oy + 12),
        (ox + w + 1, oy + 28),
        (ox + w - 2, oy + 48),
        (ox + w + 2, oy + h - 24),
        (ox + w - 3, oy + h - 4),
        (ox + 3, oy + h - 4),
        (ox - 2, oy + h - 24),
        (ox + 2, oy + 48),
        (ox - 1, oy + 28),
        (ox + 4, oy + 12),
    ]
    pygame.draw.polygon(surf, MCLAREN_PAPAYA_DARK, body_outer)

    body_mid = [
        (ox + 17, oy + 4),
        (ox + w - 17, oy + 4),
        (ox + w - 7, oy + 14),
        (ox + w - 3, oy + 29),
        (ox + w - 6, oy + 48),
        (ox + w - 3, oy + h - 24),
        (ox + w - 6, oy + h - 6),
        (ox + 6, oy + h - 6),
        (ox + 3, oy + h - 24),
        (ox + 6, oy + 48),
        (ox + 3, oy + 29),
        (ox + 7, oy + 14),
    ]
    pygame.draw.polygon(surf, MCLAREN_PAPAYA, body_mid)

    # Carbon-fiber front splitter & aero dive planes
    pygame.draw.polygon(
        surf,
        MCLAREN_CARBON,
        [(ox + 13, oy), (ox + w - 13, oy), (ox + w - 7, oy + 6), (ox + 7, oy + 6)],
    )
    pygame.draw.line(surf, MCLAREN_PAPAYA_HI, (ox + 14, oy + 1), (ox + w - 14, oy + 1), 1)

    # Sculpted hood nostrils & center ridge
    pygame.draw.polygon(surf, MCLAREN_CARBON, [(ox + 14, oy + 12), (ox + 22, oy + 9), (ox + 20, oy + 19), (ox + 13, oy + 18)])
    pygame.draw.polygon(surf, MCLAREN_CARBON, [(ox + w - 14, oy + 12), (ox + w - 22, oy + 9), (ox + w - 20, oy + 19), (ox + w - 13, oy + 18)])
    pygame.draw.line(surf, MCLAREN_PAPAYA_HI, (ox + w // 2, oy + 7), (ox + w // 2, oy + 26), 2)

    # Signature McLaren boomerang LED headlights
    pygame.draw.lines(surf, MCLAREN_LED_FRONT, False, [(ox + 6, oy + 15), (ox + 10, oy + 9), (ox + 19, oy + 7)], 2)
    pygame.draw.lines(surf, MCLAREN_LED_FRONT, False, [(ox + w - 6, oy + 15), (ox + w - 10, oy + 9), (ox + w - 19, oy + 7)], 2)

    # Deep sculpted carbon dihedral door air channels
    left_channel = [(ox + 4, oy + 33), (ox + 10, oy + 38), (ox + 10, oy + 58), (ox + 4, oy + 63)]
    right_channel = [(ox + w - 4, oy + 33), (ox + w - 10, oy + 38), (ox + w - 10, oy + 58), (ox + w - 4, oy + 63)]
    pygame.draw.polygon(surf, (48, 52, 64), left_channel)
    pygame.draw.polygon(surf, (48, 52, 64), right_channel)

    # Teardrop cockpit canopy
    canopy_frame = [
        (ox + 13, oy + 27),
        (ox + w - 13, oy + 27),
        (ox + w - 10, oy + 45),
        (ox + w - 14, oy + 63),
        (ox + 14, oy + 63),
        (ox + 10, oy + 45),
    ]
    pygame.draw.polygon(surf, MCLAREN_CARBON, canopy_frame)

    windshield = [
        (ox + 15, oy + 29),
        (ox + w - 15, oy + 29),
        (ox + w - 13, oy + 43),
        (ox + 13, oy + 43),
    ]
    pygame.draw.polygon(surf, MCLAREN_GLASS, windshield)
    pygame.draw.line(surf, MCLAREN_GLASS_REFLECT, (ox + 17, oy + 32), (ox + 26, oy + 41), 2)

    # Roof snorkel intake & carbon roof spine
    pygame.draw.rect(surf, MCLAREN_CARBON, (ox + w // 2 - 4, oy + 42, 8, 18), border_radius=3)
    pygame.draw.line(surf, MCLAREN_PAPAYA_HI, (ox + w // 2, oy + 44), (ox + w // 2, oy + 58), 1)

    # Mid-engine louvered glass & carbon deck
    engine_bay = pygame.Rect(ox + 15, oy + 63, w - 30, 17)
    pygame.draw.rect(surf, MCLAREN_CARBON, engine_bay, border_radius=4)
    for ly in range(oy + 66, oy + 78, 3):
        pygame.draw.line(surf, (58, 66, 82), (ox + 17, ly), (ox + w - 17, ly), 1)

    # Rear diffuser & signature McLaren wave LED taillights
    pygame.draw.rect(surf, MCLAREN_CARBON, (ox + 6, oy + h - 10, w - 12, 7), border_radius=2)
    pygame.draw.line(surf, MCLAREN_LED_TAIL, (ox + 7, oy + h - 7), (ox + 22, oy + h - 7), 2)
    pygame.draw.line(surf, MCLAREN_LED_TAIL, (ox + w - 22, oy + h - 7), (ox + w - 7, oy + h - 7), 2)

    # Swan-neck active carbon-fiber rear wing with papaya endplates
    pygame.draw.rect(surf, MCLAREN_CARBON, (ox + 16, oy + h - 17, 4, 8))
    pygame.draw.rect(surf, MCLAREN_CARBON, (ox + w - 20, oy + h - 17, 4, 8))
    wing = pygame.Rect(ox + 2, oy + h - 19, w - 4, 6)
    pygame.draw.rect(surf, MCLAREN_CARBON, wing, border_radius=2)
    pygame.draw.line(surf, MCLAREN_PAPAYA_HI, (ox + 5, oy + h - 18), (ox + w - 5, oy + h - 18), 1)
    pygame.draw.rect(surf, MCLAREN_PAPAYA, (ox, oy + h - 21, 4, 10), border_radius=1)
    pygame.draw.rect(surf, MCLAREN_PAPAYA, (ox + w - 4, oy + h - 21, 4, 10), border_radius=1)

    pygame.draw.polygon(surf, MCLAREN_PAPAYA_HI, body_outer, width=1)
    return surf, pad_x, pad_y


def build_street_car_surface(w, h, theme):
    body_col, dark_col, hi_col, cabin_col, glass_col = theme
    pad_x, pad_y = 7, 6
    surf = pygame.Surface((w + pad_x * 2, h + pad_y * 2), pygame.SRCALPHA)
    ox, oy = pad_x, pad_y

    pygame.draw.rect(surf, (0, 0, 0, 95), (ox + 2, oy + 4, w - 4, h - 2), border_radius=13)

    ww, wh = 7, 17
    draw_wheel(surf, ox - 2, oy + 12, ww, wh, dark_col)
    draw_wheel(surf, ox + w - ww + 2, oy + 12, ww, wh, dark_col)
    draw_wheel(surf, ox - 2, oy + h - wh - 12, ww, wh, dark_col)
    draw_wheel(surf, ox + w - ww + 2, oy + h - wh - 12, ww, wh, dark_col)

    body_rect = pygame.Rect(ox, oy, w, h)
    pygame.draw.rect(surf, body_col, body_rect, border_radius=13)
    pygame.draw.rect(surf, dark_col, (ox + 1, oy + 10, 5, h - 20), border_radius=3)
    pygame.draw.rect(surf, dark_col, (ox + w - 6, oy + 10, 5, h - 20), border_radius=3)
    pygame.draw.line(surf, hi_col, (ox + 10, oy + 2), (ox + w - 10, oy + 2), 2)

    pygame.draw.rect(surf, (26, 30, 40), (ox + 13, oy + 2, w - 26, 4), border_radius=2)
    for hx in (ox + 6, ox + w - 14):
        pygame.draw.rect(surf, (245, 245, 220), (hx, oy + 5, 8, 4), border_radius=2)

    cabin_outer = pygame.Rect(ox + 8, oy + 20, w - 16, h - 38)
    pygame.draw.rect(surf, cabin_col, cabin_outer, border_radius=8)

    front_glass = pygame.Rect(ox + 10, oy + 22, w - 20, 12)
    pygame.draw.rect(surf, glass_col, front_glass, border_radius=4)
    pygame.draw.line(surf, hi_col, (ox + 12, oy + 24), (ox + 20, oy + 31), 2)

    roof = pygame.Rect(ox + 10, oy + 35, w - 20, h - 68)
    pygame.draw.rect(surf, body_col, roof, border_radius=6)
    pygame.draw.rect(surf, dark_col, roof, width=1, border_radius=6)

    rear_glass = pygame.Rect(ox + 10, oy + h - 31, w - 20, 11)
    pygame.draw.rect(surf, glass_col, rear_glass, border_radius=4)

    pygame.draw.line(surf, dark_col, (ox + 8, oy + h - 13), (ox + w - 8, oy + h - 13), 2)
    for tx in (ox + 6, ox + w - 15):
        pygame.draw.rect(surf, TAILLIGHT_RED, (tx, oy + h - 6, 9, 4), border_radius=2)

    pygame.draw.rect(surf, body_col, (ox - 3, oy + 29, 4, 6), border_radius=2)
    pygame.draw.rect(surf, body_col, (ox + w - 1, oy + 29, 4, 6), border_radius=2)

    return surf, pad_x, pad_y


def get_slider_knob_rect(knob_x):
    return pygame.Rect(
        int(knob_x - SLIDER_KNOB_W // 2),
        int(SLIDER_CENTER_Y - SLIDER_KNOB_H // 2),
        SLIDER_KNOB_W,
        SLIDER_KNOB_H,
    )


def car_x_from_slider(knob_x):
    min_car_cx = MARGIN + CAR_W // 2
    max_car_cx = GAME_W - MARGIN - CAR_W // 2
    if SLIDER_MAX_X == SLIDER_MIN_X:
        return (min_car_cx + max_car_cx) / 2.0
    ratio = (knob_x - SLIDER_MIN_X) / (SLIDER_MAX_X - SLIDER_MIN_X)
    ratio = max(0.0, min(1.0, ratio))
    return min_car_cx + ratio * (max_car_cx - min_car_cx)


def slider_x_from_car(car_cx):
    min_car_cx = MARGIN + CAR_W // 2
    max_car_cx = GAME_W - MARGIN - CAR_W // 2
    if max_car_cx == min_car_cx:
        return (SLIDER_MIN_X + SLIDER_MAX_X) / 2.0
    ratio = (car_cx - min_car_cx) / (max_car_cx - min_car_cx)
    ratio = max(0.0, min(1.0, ratio))
    return SLIDER_MIN_X + ratio * (SLIDER_MAX_X - SLIDER_MIN_X)


def reset_game():
    start_car_x = GAME_W // 2 - CAR_W // 2
    start_car_y = SLIDER_ZONE_TOP - CAR_H - 36
    car = pygame.Rect(start_car_x, start_car_y, CAR_W, CAR_H)
    return {
        "car": car,
        "knob_x": float(GAME_W // 2),
        "cars": [],
        "score": 0,
        "spawn_timer": 0.0,
        "speed_kmh": START_SPEED_KMH,
        "dragging_slider": False,
        "road_scroll": 0.0,
        "flame_tick": 0,
        "state": "START",
    }


def spawn_stationary_car(street_sprites):
    w, h = 56, 86
    x = float(random.randint(MARGIN + 2, GAME_W - MARGIN - w - 2))
    sprite_idx = random.randrange(len(street_sprites))
    return {
        "x": x,
        "y": float(-h - 10),
        "w": w,
        "h": h,
        "sprite_idx": sprite_idx,
    }


def parked_rect(parked):
    return pygame.Rect(int(parked["x"]), int(parked["y"]), parked["w"], parked["h"])


def draw_button(surface, font, rect, text, hovered=False):
    color = BTN_HOVER if hovered else BTN_COLOR
    pygame.draw.rect(surface, color, rect, border_radius=14)
    pygame.draw.rect(surface, ACCENT_ORANGE, rect, width=2, border_radius=14)
    label = font.render(text, True, TEXT_COLOR)
    surface.blit(label, label.get_rect(center=rect.center))


def draw_speedometer_hud(surface, hud_font, small_font, speed_kmh, top_speed_kmh):
    box = pygame.Rect(20, 20, 178, 64)
    pygame.draw.rect(surface, (14, 18, 28), box, border_radius=12)
    pygame.draw.rect(surface, ACCENT_ORANGE, box, width=2, border_radius=12)

    speed_surf = hud_font.render(f"{speed_kmh:.0f} km/h", True, TEXT_COLOR)
    top_surf = small_font.render(f"TOP: {top_speed_kmh:.0f} km/h", True, MUTED_COLOR)
    surface.blit(speed_surf, (box.x + 12, box.y + 8))
    surface.blit(top_surf, (box.x + 12, box.y + 39))


def draw_nitro_exhaust(surface, rect, boost_level, tick):
    flicker = random.randint(-5, 6)
    flame_len = max(14, int((22 + boost_level * 16) + flicker))

    # Central dual-exit McLaren hypercar exhausts
    for px in (rect.centerx - 8, rect.centerx + 8):
        pygame.draw.rect(surface, MCLAREN_CARBON, (px - 3, rect.bottom - 2, 6, 5), border_radius=2)

        sway = 2 if (tick // 2) % 2 == 0 else -2
        outer_pts = [
            (px - 5, rect.bottom + 2),
            (px + 5, rect.bottom + 2),
            (px + sway, rect.bottom + 2 + flame_len),
        ]
        pygame.draw.polygon(surface, NITRO_OUTER, outer_pts)

        mid_pts = [
            (px - 3, rect.bottom + 2),
            (px + 3, rect.bottom + 2),
            (px, rect.bottom + 2 + int(flame_len * 0.72)),
        ]
        pygame.draw.polygon(surface, NITRO_MID, mid_pts)

        core_pts = [
            (px - 1, rect.bottom + 2),
            (px + 2, rect.bottom + 2),
            (px, rect.bottom + 2 + int(flame_len * 0.44)),
        ]
        pygame.draw.polygon(surface, NITRO_CORE, core_pts)


def draw_bottom_slider(surface, knob_x, active=False):
    dock_rect = pygame.Rect(0, SLIDER_ZONE_TOP, GAME_W, GAME_H - SLIDER_ZONE_TOP)
    pygame.draw.rect(surface, SLIDER_BG, dock_rect)
    pygame.draw.line(surface, SLIDER_TRACK, (0, SLIDER_ZONE_TOP), (GAME_W, SLIDER_ZONE_TOP), 2)

    track_rect = pygame.Rect(
        SLIDER_MARGIN_X,
        SLIDER_CENTER_Y - SLIDER_TRACK_H // 2,
        GAME_W - 2 * SLIDER_MARGIN_X,
        SLIDER_TRACK_H,
    )
    pygame.draw.rect(surface, SLIDER_TRACK, track_rect, border_radius=SLIDER_TRACK_H // 2)

    active_fill = pygame.Rect(
        SLIDER_MARGIN_X,
        SLIDER_CENTER_Y - SLIDER_TRACK_H // 2,
        max(SLIDER_TRACK_H, int(knob_x - SLIDER_MARGIN_X)),
        SLIDER_TRACK_H,
    )
    pygame.draw.rect(surface, ACCENT_ORANGE_DARK, active_fill, border_radius=SLIDER_TRACK_H // 2)

    knob_rect = get_slider_knob_rect(knob_x)
    knob_color = SLIDER_KNOB_ACTIVE if active else SLIDER_KNOB
    pygame.draw.rect(surface, knob_color, knob_rect, border_radius=14)
    pygame.draw.rect(surface, (255, 232, 210), knob_rect, width=2, border_radius=14)

    grip_color = (42, 16, 4)
    for offset in (-14, 0, 14):
        gx = knob_rect.centerx + offset
        pygame.draw.line(
            surface,
            grip_color,
            (gx, knob_rect.top + 13),
            (gx, knob_rect.bottom - 13),
            3,
        )


def to_logical_pos(pos, win_w, win_h):
    if win_w <= 0 or win_h <= 0:
        return pos
    return (pos[0] * GAME_W / win_w, pos[1] * GAME_H / win_h)


def disable_keyboard():
    try:
        pygame.key.stop_text_input()
    except Exception:
        pass


async def main():  # WEB: main is now async so the browser can keep running
    pygame.init()
    disable_keyboard()
    if not pygame.font.get_init():
        pygame.font.init()

    # WEB: fixed window size (480x800) instead of reading the phone screen size.
    # pygbag scales the canvas to fit the browser page automatically.
    win_w, win_h = GAME_W, GAME_H
    screen = pygame.display.set_mode((win_w, win_h))
    disable_keyboard()
    win_w, win_h = screen.get_size()
    pygame.display.set_caption("McLaren Nitro Dodge")

    canvas = pygame.Surface((GAME_W, GAME_H))
    clock = pygame.time.Clock()

    canvas.fill(BG_COLOR)
    pygame.display.flip()

    title_font = make_font(48)
    hud_font = make_font(36)
    small_font = make_font(24)

    car_surf, car_px, car_py = build_mclaren_surface(CAR_W, CAR_H)
    street_sprites = [build_street_car_surface(56, 86, theme) for theme in STREET_CAR_THEMES]

    best_score, top_speed_kmh = load_records()
    game = reset_game()

    btn_w, btn_h = 220, 60
    start_btn = pygame.Rect(GAME_W // 2 - btn_w // 2, SLIDER_ZONE_TOP // 2 + 55, btn_w, btn_h)
    restart_btn = pygame.Rect(GAME_W // 2 - btn_w // 2, SLIDER_ZONE_TOP // 2 + 65, btn_w, btn_h)
    card_rect = pygame.Rect(36, SLIDER_ZONE_TOP // 2 - 145, GAME_W - 72, 290)

    while True:
        dt = min(0.05, clock.tick(FPS) / 1000.0)
        lx_mouse, ly_mouse = to_logical_pos(pygame.mouse.get_pos(), win_w, win_h)
        game["flame_tick"] += 1

        for event in pygame.event.get():
            if event.type in (pygame.TEXTINPUT, pygame.TEXTEDITING):
                disable_keyboard()
                continue

            if event.type in (pygame.ACTIVEEVENT, getattr(pygame, "WINDOWFOCUSGAINED", -1)):
                disable_keyboard()

            if event.type == pygame.QUIT:
                save_records(best_score, top_speed_kmh)
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    save_records(best_score, top_speed_kmh)
                    pygame.quit()
                    sys.exit()
                elif game["state"] == "START" and event.key in (pygame.K_SPACE, pygame.K_RETURN):
                    game["state"] = "PLAYING"
                elif game["state"] == "GAME_OVER" and event.key in (pygame.K_r, pygame.K_SPACE, pygame.K_RETURN):
                    game = reset_game()
                    game["state"] = "PLAYING"

            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = to_logical_pos(event.pos, win_w, win_h)
                if game["state"] == "START":
                    if start_btn.collidepoint((mx, my)) or my < SLIDER_ZONE_TOP:
                        game["state"] = "PLAYING"
                elif game["state"] == "PLAYING":
                    knob_rect = get_slider_knob_rect(game["knob_x"])
                    if knob_rect.inflate(24, 24).collidepoint((mx, my)) or my >= SLIDER_ZONE_TOP:
                        game["dragging_slider"] = True
                        game["knob_x"] = max(SLIDER_MIN_X, min(SLIDER_MAX_X, float(mx)))
                        game["car"].centerx = int(car_x_from_slider(game["knob_x"]))
                elif game["state"] == "GAME_OVER":
                    if restart_btn.collidepoint((mx, my)):
                        game = reset_game()
                        game["state"] = "PLAYING"

            elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                game["dragging_slider"] = False

            elif event.type == pygame.MOUSEMOTION and game["dragging_slider"] and game["state"] == "PLAYING":
                mx, _ = to_logical_pos(event.pos, win_w, win_h)
                game["knob_x"] = max(SLIDER_MIN_X, min(SLIDER_MAX_X, float(mx)))
                game["car"].centerx = int(car_x_from_slider(game["knob_x"]))

        if game["state"] == "PLAYING":
            keys = pygame.key.get_pressed()
            lateral_px_per_sec = 540.0
            moved_with_keys = False
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                game["car"].x -= lateral_px_per_sec * dt
                moved_with_keys = True
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                game["car"].x += lateral_px_per_sec * dt
                moved_with_keys = True

            game["car"].x = max(MARGIN, min(GAME_W - game["car"].width - MARGIN, game["car"].x))

            if moved_with_keys and not game["dragging_slider"]:
                game["knob_x"] = slider_x_from_car(game["car"].centerx)

            game["speed_kmh"] = min(MAX_SPEED_KMH, START_SPEED_KMH + game["score"] * SPEED_GAIN_PER_CAR_KMH)
            if game["speed_kmh"] > top_speed_kmh:
                top_speed_kmh = game["speed_kmh"]
                save_records(best_score, top_speed_kmh)

            road_step_px = kmh_to_px_per_sec(game["speed_kmh"]) * dt
            game["road_scroll"] = (game["road_scroll"] + road_step_px) % 64.0

            spawn_interval_sec = max(0.32, 1.35 - game["score"] * 0.025)
            game["spawn_timer"] += dt
            if game["spawn_timer"] >= spawn_interval_sec:
                game["spawn_timer"] = 0.0
                game["cars"].append(spawn_stationary_car(street_sprites))

            car_hitbox = game["car"].inflate(-10, -10)

            for parked in game["cars"][:]:
                parked["y"] += road_step_px
                if parked_rect(parked).inflate(-8, -8).colliderect(car_hitbox):
                    game["state"] = "GAME_OVER"
                    game["dragging_slider"] = False
                    if game["score"] > best_score:
                        best_score = game["score"]
                        save_records(best_score, top_speed_kmh)
                    break

                if parked["y"] > SLIDER_ZONE_TOP:
                    game["cars"].remove(parked)
                    game["score"] += 1
                    if game["score"] > best_score:
                        best_score = game["score"]
                        save_records(best_score, top_speed_kmh)

        live_speed_kmh = game["speed_kmh"] if game["state"] == "PLAYING" else 0.0

        canvas.fill(BG_COLOR)
        pygame.draw.rect(canvas, SHOULDER_COLOR, (0, 0, MARGIN, SLIDER_ZONE_TOP))
        pygame.draw.rect(canvas, SHOULDER_COLOR, (GAME_W - MARGIN, 0, MARGIN, SLIDER_ZONE_TOP))
        pygame.draw.line(canvas, ROAD_LINE_COLOR, (MARGIN, 0), (MARGIN, SLIDER_ZONE_TOP), 3)
        pygame.draw.line(canvas, ROAD_LINE_COLOR, (GAME_W - MARGIN, 0), (GAME_W - MARGIN, SLIDER_ZONE_TOP), 3)

        dash_step = 64
        dash_len = 28
        for lx in (GAME_W // 3, (2 * GAME_W) // 3):
            y = int(game["road_scroll"]) - dash_step
            while y < SLIDER_ZONE_TOP:
                pygame.draw.line(
                    canvas,
                    ROAD_LINE_COLOR,
                    (lx, y),
                    (lx, min(SLIDER_ZONE_TOP, y + dash_len)),
                    3,
                )
                y += dash_step

        for parked in game["cars"]:
            s_surf, spx, spy = street_sprites[parked["sprite_idx"]]
            canvas.blit(s_surf, (int(parked["x"]) - spx, int(parked["y"]) - spy))

        speed_boost = max(0.0, (game["speed_kmh"] - START_SPEED_KMH) / (MAX_SPEED_KMH - START_SPEED_KMH))
        steer_boost = 0.65 if (game["dragging_slider"] or pygame.key.get_pressed()[pygame.K_LEFT] or pygame.key.get_pressed()[pygame.K_RIGHT]) else 0.0
        total_boost = speed_boost + steer_boost if game["state"] == "PLAYING" else 0.25

        draw_nitro_exhaust(canvas, game["car"], total_boost, game["flame_tick"])
        canvas.blit(car_surf, (game["car"].x - car_px, game["car"].y - car_py))
        draw_bottom_slider(canvas, game["knob_x"], active=game["dragging_slider"])
        draw_speedometer_hud(canvas, hud_font, small_font, live_speed_kmh, top_speed_kmh)

        if game["state"] == "START":
            pygame.draw.rect(canvas, (14, 18, 28), card_rect, border_radius=18)
            pygame.draw.rect(canvas, ACCENT_ORANGE, card_rect, width=2, border_radius=18)

            t_surf = title_font.render("MCLAREN NITRO", True, TEXT_COLOR)
            tip1 = small_font.render("Slide the bottom button to steer", True, MUTED_COLOR)
            tip2 = small_font.render(f"Best: {best_score}  |  Top: {top_speed_kmh:.0f} km/h", True, MUTED_COLOR)

            canvas.blit(t_surf, t_surf.get_rect(center=(GAME_W // 2, card_rect.top + 56)))
            canvas.blit(tip1, tip1.get_rect(center=(GAME_W // 2, card_rect.top + 105)))
            canvas.blit(tip2, tip2.get_rect(center=(GAME_W // 2, card_rect.top + 135)))
            draw_button(canvas, hud_font, start_btn, "PLAY", start_btn.collidepoint((lx_mouse, ly_mouse)))

        elif game["state"] == "GAME_OVER":
            pygame.draw.rect(canvas, (14, 18, 28), card_rect, border_radius=18)
            pygame.draw.rect(canvas, TAILLIGHT_RED, card_rect, width=2, border_radius=18)

            go_surf = title_font.render("WRECKED!", True, TAILLIGHT_RED)
            sp_surf = hud_font.render(f"Speed: {game['speed_kmh']:.0f} km/h", True, TEXT_COLOR)
            ts_surf = small_font.render(f"Top Speed: {top_speed_kmh:.0f} km/h", True, MUTED_COLOR)

            canvas.blit(go_surf, go_surf.get_rect(center=(GAME_W // 2, card_rect.top + 54)))
            canvas.blit(sp_surf, sp_surf.get_rect(center=(GAME_W // 2, card_rect.top + 104)))
            canvas.blit(ts_surf, ts_surf.get_rect(center=(GAME_W // 2, card_rect.top + 136)))
            draw_button(canvas, hud_font, restart_btn, "PLAY AGAIN", restart_btn.collidepoint((lx_mouse, ly_mouse)))

        if (win_w, win_h) != (GAME_W, GAME_H):
            pygame.transform.scale(canvas, (win_w, win_h), screen)
        else:
            screen.blit(canvas, (0, 0))

        pygame.display.flip()
        await asyncio.sleep(0)  # WEB: lets the browser draw the frame (very important!)


if __name__ == "__main__":
    try:
        asyncio.run(main())  # WEB: run the async main
    except SystemExit:
        raise
    except Exception:
        err_text = traceback.format_exc()
        print(err_text)
        try:
            log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "crash_log.txt")
            with open(log_path, "w", encoding="utf-8") as f:
                f.write(err_text)
        except Exception:
            pass
