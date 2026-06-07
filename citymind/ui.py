"""
ui.py – CityMind dispatch-console UI.

Renders natively at the actual window/screen resolution for crisp visuals at
any size, including fullscreen on high-DPI displays.
"""

from __future__ import annotations

import math
import sys
import threading
import pygame
import ctypes

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

import os as _os
from citymind.constants import *
from citymind import gfx
from citymind import icons

    # voice pack
_VOICE_DIR = _os.path.join(_os.path.dirname(_os.path.dirname(__file__)), 'voice pack')

# chcks the rules
def _voice_path(filename):
    return _os.path.join(_VOICE_DIR, filename)

_VOICE_FILES = {
    'startup':   _voice_path('startup.mp3'),
    'setup':     _voice_path('setup city.mp3'),
    'roads':     _voice_path('build roads.mp3'),
    'crime':     _voice_path('crime predicted.mp3'),
    'ambu':      _voice_path('placeing ambulance.mp3'),
    'run_all':   _voice_path('run all.mp3'),
    'reset':     _voice_path('reset button.mp3'),
    'heatmap':   _voice_path('crime heatmap.mp3'),
    'road_view': _voice_path('road network btn.mp3'),
}

# gnerates random stuff
def _play_voice(key):
    """Play a voice clip by key. Non-blocking."""
    path = _VOICE_FILES.get(key)
    if path and _os.path.isfile(path):
        try:
            pygame.mixer.music.load(path)
            pygame.mixer.music.play()
        except Exception:
            pass
from citymind.city_graph  import CityGraph
from citymind.challenge1_csp  import CityLayoutCSP
from citymind.challenge2_ga   import RoadNetworkGA
from citymind.challenge3_sa   import AmbulanceSA
from citymind.challenge4_astar import AStarRouter
from citymind.challenge5_ml   import CrimeRiskML
from citymind.simulation      import Simulation
from citymind.mutation         import MutationManager


    # dispatch-style button

