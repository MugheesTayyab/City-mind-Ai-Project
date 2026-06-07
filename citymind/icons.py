

from __future__ import annotations
import pygame
import pygame.gfxdraw
import math


# upddates the stte
def draw_icon(surf, icon_type: str, cx: int, cy: int, size: int, color=None):
    """Draw a detailed 3D-style procedural icon centered at (cx, cy)."""
    r = size // 2
    if r < 3:
        return
    if icon_type == 'hospital':
        _draw_hospital(surf, cx, cy, r, color)
    elif icon_type == 'depot':
        _draw_depot(surf, cx, cy, r, color)
    elif icon_type == 'school':
        _draw_school(surf, cx, cy, r, color)
    elif icon_type == 'power':
        _draw_power(surf, cx, cy, r, color)
    elif icon_type == 'factory':
        _draw_factory(surf, cx, cy, r, color)
    elif icon_type == 'house':
        _draw_house(surf, cx, cy, r, color)
    elif icon_type == 'ambu':
        _draw_ambulance_marker(surf, cx, cy, r, color)
    elif icon_type == 'team':
        _draw_team(surf, cx, cy, r, color)
    elif icon_type == 'civilian':
        _draw_civilian(surf, cx, cy, r, color)
    elif icon_type == 'block':
        _draw_block(surf, cx, cy, r, color)


    # helpers

# resets everything
def _lighten(col, amt=40):
    return tuple(min(255, c + amt) for c in col[:3])

# resets everything
def _darken(col, amt=40):
    return tuple(max(0, c - amt) for c in col[:3])

# fxs bugs mostly
def _alpha_col(col, alpha):
    return (*col[:3], alpha)

