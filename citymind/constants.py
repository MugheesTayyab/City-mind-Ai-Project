"""
constants.py – CityMind theme & layout.

Theme: DISPATCH / EMERGENCY OPERATIONS CENTER
  - Deep cobalt backgrounds with depth
  - Aqua + sapphire accents
  - Clean typography for control-room feel
  - Sharp, slightly angular cards with corner brackets
"""

import pygame

    # grid
GRID_ROWS = 12
GRID_COLS = 12

    # location types
EMPTY           = 'Empty'
RESIDENTIAL     = 'Residential'
HOSPITAL        = 'Hospital'
SCHOOL          = 'School'
INDUSTRIAL      = 'Industrial'
POWER_PLANT     = 'PowerPlant'
AMBULANCE_DEPOT = 'AmbulanceDepot'

SPECIAL_TYPES = [HOSPITAL, SCHOOL, INDUSTRIAL, POWER_PLANT, AMBULANCE_DEPOT, RESIDENTIAL]

REQUIRED_COUNTS = {
    HOSPITAL:        3,
    SCHOOL:          4,
    INDUSTRIAL:      5,
    POWER_PLANT:     3,
    AMBULANCE_DEPOT: 3,
    RESIDENTIAL:    30,
}

    # road costs
STANDARD_ROAD_COST    = 1.0
RESIDENTIAL_ROAD_COST = 0.8

    # crime-risk cost multipliers
RISK_MULTIPLIERS = {'High': 1.5, 'Medium': 1.2, 'Low': 1.0}

    # simulation parameters
SIMULATION_STEPS  = 20
FLOOD_PROBABILITY = 0.15
NUM_AMBULANCES    = 3
NUM_CIVILIANS     = 5
FLOOD_DURATION    = 4
NUM_POLICE        = 10

    # reference design resolution (layout ratios computed from this)
REF_WIDTH  = 1440
REF_HEIGHT = 900

    # layout ratios (fraction of reference)
TOPBAR_RATIO      = 70 / REF_HEIGHT
STATUSBAR_RATIO   = 42 / REF_HEIGHT
PAD_OUTER_RATIO   = 16 / REF_WIDTH
PAD_INNER_RATIO   = 12 / REF_WIDTH
GRID_CARD_W_RATIO = 950 / REF_WIDTH

    # dispatch / emergency operations center palette
# Backgrounds — deep cobalt-grey base
C_BG_TOP      = ( 22,  30,  41)
C_BG_BOT      = ( 14,  18,  25)
C_BG          = ( 18,  24,  33)
C_BG_DEEP     = ( 10,  14,  20)
C_GRID_BASE   = ( 16,  50,  65)
C_GRID_LINE   = ( 40,  60,  78)
C_CELL_BORDER = ( 55,  75,  95)

# Cards
C_PANEL       = ( 24,  32,  44)
C_PANEL_2     = ( 30,  38,  52)
C_PANEL_HEAD  = ( 36,  46,  62)
C_PANEL_HI    = ( 42,  54,  74)

# Borders & dividers
C_BORDER      = ( 50,  64,  84)
C_BORDER_SOFT = ( 36,  46,  62)
C_DIVIDER     = ( 30,  40,  56)

# Text — cool off-white
C_TEXT        = (224, 230, 237)
C_TEXT_BRIGHT = (255, 255, 255)
C_TEXT_DIM    = (160, 175, 190)
C_TEXT_LABEL  = (204, 214, 221)
C_TEXT_MUTE   = (170, 184, 194)

# Accents — aqua to sapphire
C_ACCENT      = (  0, 255, 255)
C_ACCENT_2    = (  0, 119, 255)
C_ACCENT_3    = (  0, 180, 255)
C_ACCENT_DARK = (  0,  60, 130)
C_ACCENT_GLOW = ( 50, 255, 255)

# Buttons
C_BTN         = ( 36,  46,  62)
C_BTN_HOVER   = ( 50,  64,  84)
C_BTN_ACTIVE  = (  0, 255, 255)
C_BTN_DONE    = (  0, 119, 255)
C_BTN_DIS     = ( 18,  24,  33)
C_BTN_DIS_TXT = ( 60,  80, 100)

# Log levels
C_LOG_INFO    = (150, 160, 170)
C_LOG_OK      = ( 50, 200, 110)
C_LOG_WARN    = (255, 170,   0)
C_LOG_ERR     = (255,  50,  60)

# Location types — distinct luminance + hue for readability
TYPE_COLORS = {
    EMPTY:           ( 18,  24,  33),
    RESIDENTIAL:     ( 76, 175,  80),
    HOSPITAL:        (229,  57,  53),
    SCHOOL:          (255, 193,   7),
    INDUSTRIAL:      (120, 144, 156),
    POWER_PLANT:     (255, 152,   0),
    AMBULANCE_DEPOT: ( 33, 150, 243),
}
TYPE_ABBREV = {
    EMPTY: '',  RESIDENTIAL: 'R',  HOSPITAL: 'H',
    SCHOOL: 'S', INDUSTRIAL: 'I',  POWER_PLANT: 'P',
    AMBULANCE_DEPOT: 'D',
}
RISK_COLORS = {
    'High':   (255,  50,  60),
    'Medium': (255, 170,   0),
    'Low':    ( 50, 200, 110),
}

# Roads
C_ROAD         = (200, 210, 220)
C_ROAD_HI      = (255, 255, 255)
C_ROAD_BLOCK   = (255,  50,  60)

# Sim entities — distinct hues
C_AMBULANCE    = ( 50, 150, 255)
C_CIVILIAN     = (200,  80, 255)
C_RESCUED      = (120,  70, 140)
C_TEAM         = ( 50, 255, 150)
C_FLOOD        = ( 50, 150, 200)
C_POLICE       = (255, 215,   0)   # gold

# Pipeline indicator stages
PIPELINE_STAGES = [
    ('LAYOUT',  'CSP'),
    ('ROADS',   'GA'),
    ('CRIME',   'ML'),
    ('AMBU',    'SA'),
    ('SIM',     'A*'),
]