class Button:
    # handls inputs
    def __init__(self, rect, label, tag,
                 enabled=True, active=False, done=False, kind='action',
                 icon=None, segment='single'):
        self.rect    = pygame.Rect(rect)
        self.label   = label
        self.tag     = tag
        self.enabled = enabled
        self.active  = active
        self.done    = done
        self.kind    = kind
        self.icon    = icon
        self.segment = segment
        self._hover_t = gfx.Tween(0.0, speed=16.0)

    # saves the modl
    def hit(self, pos) -> bool:
        return self.enabled and self.rect.collidepoint(pos)

    # finds shortst path
    def update(self, mouse, dt):
        hovered = self.enabled and self.rect.collidepoint(mouse)
        self._hover_t.set(1.0 if hovered else 0.0)
        self._hover_t.update(dt)

    # initlizes everything
    def draw(self, surf, font, s):
        is_run = (self.tag == 'run_all')

        if not self.enabled:
            base, txt = C_BTN_DIS, C_BTN_DIS_TXT
        elif self.done and not self.active:
            base, txt = C_BTN_DONE, C_TEXT_BRIGHT
        elif self.active:
            base, txt = C_BTN_ACTIVE, C_BG_DEEP
        else:
            base = gfx.lerp_color(C_BTN, C_BTN_HOVER, self._hover_t.cur)
            txt  = C_TEXT_BRIGHT

        radius = max(3, int(5 * s))

        if is_run and self.enabled:
            gfx.aa_filled_rounded_rect(surf, C_BTN_ACTIVE, self.rect, radius)
            pygame.draw.rect(surf, C_ACCENT_GLOW, self.rect, max(1, int(s)), border_radius=radius)
            txt = C_BG_DEEP
        elif self.kind == 'view' and self.active:
            gfx.aa_filled_rounded_rect(surf, C_ACCENT, self.rect, radius)
            txt = C_BG_DEEP
        else:
            gfx.aa_filled_rounded_rect(surf, base, self.rect, radius)
            if self.segment in ('left', 'mid'):
                pygame.draw.rect(surf, base, (self.rect.right - radius, self.rect.top, radius, self.rect.height))
            if self.segment in ('right', 'mid'):
                pygame.draw.rect(surf, base, (self.rect.left, self.rect.top, radius, self.rect.height))

            if self.enabled:
                hi = tuple(min(255, c + 22) for c in base)
                lx = self.rect.left + (radius if self.segment in ('single', 'left') else 0)
                rx = self.rect.right - (radius if self.segment in ('single', 'right') else 0)
                pygame.draw.line(surf, hi, (lx, self.rect.top + 1), (rx, self.rect.top + 1), 1)

            outline = C_BORDER if self.enabled else C_BORDER_SOFT
            if self.segment == 'single':
                pygame.draw.rect(surf, outline, self.rect, 1, border_radius=radius)
            else:
                pygame.draw.line(surf, outline, (self.rect.left, self.rect.top), (self.rect.right, self.rect.top), 1)
                pygame.draw.line(surf, outline, (self.rect.left, self.rect.bottom - 1), (self.rect.right, self.rect.bottom - 1), 1)
                if self.segment in ('single', 'left'):
                    pygame.draw.line(surf, outline, (self.rect.left, self.rect.top), (self.rect.left, self.rect.bottom), 1)
                if self.segment in ('single', 'right'):
                    pygame.draw.line(surf, outline, (self.rect.right - 1, self.rect.top), (self.rect.right - 1, self.rect.bottom), 1)
                if self.segment in ('left', 'mid'):
                    pygame.draw.line(surf, C_DIVIDER, (self.rect.right - 1, self.rect.top + int(4*s)), (self.rect.right - 1, self.rect.bottom - int(4*s)), 1)

        if not is_run and self.kind == 'action' and (self.active or self.done):
            tick_col = C_ACCENT_3 if self.active else C_ACCENT_2
            L = max(4, int(6 * s))
            lw = max(1, int(2 * s))
            r = self.rect
            if self.segment in ('single', 'left'):
                pygame.draw.line(surf, tick_col, (r.left + 2, r.top + 2), (r.left + 2 + L, r.top + 2), lw)
                pygame.draw.line(surf, tick_col, (r.left + 2, r.top + 2), (r.left + 2, r.top + 2 + L), lw)
            if self.segment in ('single', 'right'):
                pygame.draw.line(surf, tick_col, (r.right - 2, r.bottom - 2), (r.right - 2 - L, r.bottom - 2), lw)
                pygame.draw.line(surf, tick_col, (r.right - 2, r.bottom - 2), (r.right - 2, r.bottom - 2 - L), lw)

        icon_pad = int(14 * s) if self.icon else 0
        text_x = self.rect.centerx + (icon_pad // 2)
        gfx.draw_text(surf, self.label, font, txt, text_x, self.rect.centery, 'center')

        if self.icon:
            ix = text_x - (font.size(self.label)[0] // 2) - int(12 * s)
            iy = self.rect.centery
            self._draw_icon(surf, self.icon, ix, iy, txt, s)

    # initlizes everything
    def _draw_icon(self, surf, tag, x, y, col, s):
        d = max(3, int(4 * s))
        w = max(1, int(2 * s))
        if tag == 'setup':
            pygame.draw.lines(surf, col, False, [(x-d, y-d+1), (x, y-d-1), (x+d, y-d+1)], w)
            pygame.draw.lines(surf, col, False, [(x-d, y+d+1), (x, y+d-1), (x+d, y+d+1)], w)
            pygame.draw.line(surf, col, (x-d, y-d+1), (x-d, y+d+1), w)
            pygame.draw.line(surf, col, (x, y-d-1), (x, y+d-1), w)
            pygame.draw.line(surf, col, (x+d, y-d+1), (x+d, y+d+1), w)
        elif tag == 'roads':
            pygame.draw.line(surf, col, (x-d, y-d), (x+d, y-d), w)
            pygame.draw.line(surf, col, (x-d, y), (x+d, y), w)
            pygame.draw.line(surf, col, (x-d, y+d), (x+d, y+d), w)
        elif tag == 'crime':
            pygame.draw.circle(surf, col, (x-1, y-1), max(2, int(3*s)), max(1, int(s)))
            pygame.draw.line(surf, col, (x+1, y+1), (x+d, y+d), w)
        elif tag == 'ambu':
            pygame.draw.line(surf, col, (x, y-d), (x, y+d), w)
            pygame.draw.line(surf, col, (x-d, y), (x+d, y), w)
        elif tag == 'run_all':
            pygame.draw.polygon(surf, col, [(x-2, y-d-1), (x+3, y-d-1), (x, y+1), (x+3, y+1), (x-3, y+d+1), (x-1, y+1), (x-d, y+1)])
        elif tag == 'step':
            pygame.draw.polygon(surf, col, [(x-3, y-d), (x-3, y+d), (x+1, y)])
            pygame.draw.line(surf, col, (x+3, y-d), (x+3, y+d), w)
        elif tag == 'playpause':
            pygame.draw.polygon(surf, col, [(x-2, y-d), (x-2, y+d), (x+3, y)])
        elif tag == 'reset':
            pygame.draw.arc(surf, col, (x-d, y-d, d*2, d*2), 0.5, 5.0, w)
            pygame.draw.polygon(surf, col, [(x+d-1, y-2), (x+d+1, y+2), (x+d-3, y+2)])


    # main ui class

class CityMindUI:

    ST_INIT, ST_LAYOUT, ST_ROADS, ST_CRIME, ST_AMBU, ST_SIM, ST_DONE = (
        'STANDBY', 'LAYOUT', 'ROADS', 'CRIME', 'AMBU', 'LIVE', 'CLEAR')

    SCREEN_OPEN = 'open'
    SCREEN_GRID = 'grid_select'
    SCREEN_MAIN = 'main'

    GRID_OPTIONS = [(10, 10), (12, 12), (15, 15)]

    # calcs the fitness stuff
    def __init__(self):
        pygame.init()
        pygame.mixer.init()
        gfx.init_fonts()
        pygame.display.set_caption("CityMind  ·  Dispatch Console")
        self.is_fullscreen = False
        self.window = pygame.display.set_mode(
            (1280, 800), pygame.RESIZABLE)
        self.clock  = pygame.time.Clock()

        self._rebuild_layout()

        # graph
        self.graph = CityGraph()

        # component handles
        self.csp = self.ga = self.sa = self.router = self.ml = self.sim = None
        self.mutation_mgr = None

        # UI state
        self.screen_id = self.SCREEN_OPEN
        self._open_t0  = pygame.time.get_ticks()
        self._t        = 0.0

        self.state     = self.ST_INIT
        self.view      = 'layout'

        # Settings popup state
        self._show_settings = False
        self._settings_counts = dict(REQUIRED_COUNTS)  # mutable copy
        self._run_all_after_settings = False
        self.auto_play = False
        self.play_ms   = 800
        self._last_step_t = 0
        self._busy    = False
        self._status  = "STANDBY  ·  Press SETUP CITY to begin."

        self._ga_cost  = None
        self._ga_paths = None
        self._initial_civilians = 0

        self._log: list[dict] = []
        self._log_offset = 0

        # custom grid size input state
        self._custom_size_text = ""
        self._custom_size_active = False
        self._custom_size_error = ""

        # popup state for node mutation
        self._popup_node: int | None = None
        self._popup_items: list[tuple] = []  # (rect, type_str_or_action)
        self._bulk_mode = False
        self._bulk_selection: list[int] = []

        self._build_buttons()
        _play_voice('startup')

    # layout computation (native resolution)

    # trains the nural net
    def _rebuild_layout(self):
        sw, sh = self.window.get_size()
        self.W = sw
        self.H = sh
        self.S = min(sw / REF_WIDTH, sh / REF_HEIGHT)

        gfx.clear_gradient_cache()
        if hasattr(self, '_scanline_surf'):
            del self._scanline_surf

        s = self.S
        self.TOPBAR_H    = int(70 * s)
        self.STATUSBAR_H = int(42 * s)
        self.PAD_OUTER   = int(16 * s)
        self.PAD_INNER   = int(12 * s)

        self.CARD_TOP    = self.TOPBAR_H + self.PAD_INNER
        self.CARD_BOTTOM = self.H - self.STATUSBAR_H - self.PAD_INNER
        self.CARD_H      = self.CARD_BOTTOM - self.CARD_TOP

        self.GRID_CARD_X = self.PAD_OUTER
        self.GRID_CARD_W = int(950 * s)

        g_rows = self.graph.rows if hasattr(self, 'graph') else GRID_ROWS
        g_cols = self.graph.cols if hasattr(self, 'graph') else GRID_COLS
        METRICS_RESERVE = int(72 * s)   # guaranteed height for metrics strip
        GRID_TOP_PAD    = int(50 * s)   # top label + padding above grid
        avail_h = self.CARD_H - GRID_TOP_PAD - METRICS_RESERVE
        avail_w = int(920 * s)          # slightly less than GRID_CARD_W for breathing room
        max_cell = min(avail_w // g_cols, avail_h // g_rows)
        self.CELL_SIZE   = max(int(18 * s), max_cell)
        self.GRID_W      = self.CELL_SIZE * g_cols
        self.GRID_H      = self.CELL_SIZE * g_rows

        self.GRID_OFFSET_X = self.GRID_CARD_X + (self.GRID_CARD_W - self.GRID_W) // 2
        self.GRID_OFFSET_Y = self.CARD_TOP + int(40 * s)

        self.METRICS_Y   = self.GRID_OFFSET_Y + self.GRID_H + int(12 * s)
        self.METRICS_H   = self.CARD_BOTTOM - self.METRICS_Y - int(6 * s)

        self.PANEL_SIDE_X = self.GRID_CARD_X + self.GRID_CARD_W + self.PAD_INNER
        self.PANEL_SIDE_W = self.W - self.PANEL_SIDE_X - self.PAD_OUTER

        self._rebuild_fonts()

    # check if dnne
    def _rebuild_fonts(self):
        s = self.S
        self.f_xs     = gfx.ui_font(max(10, int(13 * s)))
        self.f_s      = gfx.ui_font(max(11, int(15 * s)))
        self.f_m      = gfx.ui_font(max(12, int(16 * s)))
        self.f_b      = gfx.ui_font(max(11, int(15 * s)), bold=True)
        self.f_bm     = gfx.ui_font(max(12, int(17 * s)), bold=True)
        self.f_l      = gfx.ui_font(max(14, int(19 * s)), bold=True)
        self.f_t      = gfx.ui_font(max(16, int(24 * s)), bold=True)
        self.f_h      = gfx.ui_font(max(32, int(64 * s)), bold=True)
        self.f_h2     = gfx.ui_font(max(14, int(22 * s)), bold=True)
        self.f_mono   = gfx.mono_font(max(10, int(13 * s)))
        self.f_mono_b = gfx.mono_font(max(10, int(14 * s)), bold=True)
        self.f_mono_l = gfx.mono_font(max(14, int(20 * s)))

    # button layout

    # astar main loop
    def _build_buttons(self):
        s = self.S
        BH = int(36 * s)
        BY = (self.TOPBAR_H - BH) // 2

        self.btns: dict[str, Button] = {}

        x = int(230 * s)
        actions = [
            ('setup',    'SETUP CITY',       128, 'left'),
            ('roads',    'BUILD ROADS',      128, 'mid'),
            ('crime',    'PREDICT CRIME',    140, 'mid'),
            ('ambu',     'PLACE AMBULANCE',  158, 'right'),
        ]
        for tag, label, w, seg in actions:
            bw = int(w * s)
            self.btns[tag] = Button((x, BY, bw, BH), label, tag, icon=tag, segment=seg)
            x += bw - 1

        x += int(24 * s)
        self.btns['run_all'] = Button((x, BY, int(110 * s), BH), 'RUN ALL', 'run_all', icon='run_all', segment='single')

        rx = self.W - self.PAD_OUTER
        controls = [
            ('step',      'STEP',      78),
            ('playpause', 'PLAY',      78),
            ('reset',     'RESET',     78),
        ]
        total_w = sum(int(w * s) for _, _, w in controls) - 2
        cur = rx - total_w
        for i, (tag, label, w) in enumerate(controls):
            bw = int(w * s)
            seg = 'left' if i == 0 else ('right' if i == len(controls)-1 else 'mid')
            self.btns[tag] = Button((cur, BY, bw, BH), label, tag, icon=tag, segment=seg)
            cur += bw - 1

        vx = self.PANEL_SIDE_X + self.PAD_INNER
        vw = self.PANEL_SIDE_W - self.PAD_INNER * 2
        views = [
            ('v_layout',   'CITY LAYOUT'),
            ('v_roads',    'ROAD NETWORK'),
            ('v_coverage', 'AMBULANCE COVERAGE'),
            ('v_heatmap',  'CRIME HEATMAP'),
        ]
        for i, (tag, label) in enumerate(views):
            vy = self.CARD_TOP + int(42 * s) + i * int(36 * s)
            self.btns[tag] = Button(
                (vx, vy, vw, int(30 * s)), label, tag, kind='view', segment='single'
            )
        self.btns['v_layout'].active = True

        self._refresh_btn_states()

    # calcs the fitness stuff
    def _refresh_btn_states(self):
        st = self.state
        self.btns['setup'].enabled    = (st == self.ST_INIT) and not self._busy
        self.btns['roads'].enabled    = (st == self.ST_LAYOUT) and not self._busy
        self.btns['crime'].enabled    = (st == self.ST_ROADS) and not self._busy
        self.btns['ambu'].enabled     = (st == self.ST_CRIME) and not self._busy
        self.btns['run_all'].enabled  = (st == self.ST_INIT) and not self._busy
        self.btns['step'].enabled     = (st in (self.ST_SIM, self.ST_AMBU)) and not self._busy
        self.btns['playpause'].enabled = (st in (self.ST_SIM, self.ST_AMBU)) and not self._busy
        self.btns['reset'].enabled    = not self._busy

        self.btns['setup'].done  = st != self.ST_INIT
        self.btns['roads'].done  = st in (self.ST_ROADS, self.ST_CRIME, self.ST_AMBU,
                                          self.ST_SIM, self.ST_DONE)
        self.btns['crime'].done  = st in (self.ST_AMBU, self.ST_SIM, self.ST_DONE)
        self.btns['ambu'].done   = st in (self.ST_SIM, self.ST_DONE)

    # main loop

    # fxs bugs mostly
    def run(self):
        while True:
            dt = self.clock.tick(60) / 1000.0
            self._t += dt
            mouse = pygame.mouse.get_pos()

            if self.screen_id == self.SCREEN_MAIN:
                for btn in self.btns.values():
                    btn.update(mouse, dt)

            if hasattr(self, '_team_anim_t') and self._team_anim_t < 1.0:
                self._team_anim_t = min(1.0, self._team_anim_t + dt * 4.0)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if event.type == pygame.VIDEORESIZE:
                    self.W, self.H = event.w, event.h
                    self._rebuild_layout()
                    self._build_buttons()
                    self._restore_view_state()
                if self.screen_id == self.SCREEN_OPEN:
                    if event.type in (pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                        if pygame.time.get_ticks() - self._open_t0 > 400:
                            self.screen_id = self.SCREEN_GRID
                elif self.screen_id == self.SCREEN_GRID:
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        self._handle_grid_select_click(mouse)
                    if event.type == pygame.KEYDOWN and self._custom_size_active:
                        self._handle_custom_size_key(event)
                else:
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        self._handle_click(mouse)
                    if event.type == pygame.KEYDOWN:
                        self._handle_key(event.key)
                    if event.type == pygame.MOUSEWHEEL:
                        self._log_offset = max(0, self._log_offset - event.y * 3)

            if (self.screen_id == self.SCREEN_MAIN and self.auto_play
                    and self.state == self.ST_SIM and not self._busy):
                now = pygame.time.get_ticks()
                if now - self._last_step_t >= self.play_ms:
                    self._do_step()
                    self._last_step_t = now

            surf = self.window
            if self.screen_id == self.SCREEN_OPEN:
                self._draw_open_screen(surf)
            elif self.screen_id == self.SCREEN_GRID:
                self._draw_grid_select(surf)
            else:
                self._draw_main(surf)

            pygame.display.flip()

    # runs dis part
    def _restore_view_state(self):
        for tag, btn in self.btns.items():
            if tag.startswith('v_'):
                btn.active = (tag == f'v_{self.view}')
        self._refresh_btn_states()
        if self.auto_play:
            self.btns['playpause'].label = 'PAUSE'
            self.btns['playpause'].active = True

    # input handling

    # mutates da genes
    def _grid_hit(self, pos) -> int | None:
        """Return node_id if click is within the city grid, else None."""
        x, y = pos
        col = (x - self.GRID_OFFSET_X) // self.CELL_SIZE
        row = (y - self.GRID_OFFSET_Y) // self.CELL_SIZE
        if 0 <= row < self.graph.rows and 0 <= col < self.graph.cols:
            return int(row * self.graph.cols + col)
        return None

    # drws the ui to screen
    def _handle_click(self, pos):
        # Check settings popup interaction
        if self._show_settings:
            self._handle_settings_click(pos)
            return

        # Check popup interaction first
        if self._popup_node is not None:
            for rect, action in self._popup_items:
                if rect.collidepoint(pos):
                    self._handle_popup_action(action)
                    return
            self._popup_node = None
            self._popup_items = []
            return

        for tag, btn in self.btns.items():
            if not btn.hit(pos):
                continue
            if   tag == 'setup':     self._run_setup()
            elif tag == 'roads':     self._run_roads()
            elif tag == 'crime':     self._run_crime()
            elif tag == 'ambu':      self._run_ambu()
            elif tag == 'run_all':   self._run_all()
            elif tag == 'step':
                if self.state == self.ST_AMBU:
                    self._start_sim()
                else:
                    self._do_step()
            elif tag == 'playpause':
                if self.state == self.ST_AMBU:
                    self._start_sim()
                self._toggle_play()
            elif tag == 'reset':     self._do_reset()
            elif tag.startswith('v_'):
                self._set_view(tag[2:])
            return

        # Grid click — open popup or handle bulk selection
        if self.state != self.ST_INIT and not self._busy:
            nid = self._grid_hit(pos)
            if nid is not None:
                if self._bulk_mode:
                    if nid in self._bulk_selection:
                        self._bulk_selection.remove(nid)
                    else:
                        self._bulk_selection.append(nid)
                    return
                self._show_popup(nid)

    # finds shortst path
    def _handle_key(self, key):
        if key == pygame.K_ESCAPE:
            if self._show_settings:
                self._show_settings = False
                self._run_all_after_settings = False
                return
            self._popup_node = None
            self._popup_items = []
            if self._bulk_mode:
                self._bulk_mode = False
                self._bulk_selection = []
                self._add_log("Bulk mode cancelled.", 'info')
            return

        # Bulk mode captures type keys before normal bindings
        if self._bulk_mode:
            type_keys = {
                pygame.K_h: HOSPITAL, pygame.K_s: SCHOOL,
                pygame.K_i: INDUSTRIAL, pygame.K_p: POWER_PLANT,
                pygame.K_d: AMBULANCE_DEPOT, pygame.K_e: EMPTY,
                pygame.K_r: RESIDENTIAL,
            }
            if key in type_keys:
                self._apply_bulk_type(type_keys[key])
                return
            if key == pygame.K_b:
                self._toggle_bulk_mode()
                return

        if key == pygame.K_SPACE:
            if self.state == self.ST_AMBU:
                self._start_sim()
            self._toggle_play()
        elif key == pygame.K_RIGHT:
            if self.state == self.ST_AMBU:
                self._start_sim()
            else:
                self._do_step()
        elif key == pygame.K_r:
            self._do_reset()
        elif key == pygame.K_1: self._set_view('layout')
        elif key == pygame.K_2: self._set_view('roads')
        elif key == pygame.K_3: self._set_view('coverage')
        elif key == pygame.K_4: self._set_view('heatmap')
        elif key == pygame.K_f or key == pygame.K_F11:
            self._toggle_fullscreen()
        elif key == pygame.K_b:
            self._toggle_bulk_mode()

    # finds shortst path
    def _show_popup(self, node_id: int):
        """Show type-selection popup for a grid node."""
        self._popup_node = node_id
        self._popup_items = []
        node = self.graph.nodes[node_id]

        s = self.S
        CS = self.CELL_SIZE
        cx = self.GRID_OFFSET_X + node.col * CS + CS // 2
        cy = self.GRID_OFFSET_Y + node.row * CS

        types = [EMPTY, RESIDENTIAL, HOSPITAL, SCHOOL, INDUSTRIAL, POWER_PLANT, AMBULANCE_DEPOT]
        bw = int(28 * s)
        bh = int(24 * s)
        gap = int(3 * s)
        total_w = len(types) * (bw + gap) - gap + (bw + gap) + bw  # types + CLOSE + OPEN
        start_x = cx - total_w // 2

        # Place popup above or below based on row
        if node.row < 6:
            py = cy + CS + int(4 * s)
        else:
            py = cy - bh - int(4 * s)

        for i, t in enumerate(types):
            rect = pygame.Rect(start_x + i * (bw + gap), py, bw, bh)
            self._popup_items.append((rect, ('type', t)))

        # Close/Open button
        close_x = start_x + len(types) * (bw + gap)
        if node.accessible:
            rect = pygame.Rect(close_x, py, bw + int(10 * s), bh)
            self._popup_items.append((rect, ('close',)))
        else:
            rect = pygame.Rect(close_x, py, bw + int(10 * s), bh)
            self._popup_items.append((rect, ('open',)))

    # loads the svved data
    def _handle_popup_action(self, action):
        """Process a popup button click."""
        node_id = self._popup_node
        self._popup_node = None
        self._popup_items = []

        if self.mutation_mgr is None:
            self.mutation_mgr = MutationManager(self.graph, self.sa, self.router, self.sim)

        self.mutation_mgr.sa = self.sa
        self.mutation_mgr.router = self.router
        self.mutation_mgr.sim = self.sim

        if action[0] == 'close':
            results = self.mutation_mgr.close_node(node_id)
            for r in results:
                self._add_log(f"MUTATION: {r}", 'warn')

        elif action[0] == 'open':
            results = self.mutation_mgr.open_node(node_id)
            for r in results:
                self._add_log(f"MUTATION: {r}", 'ok')

        elif action[0] == 'type':
            new_type = action[1]
            valid, reason = self.mutation_mgr.validate_type_change(node_id, new_type)
            if not valid:
                self._add_log(f"REJECTED: {reason}", 'err')
            else:
                results = self.mutation_mgr.apply_type_change(node_id, new_type)
                for r in results:
                    self._add_log(f"MUTATION: {r}", 'ok')

    # astar main loop
    def _toggle_bulk_mode(self):
        """Toggle bulk mutation mode. Press B again to apply, ESC to cancel."""
        if not self._bulk_mode:
            self._bulk_mode = True
            self._bulk_selection = []
            self._add_log("BULK MODE: Click nodes to select, then press a type key (H/S/I/P/D/R/E) to apply, ESC to cancel.", 'info')
        else:
            self._bulk_mode = False
            self._bulk_selection = []
            self._add_log("Bulk mode exited.", 'info')

    # crososver logic
    def _apply_bulk_type(self, new_type: str):
        """Apply bulk type change to selected nodes."""
        if not self._bulk_selection:
            self._add_log("No nodes selected for bulk change.", 'warn')
            return

        if self.mutation_mgr is None:
            self.mutation_mgr = MutationManager(self.graph, self.sa, self.router, self.sim)

        self.mutation_mgr.sa = self.sa
        self.mutation_mgr.router = self.router
        self.mutation_mgr.sim = self.sim

        changes = {nid: new_type for nid in self._bulk_selection}
        valid, results = self.mutation_mgr.bulk_type_change(changes)
        if not valid:
            for r in results:
                self._add_log(f"BULK REJECTED: {r}", 'err')
        else:
            for r in results:
                self._add_log(f"BULK: {r}", 'ok')

        self._bulk_mode = False
        self._bulk_selection = []

    # upddates the stte
    def _toggle_fullscreen(self):
        self.is_fullscreen = not self.is_fullscreen
        if self.is_fullscreen:
            self.window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.window = pygame.display.set_mode((1280, 800), pygame.RESIZABLE)
        self.W, self.H = self.window.get_size()
        self._rebuild_layout()
        self._build_buttons()
        self._restore_view_state()

    # settings popup

    # does the main logic thing
    def _settings_layout(self):
        """Compute rects for the settings popup elements."""
        s = self.S
        pw = int(520 * s)
        items = list(self._settings_counts.keys())
        row_h = int(42 * s)
        ph = int(80 * s) + len(items) * row_h + int(60 * s)
        px = (self.W - pw) // 2
        py = (self.H - ph) // 2
        return px, py, pw, ph, items, row_h

    # drws the ui to screen
    def _draw_settings_popup(self, surf):
        """Draw modal settings popup with +/- controls for each node type count."""
        s = self.S
        # Dim background
        dim = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 160))
        surf.blit(dim, (0, 0))

        px, py, pw, ph, items, row_h = self._settings_layout()
        panel = pygame.Rect(px, py, pw, ph)

        gfx.aa_filled_rounded_rect(surf, C_PANEL, panel, int(10 * s))
        pygame.draw.rect(surf, C_ACCENT, panel, max(1, int(2 * s)), border_radius=int(10 * s))
        gfx.aa_corner_brackets(surf, C_ACCENT,
            (panel.left + int(6*s), panel.top + int(6*s),
             panel.width - int(12*s), panel.height - int(12*s)),
            length=int(14*s), width=max(1, int(2*s)))

        # Title
        gfx.draw_text(surf, "[ CITY CONFIGURATION ]", self.f_l, C_ACCENT,
                      px + pw // 2, py + int(20 * s), 'midtop')

        total_used = sum(self._settings_counts.values())
        total_avail = self.graph.rows * self.graph.cols
        gfx.draw_text(surf, f"Total: {total_used} / {total_avail} nodes",
                      self.f_mono, C_TEXT_DIM,
                      px + pw // 2, py + int(52 * s), 'midtop')

        # Rows for each type
        row_y = py + int(80 * s)
        btn_w = int(32 * s)
        btn_h = int(28 * s)
        name_map = {
            HOSPITAL: 'Hospitals', SCHOOL: 'Schools',
            INDUSTRIAL: 'Industrial', POWER_PLANT: 'Power Plants',
            AMBULANCE_DEPOT: 'Ambulance Depots', RESIDENTIAL: 'Residential',
        }

        for i, loc_type in enumerate(items):
            y = row_y + i * row_h
            # Color swatch
            col = TYPE_COLORS[loc_type]
            swatch = pygame.Rect(px + int(20 * s), y + int(6 * s), int(16 * s), int(16 * s))
            pygame.draw.rect(surf, col, swatch)
            pygame.draw.rect(surf, C_BORDER, swatch, 1)

            # Label
            gfx.draw_text(surf, name_map.get(loc_type, loc_type), self.f_m, C_TEXT_BRIGHT,
                          px + int(44 * s), y + int(4 * s))

            # Count
            count = self._settings_counts[loc_type]
            count_x = px + pw - int(120 * s)
            gfx.draw_text(surf, str(count), self.f_bm, C_ACCENT,
                          count_x + int(24 * s), y + int(4 * s), 'midtop')

            # - button
            minus_rect = pygame.Rect(count_x - btn_w - int(8 * s), y + int(2 * s), btn_w, btn_h)
            gfx.aa_filled_rounded_rect(surf, C_BTN, minus_rect, int(4 * s))
            pygame.draw.rect(surf, C_BORDER, minus_rect, 1, border_radius=int(4 * s))
            gfx.draw_text(surf, "-", self.f_bm, C_TEXT_BRIGHT,
                          minus_rect.centerx, minus_rect.centery, 'center')

            # + button
            plus_rect = pygame.Rect(count_x + int(52 * s), y + int(2 * s), btn_w, btn_h)
            gfx.aa_filled_rounded_rect(surf, C_BTN, plus_rect, int(4 * s))
            pygame.draw.rect(surf, C_BORDER, plus_rect, 1, border_radius=int(4 * s))
            gfx.draw_text(surf, "+", self.f_bm, C_TEXT_BRIGHT,
                          plus_rect.centerx, plus_rect.centery, 'center')

        # Confirm / Cancel buttons
        btn_y = row_y + len(items) * row_h + int(14 * s)
        confirm_rect = pygame.Rect(px + pw // 2 - int(130 * s), btn_y, int(120 * s), int(36 * s))
        cancel_rect = pygame.Rect(px + pw // 2 + int(10 * s), btn_y, int(120 * s), int(36 * s))

        gfx.aa_filled_rounded_rect(surf, C_BTN_ACTIVE, confirm_rect, int(5 * s))
        gfx.draw_text(surf, "GENERATE", self.f_b, C_BG_DEEP,
                      confirm_rect.centerx, confirm_rect.centery, 'center')

        gfx.aa_filled_rounded_rect(surf, C_BTN, cancel_rect, int(5 * s))
        pygame.draw.rect(surf, C_BORDER, cancel_rect, 1, border_radius=int(5 * s))
        gfx.draw_text(surf, "CANCEL", self.f_b, C_TEXT_BRIGHT,
                      cancel_rect.centerx, cancel_rect.centery, 'center')

    # finds shortst path
    def _handle_settings_click(self, pos):
        """Handle clicks on the settings popup."""
        s = self.S
        px, py, pw, ph, items, row_h = self._settings_layout()

        btn_w = int(32 * s)
        btn_h = int(28 * s)
        row_y = py + int(80 * s)

        total_avail = self.graph.rows * self.graph.cols

        for i, loc_type in enumerate(items):
            y = row_y + i * row_h
            count_x = px + pw - int(120 * s)

            minus_rect = pygame.Rect(count_x - btn_w - int(8 * s), y + int(2 * s), btn_w, btn_h)
            plus_rect = pygame.Rect(count_x + int(52 * s), y + int(2 * s), btn_w, btn_h)

            if minus_rect.collidepoint(pos):
                if self._settings_counts[loc_type] > 1:
                    self._settings_counts[loc_type] -= 1
                return
            if plus_rect.collidepoint(pos):
                total_used = sum(self._settings_counts.values())
                if total_used < total_avail:
                    self._settings_counts[loc_type] += 1
                return

        # Confirm / Cancel buttons
        btn_y = row_y + len(items) * row_h + int(14 * s)
        confirm_rect = pygame.Rect(px + pw // 2 - int(130 * s), btn_y, int(120 * s), int(36 * s))
        cancel_rect = pygame.Rect(px + pw // 2 + int(10 * s), btn_y, int(120 * s), int(36 * s))

        if confirm_rect.collidepoint(pos):
            self._confirm_setup()
            return
        if cancel_rect.collidepoint(pos):
            self._show_settings = False
            self._run_all_after_settings = False
            return

    # workflow actions

    # astar main loop
    def _run_in_thread(self, fn, *args):
        self._busy = True
        self._refresh_btn_states()

        # initlizes everything
        def wrapper():
            try:
                fn(*args)
            finally:
                self._busy = False
                self._refresh_btn_states()

        threading.Thread(target=wrapper, daemon=True).start()

    # drws the ui to screen
    def _run_setup(self):
        self._show_settings = True
        self._settings_counts = dict(REQUIRED_COUNTS)

    # drws the ui to screen
    def _confirm_setup(self):
        """Called when user confirms settings and starts CSP or full pipeline."""
        self._show_settings = False

        if self._run_all_after_settings:
            self._run_all_after_settings = False
            _play_voice('run_all')
            self._do_run_all()
            return

        _play_voice('setup')

        counts = dict(self._settings_counts)

        # initlizes everything
        def _go():
            self._status = "Running CSP layout planner…"
            for k, v in counts.items():
                REQUIRED_COUNTS[k] = v
            self.csp = CityLayoutCSP(self.graph)
            ok, _, violations = self.csp.solve()
            if ok:
                self._add_log("CSP: valid city layout found.", 'ok')
            else:
                for v in violations[:5]:
                    self._add_log(f"CSP violation: {v[0]} @ node {v[1]}", 'warn')
                self._add_log("CSP: min-conflicts repair applied.", 'warn')
            for msg in self.csp.conflict_log[-3:]:
                self._add_log(msg, 'info')
            self.mutation_mgr = MutationManager(self.graph)
            self.state  = self.ST_LAYOUT
            self._status = "LAYOUT ready · build roads next."
        self._run_in_thread(_go)

    # astar main loop
    def _run_roads(self):
        _play_voice('roads')
        # gnerates random stuff
        def _go():
            self._status = "Running GA road optimiser…"
            self.ga = RoadNetworkGA(self.graph)
            chrom, fitness = self.ga.evolve()
            total_cost = self.ga.apply_to_graph()
            self._ga_cost = total_cost
            n_roads = sum(chrom)
            self._add_log(
                f"GA: {n_roads} roads, cost={total_cost:.1f}, "
                f"fitness={fitness:.2f}", 'ok'
            )
            if self.graph.primary_hospital_id and self.graph.ambulance_depot_ids:
                paths = self.graph.edge_independent_paths(
                    self.graph.primary_hospital_id,
                    self.graph.ambulance_depot_ids[0]
                )
                self._ga_paths = paths
                self._add_log(
                    f"GA: {paths} independent path(s) hospital ↔ depot.", 'ok'
                )
            self.state   = self.ST_ROADS
            self._status = "ROADS built · predict crime next."
        self._run_in_thread(_go)

    # calcs the fitness stuff
    def _run_crime(self):
        _play_voice('crime')
        # drws the ui to screen
        def _go():
            self._status = "Running K-Means + Random Forest…"
            self.ml = CrimeRiskML(self.graph)
            risks  = self.ml.run()
            counts = {'High': 0, 'Medium': 0, 'Low': 0}
            for r in risks.values():
                counts[r] += 1
            self._add_log(
                f"ML: H={counts['High']}  M={counts['Medium']}  "
                f"L={counts['Low']} nodes.", 'ok'
            )
            self._add_log(
                f"ML: {len(self.graph.police_positions)} police deployed "
                f"to highest-risk nodes: {self.graph.police_positions}", 'ok'
            )
            self.state   = self.ST_CRIME
            self._status = "CRIME predicted · place ambulances next."
        self._run_in_thread(_go)

    # astar main loop
    def _run_ambu(self):
        _play_voice('ambu')
        # sim steps forward
        def _go():
            self._status = "Running Simulated Annealing…"
            self.sa = AmbulanceSA(self.graph)
            positions = self.sa.optimise()
            self._add_log(f"SA: ambulances at {positions}", 'ok')
            self.state  = self.ST_AMBU
            self._status = "READY · press STEP or PLAY to simulate."
            self._refresh_btn_states()
        self._run_in_thread(_go)

    # runs dis part
    def _run_all(self):
        self._show_settings = True
        self._settings_counts = dict(REQUIRED_COUNTS)
        self._run_all_after_settings = True

    # trains the nural net
    def _do_run_all(self):
        """Execute full pipeline after settings confirmed."""
        counts = dict(self._settings_counts)

        # check if dnne
        def _go():
            for k, v in counts.items():
                REQUIRED_COUNTS[k] = v

            self._status = "[1/4] CSP layout…"
            self.csp = CityLayoutCSP(self.graph)
            _, _, violations = self.csp.solve()
            self._add_log("CSP done" + (" (with violations)" if violations else ""), 'ok')
            self.mutation_mgr = MutationManager(self.graph)
            self.state = self.ST_LAYOUT

            self._status = "[2/4] GA road network…"
            self.ga = RoadNetworkGA(self.graph)
            chrom, _ = self.ga.evolve()
            cost = self.ga.apply_to_graph()
            self._ga_cost = cost
            if self.graph.primary_hospital_id and self.graph.ambulance_depot_ids:
                self._ga_paths = self.graph.edge_independent_paths(
                    self.graph.primary_hospital_id,
                    self.graph.ambulance_depot_ids[0])
            self._add_log(f"GA done — {sum(chrom)} roads, cost={cost:.1f}", 'ok')
            self.state = self.ST_ROADS

            self._status = "[3/4] ML crime prediction…"
            self.ml = CrimeRiskML(self.graph)
            self.ml.run()
            self._add_log("ML done.", 'ok')
            self._add_log(
                f"ML: {len(self.graph.police_positions)} police deployed "
                f"to highest-risk nodes: {self.graph.police_positions}", 'ok'
            )
            self.state = self.ST_CRIME

            self._status = "[4/4] SA ambulance placement…"
            self.sa = AmbulanceSA(self.graph)
            pos = self.sa.optimise()
            self._add_log(f"SA done — ambulances at {pos}", 'ok')
            self.state   = self.ST_AMBU
            self._status = "READY · press STEP or PLAY."
            self._refresh_btn_states()

        self._run_in_thread(_go)

    # fxs bugs mostly
    def _start_sim(self):
        if self.sa is None:
            return
        self.router = AStarRouter(self.graph)
        self.sim    = Simulation(self.graph, self.sa, self.router)
        self._initial_civilians = len(self.sim.civilians)
        self.state  = self.ST_SIM
        self._status = "LIVE · simulation in progress."
        self._refresh_btn_states()
        for ev in self.sim.log:
            self._add_log(str(ev), ev.level)

    # chcks the rules
    def _do_step(self):
        if self.state == self.ST_AMBU:
            self._start_sim()
            return
        if self.sim is None or self.sim.complete:
            return
        prev_log_len = len(self.sim.log)
        more = self.sim.advance()
        for ev in self.sim.log[prev_log_len:]:
            self._add_log(str(ev), ev.level)
        if not more:
            self.state   = self.ST_DONE
            self.auto_play = False
            self.btns['playpause'].label  = 'PLAY'
            self.btns['playpause'].active = False
            self._status = "MISSION CLEAR · simulation complete."
            self._refresh_btn_states()

    # fxs bugs mostly
    def _toggle_play(self):
        if self.state not in (self.ST_SIM,):
            return
        self.auto_play = not self.auto_play
        self.btns['playpause'].label  = 'PAUSE' if self.auto_play else 'PLAY'
        self.btns['playpause'].active = self.auto_play
        self._last_step_t = pygame.time.get_ticks()

    # initlizes everything
    def _set_view(self, view: str):
        self.view = view
        if view == 'heatmap':
            _play_voice('heatmap')
        elif view == 'roads':
            _play_voice('road_view')
        for tag, btn in self.btns.items():
            if tag.startswith('v_'):
                btn.active = (tag == f'v_{view}')

    # does the main logic thing
    def _do_reset(self):
        _play_voice('reset')
        self.auto_play = False
        self.graph = CityGraph()
        self.csp = self.ga = self.sa = self.router = self.ml = self.sim = None
        self.mutation_mgr = None
        self.state = self.ST_INIT
        self._status = "STANDBY · press SETUP CITY to begin."
        self._log = []
        self._log_offset = 0
        self._ga_cost = self._ga_paths = None
        self._initial_civilians = 0
        self._popup_node = None
        self._popup_items = []
        self._bulk_mode = False
        self._bulk_selection = []
        self._add_log("System reset.", 'info')
        self.btns['playpause'].label  = 'PLAY'
        self.btns['playpause'].active = False
        self._set_view('layout')
        self._refresh_btn_states()

    # logging

    # calcs the fitness stuff
    def _add_log(self, msg: str, level: str = 'info'):
        self._log.append({
            'msg':   msg,
            'level': level,
            'ts':    pygame.time.get_ticks(),
        })
        self._log_offset = 0

    # scanline overlay (crt feel)

    # check if dnne
    def _draw_scanlines(self, surf):
        if not hasattr(self, '_scanline_surf'):
            s = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
            step = max(2, int(3 * self.S))
            for y in range(0, self.H, step):
                pygame.draw.line(s, (0, 0, 0, 18),
                                 (0, y), (self.W, y), 1)
            self._scanline_surf = s
        surf.blit(self._scanline_surf, (0, 0))

    #  BOOT / OPENING SCREEN

    # trains the nural net
    def _draw_open_screen(self, surf):
        gfx.vgradient(surf, (0, 0, self.W, self.H), C_BG_TOP, C_BG_BOT)

        t = (pygame.time.get_ticks() - self._open_t0) / 1000.0
        s = self.S
        cx = self.W // 2

    # radar grid
        radar_cy = int(320 * s)
        radar_r = int(200 * s)

        for rr in (radar_r, int(radar_r * 0.66), int(radar_r * 0.33)):
            pygame.draw.circle(surf, C_BORDER_SOFT, (cx, radar_cy), rr, max(1, int(s)))
        pygame.draw.line(surf, C_BORDER_SOFT,
                         (cx - radar_r, radar_cy), (cx + radar_r, radar_cy), 1)
        pygame.draw.line(surf, C_BORDER_SOFT,
                         (cx, radar_cy - radar_r), (cx, radar_cy + radar_r), 1)

        # sweep
        sweep_a = (t * 1.4) % (2 * math.pi)
        sweep_surf = pygame.Surface((radar_r * 2, radar_r * 2), pygame.SRCALPHA)
        for i in range(36):
            ang = sweep_a - i * 0.04
            alpha = max(0, 130 - i * 5)
            ex = radar_r + math.cos(ang) * radar_r
            ey = radar_r + math.sin(ang) * radar_r
            pygame.draw.line(sweep_surf, (*C_ACCENT, alpha),
                             (radar_r, radar_r), (int(ex), int(ey)), max(1, int(2*s)))
        surf.blit(sweep_surf, (cx - radar_r, radar_cy - radar_r))

        # blips
        for i, (bx, by) in enumerate([(-90, -40), (60, 80), (130, -110), (-150, 100)]):
            phase = (t + i * 0.5) % 2.0
            blip_a = max(0, 1.0 - phase) * 255
            pygame.draw.circle(surf,
                               (*C_ACCENT_2, int(blip_a)),
                               (cx + int(bx * s), radar_cy + int(by * s)), max(3, int(4 * s)))

        # central hex
        hr = int(28 * s)
        gfx.draw_hex(surf, C_BG_DEEP, cx, radar_cy, hr)
        gfx.draw_hex(surf, C_ACCENT, cx, radar_cy, hr, width=max(1, int(2*s)))
        gfx.draw_hex(surf, C_ACCENT_2, cx, radar_cy, hr // 2, width=max(1, int(2*s)))

        # corner brackets around radar
        gfx.aa_corner_brackets(surf, C_BORDER,
            (cx - radar_r - int(18*s), radar_cy - radar_r - int(18*s),
             radar_r * 2 + int(36*s), radar_r * 2 + int(36*s)),
            length=int(20*s), width=max(1, int(2*s)))

    # title
        title_y = int(580 * s)
        gfx.draw_text_shadow(surf, "C I T Y M I N D", self.f_h, C_ACCENT,
                      cx, title_y, 'center', (0, 40, 60), int(3*s))
        gfx.draw_text(surf, "URBAN  INTELLIGENCE  SYSTEM",
                      self.f_h2, C_ACCENT_2, cx, title_y + int(58 * s), 'center')

        # divider
        div_y = title_y + int(98 * s)
        pygame.draw.line(surf, C_DIVIDER,
                         (cx - int(240*s), div_y), (cx + int(240*s), div_y), 1)

    # feature highlights
        features = [
            "CSP layout  ·  GA road optimisation  ·  SA ambulance placement",
            "A* dynamic routing  ·  K-Means + Random-Forest crime prediction",
        ]
        feat_y = div_y + int(22 * s)
        for i, line in enumerate(features):
            gfx.draw_text(surf, line, self.f_m, C_TEXT_DIM,
                          cx, feat_y + i * int(22 * s), 'center')

    # pipeline preview as hex chips
        gap = int(130 * s)
        pip_y = int(770 * s)
        sx = cx - (len(PIPELINE_STAGES) - 1) * gap // 2
        hr2 = int(24 * s)
        for i, (label, tag) in enumerate(PIPELINE_STAGES):
            x = sx + i * gap
            gfx.draw_hex(surf, C_PANEL_HEAD, x, pip_y, hr2)
            gfx.draw_hex(surf, C_ACCENT, x, pip_y, hr2, width=max(1, int(2*s)))
            gfx.draw_text(surf, tag, self.f_b, C_ACCENT_2, x, pip_y, 'center')
            gfx.draw_text(surf, label, self.f_xs, C_TEXT_DIM,
                          x, pip_y + int(36*s), 'center')
            if i < len(PIPELINE_STAGES) - 1:
                pygame.draw.line(surf, C_BORDER_SOFT,
                                 (x + hr2 + 2, pip_y), (x + gap - hr2 - 2, pip_y), max(1, int(2*s)))

    # prompt
        cursor = "_" if int(t * 2) % 2 == 0 else " "
        prompt_y = int(845 * s)
        gfx.draw_text(surf, f"> TAP TO INITIALISE {cursor}",
                      self.f_mono_l, C_ACCENT_3, cx, prompt_y, 'center')

        # footer
        status_y = self.H - int(30 * s)
        pygame.draw.line(surf, C_BORDER_SOFT,
                         (int(40*s), status_y - int(12*s)), (self.W - int(40*s), status_y - int(12*s)), 1)
        gfx.draw_text(surf, "AI SEMESTER PROJECT  ·  DEPT. OF COMPUTER SCIENCE",
                      self.f_mono, C_TEXT_MUTE, int(40*s), status_y, 'midleft')
        gfx.draw_text(surf, "v1.0  ·  DISPATCH BUILD",
                      self.f_mono, C_TEXT_MUTE, self.W - int(40*s), status_y, 'midright')

    #  GRID SIZE SELECTION SCREEN

    # check if dnne
    def _draw_grid_select(self, surf):
        gfx.vgradient(surf, (0, 0, self.W, self.H), C_BG_TOP, C_BG_BOT)
        s = self.S
        cx = self.W // 2
        t  = (pygame.time.get_ticks() - self._open_t0) / 1000.0

        title_y = int(160 * s)
        gfx.draw_text_shadow(surf, "SELECT GRID SIZE", self.f_h, C_ACCENT,
                      cx, title_y, 'center', (0, 40, 60), int(3*s))
        gfx.draw_text(surf, "Choose city grid dimensions  ·  10×10 to 20×20 supported",
                      self.f_m, C_TEXT_DIM, cx, title_y + int(65 * s), 'center')

    # preset boxes
        box_w = int(200 * s)
        box_h = int(160 * s)
        gap   = int(30 * s)
        total_w = len(self.GRID_OPTIONS) * box_w + (len(self.GRID_OPTIONS) - 1) * gap
        start_x = cx - total_w // 2
        box_y = int(290 * s)

        mouse = pygame.mouse.get_pos()
        self._grid_select_rects = []

        for i, (rows, cols) in enumerate(self.GRID_OPTIONS):
            bx = start_x + i * (box_w + gap)
            rect = pygame.Rect(bx, box_y, box_w, box_h)
            self._grid_select_rects.append((rect, rows, cols))

            hovered = rect.collidepoint(mouse)
            border_col = C_ACCENT if hovered else C_BORDER
            fill_col   = (25, 60, 80) if hovered else C_BG_DEEP

            pygame.draw.rect(surf, fill_col, rect, border_radius=int(8*s))
            pygame.draw.rect(surf, border_col, rect, width=max(1, int(2*s)), border_radius=int(8*s))

            label = f"{rows} × {cols}"
            gfx.draw_text(surf, label, self.f_t, C_ACCENT if hovered else C_TEXT,
                          rect.centerx, rect.centery - int(18*s), 'center')
            gfx.draw_text(surf, f"{rows * cols} nodes", self.f_s, C_TEXT_DIM,
                          rect.centerx, rect.centery + int(24*s), 'center')

    # divider + "or"
        div_y = box_y + box_h + int(32 * s)
        dw = int(240 * s)
        pygame.draw.line(surf, C_DIVIDER, (cx - dw, div_y), (cx - int(30*s), div_y), 1)
        pygame.draw.line(surf, C_DIVIDER, (cx + int(30*s), div_y), (cx + dw, div_y), 1)
        gfx.draw_text(surf, "OR ENTER CUSTOM SIZE", self.f_mono_b, C_TEXT_DIM, cx, div_y, 'center')

    # custom size text input
        inp_w = int(260 * s)
        inp_h = int(48 * s)
        inp_x = cx - inp_w // 2
        inp_y = div_y + int(22 * s)
        inp_rect = pygame.Rect(inp_x, inp_y, inp_w, inp_h)
        self._custom_inp_rect = inp_rect

        inp_hovered = inp_rect.collidepoint(mouse)
        inp_border  = C_ACCENT if self._custom_size_active else (C_BORDER_SOFT if not inp_hovered else C_BORDER)
        pygame.draw.rect(surf, C_BG_DEEP, inp_rect, border_radius=int(6*s))
        pygame.draw.rect(surf, inp_border, inp_rect, width=max(1, int(2*s)), border_radius=int(6*s))

        display_text = self._custom_size_text
        if self._custom_size_active:
            cursor = "_" if int(t * 2) % 2 == 0 else " "
            display_text += cursor
        placeholder = "e.g.  14" if not self._custom_size_text else ""
        gfx.draw_text(surf,
                      display_text if display_text.strip("_ ") else placeholder,
                      self.f_mono_l,
                      C_ACCENT if self._custom_size_active else C_TEXT_MUTE,
                      inp_x + int(14*s), inp_rect.centery, 'midleft')

        # GO button
        go_w = int(80 * s)
        go_rect = pygame.Rect(inp_x + inp_w + int(10*s), inp_y, go_w, inp_h)
        self._custom_go_rect = go_rect
        go_hov = go_rect.collidepoint(mouse)
        pygame.draw.rect(surf, C_ACCENT if go_hov else C_PANEL_HEAD, go_rect, border_radius=int(6*s))
        gfx.draw_text(surf, "GO", self.f_b, C_BG_DEEP if go_hov else C_ACCENT,
                      go_rect.centerx, go_rect.centery, 'center')

        if self._custom_size_error:
            gfx.draw_text(surf, self._custom_size_error, self.f_s, C_LOG_ERR,
                          cx, inp_y + inp_h + int(14*s), 'center')

    # bottom hint
        hint_y = self.H - int(50 * s)
        gfx.draw_text(surf, "CLICK A PRESET  or  TYPE A NUMBER (10–20) AND PRESS GO / ENTER",
                      self.f_mono, C_TEXT_MUTE, cx, hint_y, 'center')

    # astar main loop
    def _handle_grid_select_click(self, pos):
        if not hasattr(self, '_grid_select_rects'):
            return
        # preset boxes
        for rect, rows, cols in self._grid_select_rects:
            if rect.collidepoint(pos):
                self._apply_grid_size(rows, cols)
                return
        # custom input box → activate
        if hasattr(self, '_custom_inp_rect') and self._custom_inp_rect.collidepoint(pos):
            self._custom_size_active = True
            return
        # GO button
        if hasattr(self, '_custom_go_rect') and self._custom_go_rect.collidepoint(pos):
            self._submit_custom_size()
            return
        # click outside → deactivate input
        self._custom_size_active = False

    # gnerates random stuff
    def _handle_custom_size_key(self, event):
        if event.key == pygame.K_RETURN or event.key == pygame.K_KP_ENTER:
            self._submit_custom_size()
        elif event.key == pygame.K_BACKSPACE:
            self._custom_size_text = self._custom_size_text[:-1]
            self._custom_size_error = ""
        elif event.unicode.isdigit() and len(self._custom_size_text) < 2:
            self._custom_size_text += event.unicode
            self._custom_size_error = ""
        elif event.key == pygame.K_ESCAPE:
            self._custom_size_active = False
            self._custom_size_text = ""
            self._custom_size_error = ""

    # crososver logic
    def _submit_custom_size(self):
        try:
            n = int(self._custom_size_text.strip())
        except ValueError:
            self._custom_size_error = "Enter a number between 10 and 20."
            return
        if not (10 <= n <= 20):
            self._custom_size_error = f"{n} is out of range. Choose 10–20."
            return
        self._custom_size_active = False
        self._custom_size_text   = ""
        self._custom_size_error  = ""
        self._apply_grid_size(n, n)

    # calcs the fitness stuff
    def _apply_grid_size(self, rows, cols):
        import citymind.constants as _const
        _const.GRID_ROWS = rows
        _const.GRID_COLS = cols
        self.graph = CityGraph(rows, cols)
        self._rebuild_layout()
        self._build_buttons()
        self._add_log(f"System online. Grid {rows}×{cols} · {rows*cols} nodes.", 'info')
        self.screen_id = self.SCREEN_MAIN

    #  MAIN DASHBOARD

    # finds shortst path
    def _draw_main(self, surf):
        gfx.vgradient(surf, (0, 0, self.W, self.H), C_BG_TOP, C_BG_BOT)
        self._draw_top_bar(surf)
        self._draw_grid_card(surf)

        top_h = int(self.CARD_H * 0.50) - int(6 * self.S)
        self._draw_side_panel_top(surf, top_h)
        self._draw_side_panel_bottom(surf, top_h)

        self._draw_status_bar(surf)
        self._draw_scanlines(surf)

        if self._show_settings:
            self._draw_settings_popup(surf)

    # top bar

    # handls inputs
    def _draw_top_bar(self, surf):
        s = self.S
        gfx.vgradient(surf, (0, 0, self.W, self.TOPBAR_H), C_PANEL_HEAD, C_PANEL)
        pygame.draw.line(surf, C_ACCENT_DARK,
                         (0, self.TOPBAR_H), (self.W, self.TOPBAR_H), 1)
        pygame.draw.line(surf, C_ACCENT,
                         (0, self.TOPBAR_H - 1), (self.W, self.TOPBAR_H - 1), 1)

        # hexagon logo
        lx, ly = int(28 * s), self.TOPBAR_H // 2
        for r, a in ((int(24*s), 30), (int(18*s), 70)):
            glow = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            gfx.draw_hex(glow, (*C_ACCENT, a), r, r, r)
            surf.blit(glow, (lx - r, ly - r))
        gfx.draw_hex(surf, C_ACCENT, lx, ly, int(14*s))
        gfx.draw_hex(surf, C_BG_DEEP, lx, ly, int(7*s))

        gfx.draw_text(surf, "CITYMIND", self.f_t, C_TEXT_BRIGHT, int(56*s), int(14*s))
        gfx.draw_text(surf, "DISPATCH CONSOLE",
                      self.f_mono, C_ACCENT_2, int(58*s), int(44*s))

        for tag, btn in self.btns.items():
            if not tag.startswith('v_'):
                btn.draw(surf, self.f_b, s)

    # grid card

    # finds shortst path
    def _draw_grid_card(self, surf):
        s = self.S
        card = pygame.Rect(self.GRID_CARD_X, self.CARD_TOP, self.GRID_CARD_W, self.CARD_H)

        gfx.blit_shadow(surf, card, radius=int(8*s), blur=int(16*s), alpha=80, offset_y=int(4*s))
        gfx.aa_filled_rounded_rect(surf, C_PANEL, card, int(6*s))
        pygame.draw.rect(surf, C_BORDER_SOFT, card, 1, border_radius=int(6*s))

        self._draw_grid(surf)
        self._draw_metrics_strip(surf)
        self._draw_legend_left(surf)

        gfx.aa_corner_brackets(surf, C_ACCENT,
            (card.left + int(4*s), card.top + int(4*s),
             card.width - int(8*s), card.height - int(8*s)),
            length=int(14*s), width=max(1, int(2*s)))

        head_y = card.top + int(6*s)
        gfx.draw_text(surf, f"[ CITY GRID  ·  {self.view.upper()} ]",
                      self.f_b, C_ACCENT_2, card.left + int(22*s), head_y)
        rows, cols = self.graph.rows, self.graph.cols
        gfx.draw_text(surf, f"{rows} × {cols}  ·  {rows*cols} NODES",
                      self.f_mono, C_TEXT_MUTE,
                      card.right - int(22*s), head_y + int(2*s), 'topright')

    # evols the populaton
    def _draw_legend_left(self, surf):
        """Draw the legend on the left side of the grid, inside the grid card."""
        s = self.S
        lx = self.GRID_CARD_X + int(14 * s)
        ly = self.GRID_OFFSET_Y + int(4 * s)
        avail_w = self.GRID_OFFSET_X - self.GRID_CARD_X - int(20 * s)

        if avail_w < int(60 * s):
            return

        gfx.draw_text(surf, "LEGEND", self.f_mono_b, C_ACCENT_DARK, lx, ly)
        ly += int(18 * s)
        pygame.draw.line(surf, C_DIVIDER, (lx, ly), (lx + avail_w, ly), 1)
        ly += int(6 * s)

        icons.draw_legend(surf, lx, ly, avail_w, self.f_xs, C_TEXT_LABEL,
                          show_sim=self.sim is not None)

    # gnerates random stuff
    def _draw_grid(self, surf):
        graph = self.graph
        view  = self.view
        s     = self.S
        CS    = self.CELL_SIZE
        GOX   = self.GRID_OFFSET_X
        GOY   = self.GRID_OFFSET_Y
        GW    = self.GRID_W
        GH    = self.GRID_H

        bg_rect = pygame.Rect(GOX, GOY, GW, GH)
        pygame.draw.rect(surf, C_GRID_BASE, bg_rect)

        for i in range(self.graph.cols + 1):
            x = GOX + i * CS
            pygame.draw.line(surf, C_GRID_LINE, (x, GOY), (x, GOY + GH), 1)
        for i in range(self.graph.rows + 1):
            y = GOY + i * CS
            pygame.draw.line(surf, C_GRID_LINE, (GOX, y), (GOX + GW, y), 1)

        GAP = max(1, int(2 * s))
        for nid, node in graph.nodes.items():
            cx = GOX + node.col * CS
            cy = GOY + node.row * CS
            cell = pygame.Rect(cx + GAP, cy + GAP, CS - GAP * 2, CS - GAP * 2)

            if view == 'heatmap' and self.state in (self.ST_CRIME, self.ST_AMBU, self.ST_SIM, self.ST_DONE):
                base = RISK_COLORS[node.crime_risk]
            else:
                base = TYPE_COLORS[node.location_type]

            pygame.draw.rect(surf, base, cell)
            hi_col = tuple(min(255, c + 25) for c in base)
            pygame.draw.line(surf, hi_col,
                             (cell.left + 1, cell.top), (cell.right - 1, cell.top), 1)

            if not node.accessible:
                # Dark overlay with red X for closed nodes
                overlay = pygame.Surface((cell.width, cell.height), pygame.SRCALPHA)
                overlay.fill((0, 0, 0, 140))
                surf.blit(overlay, cell.topleft)
                lw = max(2, int(3 * s))
                pygame.draw.line(surf, C_LOG_ERR, cell.topleft, cell.bottomright, lw)
                pygame.draw.line(surf, C_LOG_ERR, cell.topright, cell.bottomleft, lw)

            if node.location_type != EMPTY:
                pygame.draw.rect(surf, C_CELL_BORDER, cell, 1)
            else:
                pygame.draw.rect(surf, C_GRID_LINE, cell, 1)

            # Highlight bulk-selected nodes
            if self._bulk_mode and nid in self._bulk_selection:
                pygame.draw.rect(surf, C_ACCENT_GLOW, cell, max(2, int(3 * s)))

            if nid == graph.primary_hospital_id:
                pygame.draw.rect(surf, C_ACCENT_3,
                                 (cx + int(3*s), cy + int(3*s), CS - int(6*s), CS - int(6*s)),
                                 max(1, int(2*s)), border_radius=max(2, int(3*s)))

            if view == 'layout' and self.state in (self.ST_CRIME, self.ST_AMBU, self.ST_SIM, self.ST_DONE):
                risk_col = RISK_COLORS[node.crime_risk]
                overlay = pygame.Surface((CS, CS), pygame.SRCALPHA)
                overlay.fill((*risk_col, 36))
                surf.blit(overlay, (cx, cy))

        # roads
        if view in ('layout', 'roads', 'coverage', 'heatmap'):
            road_emphasis = (view == 'roads')
            for edge in graph.edges.values():
                nu = graph.nodes[edge.u]
                nv = graph.nodes[edge.v]
                ux = GOX + nu.col * CS + CS // 2
                uy = GOY + nu.row * CS + CS // 2
                vx = GOX + nv.col * CS + CS // 2
                vy = GOY + nv.row * CS + CS // 2
                if edge.blocked:
                    col, w = C_ROAD_BLOCK, max(3, int(5*s)) if road_emphasis else max(2, int(3*s))
                else:
                    col = C_ROAD_HI if road_emphasis else C_ROAD
                    w   = max(3, int(5*s)) if road_emphasis else max(2, int(3*s))
                pygame.draw.line(surf, col, (ux, uy), (vx, vy), w)

        # icons
        icon_map = {
            HOSPITAL: 'hospital',
            AMBULANCE_DEPOT: 'depot',
            SCHOOL: 'school',
            POWER_PLANT: 'power',
            INDUSTRIAL: 'factory',
            RESIDENTIAL: 'house',
        }
        icon_size = CS - int(16 * s)
        for nid, node in graph.nodes.items():
            icon_type = icon_map.get(node.location_type)
            if icon_type:
                cx = GOX + node.col * CS + CS // 2
                cy = GOY + node.row * CS + CS // 2
                icons.draw_icon(surf, icon_type, cx, cy, icon_size, color=None)

        # ambulance coverage circles
        if view == 'coverage' and graph.ambulance_positions:
            for pos in graph.ambulance_positions:
                node = graph.nodes[pos]
                cx   = GOX + node.col * CS + CS // 2
                cy   = GOY + node.row * CS + CS // 2
                radius = 3 * CS
                cov_surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
                pygame.draw.circle(cov_surf, (*C_ACCENT, 40), (radius, radius), radius)
                pygame.draw.circle(cov_surf, (*C_ACCENT_2, 130), (radius, radius), radius, max(1, int(2*s)))
                surf.blit(cov_surf, (cx - radius, cy - radius))

        # ambulance markers
        if graph.ambulance_positions:
            marker_r = max(8, int(14 * s))
            for pos in graph.ambulance_positions:
                node = graph.nodes[pos]
                cx   = GOX + node.col * CS + CS // 2
                cy   = GOY + node.row * CS + CS // 2
                pygame.draw.circle(surf, (0, 0, 0), (cx + 1, cy + 1), marker_r)
                pygame.draw.circle(surf, C_AMBULANCE, (cx, cy), marker_r)
                pygame.draw.circle(surf, C_BG_DEEP, (cx, cy), marker_r, max(1, int(2*s)))
                gfx.draw_text(surf, 'A', self.f_b, C_BG_DEEP, cx, cy, 'center')

        # police markers
        if graph.police_positions:
            pm_r = max(6, int(10 * s))
            for pos in graph.police_positions:
                node = graph.nodes[pos]
                px_  = GOX + node.col * CS + CS // 2
                py_  = GOY + node.row * CS + CS // 2
                # offset to top-right corner of cell so they don't overlap ambulances
                px_ += CS // 4
                py_ -= CS // 4
                pygame.draw.circle(surf, (0, 0, 0), (px_ + 1, py_ + 1), pm_r)
                pygame.draw.circle(surf, C_POLICE, (px_, py_), pm_r)
                pygame.draw.circle(surf, C_BG_DEEP, (px_, py_), pm_r, max(1, int(2*s)))
                gfx.draw_text(surf, 'P', self.f_b, C_BG_DEEP, px_, py_, 'center')

        # simulation overlays
        if self.sim:
            if len(self.sim.current_path) > 1:
                pts = []
                for nid in self.sim.current_path:
                    n  = graph.nodes[nid]
                    px = GOX + n.col * CS + CS // 2
                    py = GOY + n.row * CS + CS // 2
                    pts.append((px, py))
                glow_surf = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
                pygame.draw.lines(glow_surf, (*C_TEAM, 80), False, pts, max(4, int(7*s)))
                surf.blit(glow_surf, (0, 0))
                pygame.draw.lines(surf, C_TEAM, False, pts, max(2, int(3*s)))

            civ_r = max(8, int(14 * s))
            for cid in self.sim.civilians:
                node = graph.nodes[cid]
                cx   = GOX + node.col * CS + CS // 2
                cy   = GOY + node.row * CS + CS // 2
                pulse = 1 + 0.18 * math.sin(self._t * 4.0)
                r = int(civ_r * pulse)
                pts = self._diamond(cx, cy, r)
                pygame.draw.polygon(surf, C_CIVILIAN, pts)
                pygame.draw.polygon(surf, C_TEXT_BRIGHT, pts, max(1, int(2*s)))

            for cid in self.sim.rescued:
                node = graph.nodes[cid]
                cx   = GOX + node.col * CS + CS // 2
                cy   = GOY + node.row * CS + CS // 2
                pts  = self._diamond(cx, cy, max(6, int(10*s)))
                pygame.draw.polygon(surf, C_RESCUED, pts)
                pygame.draw.polygon(surf, C_BORDER_SOFT, pts, 1)

            if self.sim.team_pos is not None:
                if getattr(self, '_team_cur_pos', None) != self.sim.team_pos:
                    self._team_old_pos = getattr(self, '_team_cur_pos', self.sim.team_pos)
                    self._team_cur_pos = self.sim.team_pos
                    self._team_anim_t = 0.0

                cur_node = graph.nodes[self._team_cur_pos]
                cx2 = GOX + cur_node.col * CS + CS // 2
                cy2 = GOY + cur_node.row * CS + CS // 2

                if getattr(self, '_team_old_pos', None) is not None and getattr(self, '_team_anim_t', 1.0) < 1.0:
                    old_node = graph.nodes[self._team_old_pos]
                    cx1 = GOX + old_node.col * CS + CS // 2
                    cy1 = GOY + old_node.row * CS + CS // 2
                    tt = self._team_anim_t
                    tt = 1.0 - (1.0 - tt) ** 3
                    cx = cx1 + (cx2 - cx1) * tt
                    cy = cy1 + (cy2 - cy1) * tt
                else:
                    cx, cy = cx2, cy2

                tr = max(10, int(18 * s))
                pts  = [(cx, cy - tr), (cx - int(tr*0.72), cy + int(tr*0.72)), (cx + int(tr*0.72), cy + int(tr*0.72))]
                pygame.draw.polygon(surf, (0, 0, 0),
                                    [(p[0]+1, p[1]+2) for p in pts])
                pygame.draw.polygon(surf, C_TEAM, pts)
                pygame.draw.polygon(surf, C_BG_DEEP, pts, max(1, int(2*s)))

        # Draw mutation popup
        if self._popup_node is not None:
            self._draw_popup(surf)

    # upddates the stte
    def _draw_popup(self, surf):
        """Draw the node type selection popup."""
        s = self.S
        types = [EMPTY, RESIDENTIAL, HOSPITAL, SCHOOL, INDUSTRIAL, POWER_PLANT, AMBULANCE_DEPOT]
        type_labels = {
            EMPTY: 'E', RESIDENTIAL: 'R', HOSPITAL: 'H',
            SCHOOL: 'S', INDUSTRIAL: 'I', POWER_PLANT: 'P',
            AMBULANCE_DEPOT: 'D',
        }
        node = self.graph.nodes[self._popup_node]

        for rect, action in self._popup_items:
            if action[0] == 'type':
                t = action[1]
                col = TYPE_COLORS[t]
                is_current = (node.location_type == t)
                pygame.draw.rect(surf, col, rect)
                if is_current:
                    pygame.draw.rect(surf, C_ACCENT_GLOW, rect, max(2, int(3 * s)))
                else:
                    pygame.draw.rect(surf, C_BORDER, rect, 1)
                label = type_labels.get(t, '?')
                gfx.draw_text(surf, label, self.f_xs, C_TEXT_BRIGHT,
                              rect.centerx, rect.centery, 'center')
            elif action[0] == 'close':
                pygame.draw.rect(surf, C_LOG_ERR, rect)
                pygame.draw.rect(surf, C_BORDER, rect, 1)
                gfx.draw_text(surf, 'X', self.f_xs, C_TEXT_BRIGHT,
                              rect.centerx, rect.centery, 'center')
            elif action[0] == 'open':
                pygame.draw.rect(surf, C_LOG_OK, rect)
                pygame.draw.rect(surf, C_BORDER, rect, 1)
                gfx.draw_text(surf, 'O', self.f_xs, C_TEXT_BRIGHT,
                              rect.centerx, rect.centery, 'center')

        # Node info tooltip
        info_y = self._popup_items[0][0].top - int(16 * s) if self._popup_items else 0
        info_x = self._popup_items[0][0].left if self._popup_items else 0
        info = f"Node {self._popup_node} | {node.location_type} | Pop: {node.population_density}"
        gfx.draw_text(surf, info, self.f_xs, C_TEXT_DIM, info_x, info_y)

    @staticmethod
    # handls inputs
    def _diamond(cx, cy, r):
        return [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]

    # metrics chip strip

    # loads the svved data
    def _draw_metrics_strip(self, surf):
        chips = self._collect_metrics()
        if not chips:
            return
        s = self.S
        gap     = max(3, int(6 * s))
        min_w   = int(70 * s)
        total_w = self.GRID_CARD_W - int(28 * s)
        x0      = self.GRID_CARD_X + int(14 * s)
        y       = self.METRICS_Y
        h       = max(int(52 * s), self.METRICS_H)

        # compute chip width: fit all in one row if possible, else use min width
        n = len(chips)
        ideal_w = (total_w - gap * (n - 1)) / n
        chip_w  = max(min_w, int(ideal_w))

        # if they overflow, clip drawing region
        clip_rect = pygame.Rect(x0, y, total_w, h + int(2 * s))
        surf.set_clip(clip_rect)

        for i, (label, value, accent) in enumerate(chips):
            cx = int(x0 + i * (chip_w + gap))
            rect = pygame.Rect(cx, y, chip_w, h)
            gfx.aa_filled_rounded_rect(surf, C_PANEL_2, rect, max(3, int(4*s)))
            pygame.draw.rect(surf, C_BORDER_SOFT, rect, 1, border_radius=max(3, int(4*s)))
            # accent left bar
            pygame.draw.rect(surf, accent,
                             pygame.Rect(cx + int(2*s), y + int(5*s),
                                         max(2, int(3*s)), h - int(10*s)),
                             border_radius=max(1, int(2*s)))
            inner_x = cx + int(10*s)
            mid_y   = y + h // 2
            gfx.draw_text(surf, label, self.f_mono_b, C_TEXT_LABEL,
                          inner_x, y + int(6*s))
            gfx.draw_text(surf, str(value), self.f_b, accent,
                          inner_x, mid_y + int(4*s))

        surf.set_clip(None)

    # evols the populaton
    def _collect_metrics(self):
        out: list[tuple] = []
        out.append(('STATE', self.state, self._state_color()))
        out.append(('NODES', len(self.graph.nodes), C_TEXT))
        out.append(('ROADS', len(self.graph.edges), C_ACCENT_2))

        total_pop = sum(n.population_density for n in self.graph.nodes.values())
        out.append(('POPULATION', f"{total_pop:,}", C_TEXT))

        high_risk_count = sum(1 for n in self.graph.nodes.values() if getattr(n, 'crime_risk', 'Low') == 'High')
        out.append(('CRIME (HIGH)', high_risk_count, C_LOG_ERR if high_risk_count > 0 else C_LOG_OK))
        out.append(('TRAFFIC', 'MODERATE', C_LOG_WARN))

        if self._ga_cost is not None:
            out.append(('COST', f"{self._ga_cost:.1f}", C_ACCENT_2))
        if self._ga_paths is not None:
            col = C_LOG_OK if self._ga_paths >= 2 else C_LOG_WARN
            out.append(('PATHS', self._ga_paths, col))
        if self.graph.ambulance_positions:
            out.append(('AMBU', len(self.graph.ambulance_positions), C_ACCENT))
        if self.graph.police_positions:
            out.append(('POLICE', len(self.graph.police_positions), C_POLICE))
        if self.sim:
            out.append(('STEP', f"{self.sim.step}/{self.sim.max_steps}", C_ACCENT))
            total = self._initial_civilians or len(self.sim.rescued) + len(self.sim.civilians)
            out.append(('RESCUED', f"{len(self.sim.rescued)}/{total}", C_LOG_OK))
            out.append(('FLOOD', len(self.sim.flooded),
                        C_LOG_WARN if self.sim.flooded else C_TEXT_DIM))
        return out

    # resets everything
    def _state_color(self):
        return {
            self.ST_INIT:   C_TEXT_DIM,
            self.ST_LAYOUT: C_LOG_WARN,
            self.ST_ROADS:  C_LOG_WARN,
            self.ST_CRIME:  C_LOG_WARN,
            self.ST_AMBU:   C_LOG_OK,
            self.ST_SIM:    C_ACCENT,
            self.ST_DONE:   C_LOG_OK,
        }[self.state]

    # side panel (top half)

    # runs dis part
    def _draw_side_panel_top(self, surf, ph):
        s = self.S
        px = self.PANEL_SIDE_X
        pw = self.PANEL_SIDE_W
        panel = pygame.Rect(px, self.CARD_TOP, pw, ph)

        gfx.blit_shadow(surf, panel, radius=int(8*s), blur=int(12*s), alpha=60, offset_y=int(3*s))
        gfx.aa_filled_rounded_rect(surf, C_PANEL, panel, int(6*s))
        pygame.draw.rect(surf, C_BORDER_SOFT, panel, 1, border_radius=int(6*s))
        gfx.aa_corner_brackets(surf, C_ACCENT_DARK,
            (panel.left + int(4*s), panel.top + int(4*s),
             panel.width - int(8*s), panel.height - int(8*s)),
            length=int(10*s), width=1)

        gfx.draw_text(surf, "[ VIEWS ]", self.f_b, C_ACCENT,
                      px + self.PAD_INNER, self.CARD_TOP + int(14*s))
        gfx.draw_text(surf, "1·2·3·4", self.f_mono_b, C_TEXT_LABEL,
                      px + pw - self.PAD_INNER, self.CARD_TOP + int(16*s), 'topright')

        for tag, btn in self.btns.items():
            if tag.startswith('v_'):
                btn.draw(surf, self.f_b, s)

        div_y = self.CARD_TOP + int(195 * s)
        pygame.draw.line(surf, C_DIVIDER,
                         (px + int(12*s), div_y), (px + pw - int(12*s), div_y), 1)

        y = div_y + int(8 * s)
        gfx.draw_text(surf, "[ LIVE METRICS ]", self.f_b, C_ACCENT,
                      px + self.PAD_INNER, y)
        y += int(20 * s)

        # mutates da genes
        def stat_bar(label, val, max_val, colour=None):
            nonlocal y
            colour = colour or C_TEXT
            gfx.draw_text(surf, label, self.f_mono_b, C_TEXT_LABEL, px + self.PAD_INNER, y)

            if isinstance(val, float):
                val_str = f"{val:.1f}"
            else:
                val_str = str(val)

            gfx.draw_text(surf, val_str, self.f_mono_b, colour, px + pw - self.PAD_INNER, y, 'topright')

            bar_w = pw - self.PAD_INNER * 2
            bar_h = max(2, int(3 * s))
            bar_y = y + int(14 * s)
            pygame.draw.rect(surf, C_PANEL_2, (px + self.PAD_INNER, bar_y, bar_w, bar_h), border_radius=max(1, int(2*s)))
            if max_val > 0:
                fill_w = int(bar_w * (min(1.0, float(val) / float(max_val))))
                if fill_w > 0:
                    pygame.draw.rect(surf, colour, (px + self.PAD_INNER, bar_y, fill_w, bar_h), border_radius=max(1, int(2*s)))
            y += int(22 * s)

        gfx.draw_text(surf, "STATE", self.f_mono_b, C_TEXT_LABEL, px + self.PAD_INNER, y)
        gfx.draw_text(surf, str(self.state), self.f_mono_b, self._state_color(), px + pw - self.PAD_INNER, y, 'topright')
        y += int(18 * s)

        total_nodes = self.graph.rows * self.graph.cols
        stat_bar("NODES", len(self.graph.nodes), total_nodes)
        stat_bar("ROADS", len(self.graph.edges), total_nodes * 2, C_ACCENT_2)
        if self._ga_cost is not None:
            stat_bar("ROAD COST", self._ga_cost, 300, C_ACCENT_2)
        if self._ga_paths is not None:
            stat_bar("INDEP. PATHS", self._ga_paths, 3, C_LOG_OK if self._ga_paths >= 2 else C_LOG_WARN)
        if self.graph.ambulance_positions:
            stat_bar("AMBULANCES", len(self.graph.ambulance_positions), 3, C_ACCENT)
        if self.graph.police_positions:
            stat_bar("POLICE", len(self.graph.police_positions), NUM_POLICE, C_POLICE)

        if self.sim:
            stat_bar("STEP", self.sim.step, self.sim.max_steps, C_ACCENT)
            total = self._initial_civilians or len(self.sim.rescued) + len(self.sim.civilians)
            stat_bar("RESCUED", len(self.sim.rescued), total, C_LOG_OK)
            if self.sim.flooded:
                stat_bar("FLOODED", len(self.sim.flooded), total_nodes, C_LOG_WARN)


    # side panel (bottom / event log)

    # trains the nural net
    def _draw_side_panel_bottom(self, surf, top_h):
        s = self.S
        px = self.PANEL_SIDE_X
        pw = self.PANEL_SIDE_W
        py = self.CARD_TOP + top_h + int(12 * s)
        ph = self.CARD_H - top_h - int(12 * s)
        panel = pygame.Rect(px, py, pw, ph)

        gfx.blit_shadow(surf, panel, radius=int(8*s), blur=int(12*s), alpha=60, offset_y=int(3*s))
        gfx.aa_filled_rounded_rect(surf, C_PANEL, panel, int(6*s))
        pygame.draw.rect(surf, C_BORDER_SOFT, panel, 1, border_radius=int(6*s))
        gfx.aa_corner_brackets(surf, C_ACCENT_DARK,
            (panel.left + int(4*s), panel.top + int(4*s),
             panel.width - int(8*s), panel.height - int(8*s)),
            length=int(10*s), width=1)

        gfx.draw_text(surf, "[ LIVE EVENT LOG ]", self.f_b, C_ACCENT_2,
                      px + self.PAD_INNER, py + int(14*s))

        if self.state == self.ST_SIM and not self.auto_play:
            if int(self._t * 2) % 2 == 0:
                pygame.draw.circle(surf, C_LOG_ERR,
                                   (px + pw - int(86*s), py + int(22*s)), max(3, int(5*s)))
            gfx.draw_text(surf, "REC", self.f_mono_b, C_LOG_ERR,
                          px + pw - int(70*s), py + int(16*s))
        elif self.state == self.ST_SIM and self.auto_play:
            pygame.draw.circle(surf, C_ACCENT,
                               (px + pw - int(86*s), py + int(22*s)), max(3, int(5*s)))
            gfx.draw_text(surf, "LIVE", self.f_mono_b, C_ACCENT,
                          px + pw - int(76*s), py + int(16*s))

        gfx.draw_text(surf, f"{len(self._log):03d} ENTRIES",
                      self.f_mono, C_TEXT_MUTE,
                      px + pw - self.PAD_INNER, py + int(16*s), 'topright')

        pygame.draw.line(surf, C_DIVIDER,
                         (px + int(12*s), py + int(36*s)),
                         (px + pw - int(12*s), py + int(36*s)), 1)

        LINE_H = max(12, int(16 * s))
        TOP    = py + int(46 * s)
        TS_W   = int(56 * s)
        LEFT   = px + self.PAD_INNER + TS_W
        MAX_W  = pw - (TS_W + self.PAD_INNER * 2 + int(12*s))

        level_col = {
            'info': C_ACCENT, 'ok': C_LOG_OK,
            'warn': C_LOG_WARN, 'err': C_LOG_ERR,
        }

        wrapped: list[tuple] = []
        for ei, entry in enumerate(self._log):
            col = level_col.get(entry['level'], C_ACCENT)
            for li, ln in enumerate(gfx.wrap_text(entry['msg'], self.f_mono, MAX_W)):
                wrapped.append((ei, li, ln, col, entry['ts']))

        avail_h = (py + ph - int(10*s)) - TOP
        visible = max(1, avail_h // LINE_H)
        total   = len(wrapped)

        clip = pygame.Rect(px + int(4*s), TOP - 2, pw - int(8*s), avail_h)
        surf.set_clip(clip)

        start = max(0, total - visible - self._log_offset)
        end   = max(0, total - self._log_offset)

        t0 = self._log[0]['ts'] if self._log else 0
        for i, (ei, li, text, col, ts) in enumerate(wrapped[start:end]):
            ly = TOP + i * LINE_H
            if li == 0:
                secs = (ts - t0) / 1000.0
                ts_text = f"{secs:5.1f}s"
                gfx.draw_text(surf, ts_text, self.f_mono, C_ACCENT_DARK,
                              px + self.PAD_INNER, ly + 1)
                pygame.draw.circle(surf, col,
                                   (px + self.PAD_INNER + TS_W - int(8*s), ly + int(7*s)), max(2, int(3*s)))
            gfx.draw_text(surf, text, self.f_mono, col, LEFT, ly)

        scan_y = TOP + int((self._t * 40) % max(1, avail_h))
        scan_surf = pygame.Surface((pw - int(8*s), max(2, int(4*s))), pygame.SRCALPHA)
        pygame.draw.line(scan_surf, (*C_ACCENT, 40), (0, 0), (pw - int(8*s), 0), 1)
        pygame.draw.line(scan_surf, (*C_ACCENT_GLOW, 80), (0, 1), (pw - int(8*s), 1), 1)
        surf.blit(scan_surf, (px + int(4*s), scan_y))

        surf.set_clip(None)

        if total > visible:
            track_h = avail_h
            bar_h = max(int(24*s), int(track_h * visible / total))
            scroll_t = 0 if total <= visible else (
                self._log_offset / max(1, total - visible))
            bar_y = int(TOP + (track_h - bar_h) * (1.0 - scroll_t))
            pygame.draw.rect(surf, C_BORDER_SOFT,
                             (px + pw - int(10*s), TOP, max(3, int(4*s)), track_h),
                             border_radius=max(1, int(2*s)))
            pygame.draw.rect(surf, C_ACCENT,
                             (px + pw - int(10*s), bar_y, max(3, int(4*s)), bar_h),
                             border_radius=max(1, int(2*s)))

    # status bar

    # sim steps forward
    def _draw_status_bar(self, surf):
        s = self.S
        by = self.H - self.STATUSBAR_H
        gfx.vgradient(surf, (0, by, self.W, self.STATUSBAR_H), C_PANEL, C_PANEL_HEAD)
        pygame.draw.line(surf, C_ACCENT_DARK, (0, by), (self.W, by), 1)

        gap_seg = int(70 * s)
        node_r  = int(12 * s)
        total_w = (5 - 1) * gap_seg + node_r * 2
        sx = (self.W - total_w) // 2 + node_r
        cy = by + self.STATUSBAR_H // 2

        if self.state == self.ST_INIT:
            gfx.draw_text(surf, self._status, self.f_m, C_TEXT,
                          sx // 2, cy, 'center')
        else:
            gfx.draw_text(surf, self._status, self.f_m, C_TEXT,
                          self.PAD_OUTER, cy, 'midleft')

        stage_states = self._pipeline_states()
        for i, (label, _) in enumerate(PIPELINE_STAGES):
            x = sx + i * gap_seg
            st = stage_states[i]
            if st == 'done':
                fill, ring = C_BTN_DONE, C_ACCENT_2
            elif st == 'active':
                fill, ring = C_ACCENT, C_ACCENT_3
            else:
                fill, ring = C_PANEL_2, C_BORDER_SOFT

            if st == 'active':
                pulse = 1 + 0.18 * math.sin(self._t * 3.0)
                gfx.draw_hex(surf, ring, x, cy, int(node_r * pulse), width=max(1, int(2*s)))
                for p in range(5):
                    a = (self._t * 2.0 + p * (math.pi * 2 / 5)) % (math.pi * 2)
                    pr = node_r * 1.5 + math.sin(self._t * 5 + p) * int(4*s)
                    px_part = x + math.cos(a) * pr
                    py_part = cy + math.sin(a) * pr
                    pygame.draw.circle(surf, C_ACCENT_GLOW, (int(px_part), int(py_part)), max(1, int(1.5*s)))
            else:
                gfx.draw_hex(surf, ring, x, cy, node_r, width=max(1, int(2*s)))

            gfx.draw_hex(surf, fill, x, cy, node_r - int(4*s))
            label_col = (C_TEXT if st != 'pending' else C_TEXT_MUTE)
            gfx.draw_text(surf, label, self.f_m, label_col,
                          x, cy + node_r + int(6*s), 'midtop')
            if i < 4:
                seg_col = C_ACCENT_2 if st == 'done' else C_BORDER_SOFT
                pygame.draw.line(surf, seg_col,
                                 (x + node_r, cy), (x + gap_seg - node_r, cy), max(1, int(2*s)))

        rx = self.W - self.PAD_OUTER
        ry = by + self.STATUSBAR_H // 2
        if self._busy:
            ang = pygame.time.get_ticks() / 110.0
            r = int(9 * s)
            for i in range(8):
                a = (ang + i * 0.78) % (2 * math.pi)
                ex = rx - int(12*s) + math.cos(a) * r
                ey = ry + math.sin(a) * r
                alpha = int(40 + 200 * (i / 8))
                pygame.draw.circle(surf,
                                   (*C_ACCENT_2[:3], min(255, alpha)),
                                   (int(ex), int(ey)), max(1, int(2*s)))
            gfx.draw_text(surf, "PROCESSING", self.f_mono_b,
                          C_LOG_WARN, rx - int(28*s), ry, 'midright')
        elif self.sim:
            gfx.draw_text(surf,
                          f"STEP {self.sim.step:02d}/{self.sim.max_steps:02d}",
                          self.f_mono_b, C_ACCENT_2, rx, ry, 'midright')
        else:
            gfx.draw_text(surf, "IDLE",
                          self.f_mono_b, C_TEXT_MUTE, rx, ry, 'midright')

    # drws the ui to screen
    def _pipeline_states(self):
        completed = {
            self.ST_INIT:   0,
            self.ST_LAYOUT: 1,
            self.ST_ROADS:  2,
            self.ST_CRIME:  3,
            self.ST_AMBU:   4,
            self.ST_SIM:    4,
            self.ST_DONE:   5,
        }[self.state]
        out = []
        for i in range(5):
            if i < completed:
                out.append('done')
            elif i == completed:
                out.append('active')
            else:
                out.append('pending')
        return out
