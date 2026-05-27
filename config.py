# ============================================================
# DISPLAY
# ============================================================

DISPLAY_W = 2560
DISPLAY_H  = 1440

# ============================================================
# LOCATION
# ============================================================

LATITUDE  = 45.06746916243669
LONGITUDE = 7.656264472723151
TIMEZONE  = 'Europe/Rome'
LOCATION  = 'STAZIONE FOTOVOLTAICA OFFICINE EDISON · TORINO'

# ============================================================
# SOLAR PANEL
# ============================================================

P_STC = 1.445    # kW  — potenza nominale
G_STC = 1000.0   # W/m²
T_STC = 25.0     # °C
GAMMA = -0.0029  # 1/°C — coefficiente termico

# ============================================================
# FEATURE FLAGS
# Abilita/disabilita una feature alla volta per testare
# compatibilità progressiva sul dispositivo.
# ============================================================

ENABLE_SOLAR    = True   # sezione produzione FV stimata
ENABLE_FORECAST = True   # previsioni 3 giorni
ENABLE_CLOCK    = True   # clock JS (aggiornato ogni CLOCK_INTERVAL_S)
SHOW_ICONS      = True   # icone SVG meteo inline
CSS_LEVEL       = 'basic'  # 'basic' (CSS table) | 'flexbox'
DEBUG           = False  # footer diagnostico esteso

# ============================================================
# TIMING
# ============================================================

CLOCK_INTERVAL_S = 60    # secondi tra aggiornamenti del clock JS
PAGE_REFRESH_S   = 3600  # secondi per meta http-equiv refresh

# ============================================================
# OUTPUT
# ============================================================

OUTPUT = 'index.html'