# loads the svved data
def _draw_3d_circle(surf, cx, cy, r, base_col):
    """Circle with radial gradient illusion: darker edge, lighter top-left highlight."""
    # shadow underneath
    shadow = pygame.Surface((r*2+4, r*2+4), pygame.SRCALPHA)
    pygame.draw.circle(shadow, (0, 0, 0, 50), (r+2, r+2+2), r)
    surf.blit(shadow, (cx-r-2, cy-r-2))

    # base fill
    pygame.draw.circle(surf, base_col, (cx, cy), r)

    # darker ring at edge
    dark = _darken(base_col, 50)
    pygame.draw.circle(surf, dark, (cx, cy), r, max(1, r // 5))

    # top-left highlight crescent
    hi_surf = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
    hi_r = int(r * 0.7)
    pygame.draw.circle(hi_surf, (*_lighten(base_col, 70), 90), (r - r//4, r - r//4), hi_r)
    surf.blit(hi_surf, (cx - r, cy - r))

    # small specular highlight
    spec_r = max(2, r // 4)
    pygame.draw.circle(surf, (*_lighten(base_col, 100), 120),
                       (cx - r // 3, cy - r // 3), spec_r)


# trains the nural net
def _draw_3d_rect(surf, rect, base_col, border_radius=0):
    """Rectangle with top highlight edge and bottom shadow for 3D depth."""
    x, y, w, h = rect
    br = border_radius

    # drop shadow
    shadow = pygame.Surface((w+4, h+4), pygame.SRCALPHA)
    pygame.draw.rect(shadow, (0, 0, 0, 45), (2, 3, w, h), border_radius=br)
    surf.blit(shadow, (x-2, y-1))

    # base
    pygame.draw.rect(surf, base_col, (x, y, w, h), border_radius=br)

    # top edge highlight
    hi_col = _lighten(base_col, 50)
    pygame.draw.line(surf, hi_col, (x + br, y + 1), (x + w - br, y + 1), 1)

    # bottom edge shadow
    sh_col = _darken(base_col, 50)
    pygame.draw.line(surf, sh_col, (x + br, y + h - 1), (x + w - br, y + h - 1), 1)

    # subtle border
    pygame.draw.rect(surf, _darken(base_col, 30), (x, y, w, h), 1, border_radius=br)


# handls inputs
def _draw_3d_polygon(surf, pts, base_col, highlight_edge=0):
    """Polygon with fill, edge shading, and optional top-edge highlight."""
    # shadow
    shadow_pts = [(p[0]+1, p[1]+2) for p in pts]
    shadow_surf = pygame.Surface((surf.get_width(), surf.get_height()), pygame.SRCALPHA)
    pygame.draw.polygon(shadow_surf, (0, 0, 0, 40), shadow_pts)
    surf.blit(shadow_surf, (0, 0))

    # base fill
    pygame.draw.polygon(surf, base_col, pts)

    # lighter top portion (overlay)
    overlay = pygame.Surface((surf.get_width(), surf.get_height()), pygame.SRCALPHA)
    pygame.draw.polygon(overlay, (*_lighten(base_col, 40), 60), pts)
    # clip to top half only
    min_y = min(p[1] for p in pts)
    max_y = max(p[1] for p in pts)
    mid_y = (min_y + max_y) // 2
    clip_rect = pygame.Rect(0, min_y, surf.get_width(), mid_y - min_y)
    clipped = pygame.Surface((surf.get_width(), surf.get_height()), pygame.SRCALPHA)
    clipped.blit(overlay, (0, 0), area=clip_rect.clip(overlay.get_rect()))
    surf.blit(clipped, (0, 0))

    # outline
    pygame.draw.polygon(surf, _darken(base_col, 40), pts, 1)


    # icon implementations

# get hueristic val
def _draw_hospital(surf, cx, cy, r, color):
    """3D red circle with embossed white cross."""
    col = color or (220, 50, 50)
    _draw_3d_circle(surf, cx, cy, r, col)

    # embossed cross
    arm_w = max(2, r // 3)
    arm_l = r - max(3, r // 3)
    # cross shadow
    off = 1
    shadow_col = _darken(col, 60)
    pygame.draw.rect(surf, shadow_col, (cx - arm_w//2 + off, cy - arm_l + off, arm_w, arm_l*2))
    pygame.draw.rect(surf, shadow_col, (cx - arm_l + off, cy - arm_w//2 + off, arm_l*2, arm_w))
    # cross main
    white = (255, 255, 255)
    pygame.draw.rect(surf, white, (cx - arm_w//2, cy - arm_l, arm_w, arm_l*2))
    pygame.draw.rect(surf, white, (cx - arm_l, cy - arm_w//2, arm_l*2, arm_w))
    # cross top highlight
    pygame.draw.rect(surf, (255, 255, 255, 180), (cx - arm_w//2, cy - arm_l, arm_w, 2))


# runs dis part
def _draw_depot(surf, cx, cy, r, color):
    """3D ambulance van with cross emblem and glossy wheels."""
    col = color or (30, 140, 235)
    # van body
    bw = int(r * 1.8)
    bh = int(r * 1.1)
    bx = cx - bw // 2
    by = cy - bh // 2 - max(1, r // 6)
    br = max(2, r // 4)
    _draw_3d_rect(surf, (bx, by, bw, bh), col, border_radius=br)

    # windshield area (darker right section)
    ws_w = bw // 3
    ws_rect = (bx + bw - ws_w - 2, by + 2, ws_w, bh - 4)
    pygame.draw.rect(surf, _darken(col, 30), ws_rect, border_radius=max(1, br//2))

    # cross emblem on body
    cw = max(2, r // 4)
    cl = max(3, int(r * 0.5))
    ecx = cx - r // 4
    ecy = cy - max(1, r // 6)
    pygame.draw.rect(surf, (255, 255, 255), (ecx - cw//2, ecy - cl//2, cw, cl))
    pygame.draw.rect(surf, (255, 255, 255), (ecx - cl//2, ecy - cw//2, cl, cw))

    # wheels with 3D shading
    wy = by + bh + max(1, r // 6)
    wheel_r = max(3, r // 3)
    for wx in (cx - bw // 3, cx + bw // 3):
        pygame.draw.circle(surf, (20, 20, 20), (wx, wy), wheel_r)
        pygame.draw.circle(surf, (60, 60, 60), (wx, wy), wheel_r, 1)
        # hub cap highlight
        pygame.draw.circle(surf, (100, 100, 100), (wx - 1, wy - 1), max(1, wheel_r // 3))


# setuup the init
def _draw_school(surf, cx, cy, r, color):
    """3D open book with golden pages and graduation cap accent."""
    col = color or (255, 193, 7)
    dark = _darken(col, 50)
    light = _lighten(col, 40)

    # book shadow
    shadow = pygame.Surface((r*3, r*2), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 35), (r//2, r, r*2, r//2))
    surf.blit(shadow, (cx - int(r*1.5), cy))

    # left page
    pts_l = [
        (cx - 1, cy - r // 2),
        (cx - r, cy - int(r * 0.6)),
        (cx - r, cy + int(r * 0.6)),
        (cx - 1, cy + r // 2),
    ]
    pygame.draw.polygon(surf, col, pts_l)
    pygame.draw.polygon(surf, light, [(pts_l[0][0], pts_l[0][1]),
                                       (pts_l[1][0], pts_l[1][1]),
                                       (pts_l[1][0] + r//3, pts_l[1][1] + r//4),
                                       (pts_l[0][0], pts_l[0][1] + r//4)], 0)
    pygame.draw.polygon(surf, dark, pts_l, 1)

    # right page
    pts_r = [
        (cx + 1, cy - r // 2),
        (cx + r, cy - int(r * 0.6)),
        (cx + r, cy + int(r * 0.6)),
        (cx + 1, cy + r // 2),
    ]
    pygame.draw.polygon(surf, col, pts_r)
    pygame.draw.polygon(surf, light, [(pts_r[0][0], pts_r[0][1]),
                                       (pts_r[1][0], pts_r[1][1]),
                                       (pts_r[1][0] - r//3, pts_r[1][1] + r//4),
                                       (pts_r[0][0], pts_r[0][1] + r//4)], 0)
    pygame.draw.polygon(surf, dark, pts_r, 1)

    # text lines on pages
    line_col = _darken(col, 25)
    for i in range(3):
        ly = cy - r//4 + i * (r//3)
        lx_start = cx - r + r//4
        lx_end = cx - r//4
        pygame.draw.line(surf, line_col, (lx_start, ly), (lx_end, ly), 1)
        pygame.draw.line(surf, line_col, (cx + r//4, ly), (cx + r - r//4, ly), 1)

    # spine with gradient
    spine_w = max(2, r // 5)
    pygame.draw.line(surf, dark, (cx, cy - r // 2), (cx, cy + r // 2), spine_w)
    pygame.draw.line(surf, light, (cx - 1, cy - r // 2), (cx - 1, cy + r // 2), 1)


# fxs bugs mostly
def _draw_power(surf, cx, cy, r, color):
    """3D lightning bolt with glow effect."""
    col = color or (255, 160, 0)
    glow_col = _lighten(col, 60)

    # outer glow
    glow_surf = pygame.Surface((r*4, r*4), pygame.SRCALPHA)
    glow_pts = [
        (r*2 + r//4, r*2 - r),
        (r*2 - r//3, r*2 - r//8),
        (r*2 + r//6, r*2 - r//8),
        (r*2 - r//4, r*2 + r),
        (r*2 + r//3, r*2 + r//8),
        (r*2 - r//6, r*2 + r//8),
    ]
    pygame.draw.polygon(glow_surf, (*glow_col, 40), glow_pts)
    surf.blit(glow_surf, (cx - r*2, cy - r*2))

    # bolt shape
    pts = [
        (cx + r // 4, cy - r),
        (cx - r // 3, cy - r // 8),
        (cx + r // 8, cy - r // 10),
        (cx - r // 4, cy + r),
        (cx + r // 3, cy + r // 8),
        (cx - r // 8, cy + r // 10),
    ]
    # shadow
    shadow_pts = [(p[0]+1, p[1]+2) for p in pts]
    pygame.draw.polygon(surf, _darken(col, 80), shadow_pts)

    # main bolt
    pygame.draw.polygon(surf, col, pts)

    # highlight on upper half
    hi_pts = pts[:3] + [pts[-1]]
    hi_surf = pygame.Surface((surf.get_width(), surf.get_height()), pygame.SRCALPHA)
    pygame.draw.polygon(hi_surf, (*glow_col, 80), pts[:3])
    surf.blit(hi_surf, (0, 0))

    # edge
    pygame.draw.polygon(surf, _darken(col, 40), pts, 1)


# get hueristic val
def _draw_factory(surf, cx, cy, r, color):
    """3D industrial factory with chimneys and animated-look smoke."""
    col = color or (120, 144, 156)
    dark = _darken(col, 30)
    light = _lighten(col, 30)

    # main building base
    bw = int(r * 1.7)
    bh = int(r * 0.85)
    bx = cx - bw // 2
    by = cy + r - bh
    br = max(1, r // 6)
    _draw_3d_rect(surf, (bx, by, bw, bh), col, border_radius=br)

    # windows on building
    win_col = (60, 80, 100)
    win_hi = (100, 130, 160)
    win_w = max(2, bw // 6)
    win_h = max(2, bh // 3)
    for i in range(3):
        wx = bx + int(bw * (0.2 + i * 0.3)) - win_w // 2
        wy = by + bh // 3
        pygame.draw.rect(surf, win_col, (wx, wy, win_w, win_h))
        pygame.draw.rect(surf, win_hi, (wx, wy, win_w, 1))

    # chimneys
    cw = max(3, r // 3)
    ch = int(r * 0.9)
    chimney_positions = [(cx - r // 2, cw, ch), (cx + r // 3, cw, ch - 2)]
    for chx, chw, chh in chimney_positions:
        chx_l = chx - chw // 2
        chy = by - chh
        _draw_3d_rect(surf, (chx_l, chy, chw, chh), dark, border_radius=max(1, r//8))
        # chimney cap
        pygame.draw.rect(surf, col, (chx_l - 1, chy, chw + 2, max(2, r//6)))

    # smoke puffs with transparency
    smoke_surf = pygame.Surface((r*3, r*2), pygame.SRCALPHA)
    sr = max(3, r // 4)
    smoke_positions = [
        (cx - r//2, by - ch - sr, sr),
        (cx - r//2 - sr//2, by - ch - sr*2, int(sr*0.7)),
        (cx + r//3, by - ch + 2 - sr, sr),
        (cx + r//3 + sr//3, by - ch + 2 - sr*2, int(sr*0.6)),
    ]
    for sx, sy, s_r in smoke_positions:
        pygame.draw.circle(surf, (180, 195, 210, 140), (sx, sy), s_r)
        pygame.draw.circle(surf, (210, 220, 230, 80), (sx - 1, sy - 1), max(1, s_r - 1))


# saves the modl
def _draw_house(surf, cx, cy, r, color):
    """3D house with shingled roof, window, and door."""
    col = color or (76, 175, 80)
    dark = _darken(col, 40)
    light = _lighten(col, 35)

    # body
    bw = int(r * 1.5)
    bh = int(r * 0.95)
    bx = cx - bw // 2
    by = cy + r - bh
    br = max(1, r // 8)
    _draw_3d_rect(surf, (bx, by, bw, bh), col, border_radius=br)

    # roof with 3D shading
    roof_peak = cy - r + 2
    roof_pts = [
        (cx, roof_peak),
        (cx - int(r * 0.95), by + 1),
        (cx + int(r * 0.95), by + 1),
    ]
    # roof shadow
    pygame.draw.polygon(surf, (0, 0, 0, 30), [(p[0]+1, p[1]+2) for p in roof_pts])
    # left face (darker)
    left_face = [roof_pts[0], roof_pts[1], (cx, by + 1)]
    pygame.draw.polygon(surf, _darken(dark, 10), left_face)
    # right face (lighter)
    right_face = [roof_pts[0], (cx, by + 1), roof_pts[2]]
    pygame.draw.polygon(surf, dark, right_face)
    # roof edge
    pygame.draw.polygon(surf, _darken(col, 60), roof_pts, 1)
    # roof ridge highlight
    pygame.draw.line(surf, light, roof_pts[0], (cx, by + 1), 1)

    # window
    win_w = max(3, bw // 4)
    win_h = max(3, bh // 3)
    win_x = bx + bw // 4 - win_w // 2
    win_y = by + bh // 4
    pygame.draw.rect(surf, (180, 220, 255), (win_x, win_y, win_w, win_h))
    pygame.draw.rect(surf, (255, 255, 255, 100), (win_x, win_y, win_w, 1))
    pygame.draw.rect(surf, dark, (win_x, win_y, win_w, win_h), 1)
    # window cross
    pygame.draw.line(surf, dark, (win_x + win_w//2, win_y), (win_x + win_w//2, win_y + win_h), 1)
    pygame.draw.line(surf, dark, (win_x, win_y + win_h//2), (win_x + win_w, win_y + win_h//2), 1)

    # door
    dw = max(3, bw // 4)
    dh = max(4, int(bh * 0.55))
    dx = cx + bw // 6
    dy = by + bh - dh
    pygame.draw.rect(surf, (60, 40, 25), (dx, dy, dw, dh), border_radius=max(1, r//8))
    pygame.draw.rect(surf, (90, 60, 35), (dx, dy, dw, dh), 1, border_radius=max(1, r//8))
    # doorknob
    pygame.draw.circle(surf, (200, 180, 50), (dx + dw - max(2, dw//4), dy + dh//2), max(1, r//8))


# fxs bugs mostly
def _draw_ambulance_marker(surf, cx, cy, r, color):
    """Glossy 3D ambulance marker sphere with cross."""
    col = color or (50, 150, 255)
    _draw_3d_circle(surf, cx, cy, r, col)

    # cross
    arm = max(2, r // 3)
    arm_l = r - max(2, r // 3)
    pygame.draw.rect(surf, (255, 255, 255), (cx - arm//2, cy - arm_l, arm, arm_l*2))
    pygame.draw.rect(surf, (255, 255, 255), (cx - arm_l, cy - arm//2, arm_l*2, arm))


# gnerates random stuff
def _draw_team(surf, cx, cy, r, color):
    """3D arrow/chevron pointing up with metallic sheen."""
    col = color or (50, 255, 150)
    dark = _darken(col, 50)
    light = _lighten(col, 50)

    # main arrow
    pts = [(cx, cy - r), (cx - r, cy + r), (cx + r, cy + r)]
    # shadow
    shadow_pts = [(p[0]+1, p[1]+2) for p in pts]
    pygame.draw.polygon(surf, (0, 0, 0, 50), shadow_pts)

    # left face (darker)
    left_pts = [pts[0], pts[1], (cx, cy + r)]
    pygame.draw.polygon(surf, dark, left_pts)
    # right face (lighter)
    right_pts = [pts[0], (cx, cy + r), pts[2]]
    pygame.draw.polygon(surf, col, right_pts)

    # center highlight line
    pygame.draw.line(surf, light, pts[0], (cx, cy + r), max(1, r // 4))

    # edge
    pygame.draw.polygon(surf, _darken(col, 60), pts, 1)


# runs dis part
def _draw_civilian(surf, cx, cy, r, color):
    """3D diamond with faceted gem appearance."""
    col = color or (200, 80, 255)
    dark = _darken(col, 40)
    light = _lighten(col, 50)

    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]

    # shadow
    shadow_pts = [(p[0]+1, p[1]+2) for p in pts]
    pygame.draw.polygon(surf, (0, 0, 0, 40), shadow_pts)

    # four facets with different shading
    center = (cx, cy)
    # top facet (lightest)
    pygame.draw.polygon(surf, light, [pts[0], pts[1], center])
    # right facet
    pygame.draw.polygon(surf, col, [pts[1], pts[2], center])
    # bottom facet (darkest)
    pygame.draw.polygon(surf, dark, [pts[2], pts[3], center])
    # left facet
    pygame.draw.polygon(surf, _darken(col, 20), [pts[3], pts[0], center])

    # outline
    pygame.draw.polygon(surf, (255, 255, 255, 180), pts, 1)

    # specular highlight
    spec_r = max(1, r // 4)
    pygame.draw.circle(surf, (*_lighten(col, 80), 100), (cx - r//4, cy - r//4), spec_r)


# sim steps forward
def _draw_block(surf, cx, cy, r, color):
    """3D X mark with beveled edges for blocked roads."""
    col = color or (255, 50, 60)
    w = max(3, r // 2)

    # glow background
    glow_surf = pygame.Surface((r*3, r*3), pygame.SRCALPHA)
    pygame.draw.circle(glow_surf, (*col, 30), (r*3//2, r*3//2), r)
    surf.blit(glow_surf, (cx - r*3//2, cy - r*3//2))

    # X shadow
    dark = _darken(col, 60)
    pygame.draw.line(surf, dark, (cx - r + 1, cy - r + 2), (cx + r + 1, cy + r + 2), w)
    pygame.draw.line(surf, dark, (cx + r + 1, cy - r + 2), (cx - r + 1, cy + r + 2), w)

    # X main
    pygame.draw.line(surf, col, (cx - r, cy - r), (cx + r, cy + r), w)
    pygame.draw.line(surf, col, (cx + r, cy - r), (cx - r, cy + r), w)

    # highlight edges
    light = _lighten(col, 50)
    pygame.draw.line(surf, light, (cx - r, cy - r), (cx + r, cy + r), max(1, w // 3))


    # legend drawing

LEGEND_ITEMS = [
    ('hospital',  'Hospital',        (220, 50, 50)),
    ('depot',     'Ambulance Depot',  (30, 140, 235)),
    ('school',    'School',           (255, 193, 7)),
    ('power',     'Power Plant',      (255, 160, 0)),
    ('factory',   'Industrial',       (120, 144, 156)),
    ('house',     'Residential',      (76, 175, 80)),
]

LEGEND_ITEMS_SIM = [
    ('ambu',      'Ambulance',        (50, 150, 255)),
    ('team',      'Rescue Team',      (50, 255, 150)),
    ('civilian',  'Civilian',         (200, 80, 255)),
    ('block',     'Blocked Road',     (255, 50, 60)),
]


# astar main loop
def draw_legend(surf, x, y, width, font, label_color, show_sim=False):
    """Draw icon legend markers at position (x, y). Returns total height used."""
    icon_size = max(14, int(font.get_height() * 1.1))
    row_h = icon_size + 4
    items = LEGEND_ITEMS + (LEGEND_ITEMS_SIM if show_sim else [])

    for i, (icon_type, label, col) in enumerate(items):
        iy = y + i * row_h
        icx = x + icon_size // 2 + 2
        icy = iy + icon_size // 2

        # draw icon
        draw_icon(surf, icon_type, icx, icy, icon_size, color=col)

        # draw label
        txt_surf = font.render(label, True, label_color)
        surf.blit(txt_surf, (x + icon_size + 10, iy + (icon_size - txt_surf.get_height()) // 2))

    return len(items) * row_h
