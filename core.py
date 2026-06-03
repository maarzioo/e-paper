"""
Logica di business: fetch meteo, calcolo FV, generazione HTML.
Separato da generate.py per permettere futura aggiunta di un server
(es. CherryPy) senza modificare questa logica.
"""

import json
import sys
import datetime
import urllib.request
import urllib.parse
import urllib.error

import config

# ------------------------------------------------------------------ #
# API URL
# ------------------------------------------------------------------ #

API_URL = (
    'https://api.open-meteo.com/v1/forecast'
    '?latitude='  + str(config.LATITUDE) +
    '&longitude=' + str(config.LONGITUDE) +
    '&timezone='  + urllib.parse.quote(config.TIMEZONE, safe='') +
    '&forecast_days=3'
    '&current=temperature_2m,relative_humidity_2m,apparent_temperature,'
    'precipitation,weather_code,cloud_cover,'
    'wind_speed_10m,wind_direction_10m,wind_gusts_10m,'
    'shortwave_radiation,uv_index'
    '&daily=weather_code,temperature_2m_max,temperature_2m_min,'
    'precipitation_sum,precipitation_probability_max,'
    'uv_index_max,sunrise,sunset,shortwave_radiation_sum'
)

# ------------------------------------------------------------------ #
# TABELLE DATI
# ------------------------------------------------------------------ #

WMO = {
    0:  'Cielo sereno',
    1:  'Prevalentemente sereno',
    2:  'Parzialmente nuvoloso',
    3:  'Coperto',
    45: 'Nebbia',
    48: 'Nebbia con brina',
    51: 'Pioggerella leggera',
    53: 'Pioggerella moderata',
    55: 'Pioggerella intensa',
    56: 'Pioggerella gelata lieve',
    57: 'Pioggerella gelata intensa',
    61: 'Pioggia leggera',
    63: 'Pioggia moderata',
    65: 'Pioggia forte',
    66: 'Pioggia gelata leggera',
    67: 'Pioggia gelata forte',
    71: 'Neve leggera',
    73: 'Neve moderata',
    75: 'Neve forte',
    77: 'Granelli di neve',
    80: 'Rovescio leggero',
    81: 'Rovescio moderato',
    82: 'Rovescio violento',
    85: 'Rovescio di neve lieve',
    86: 'Rovescio di neve forte',
    95: 'Temporale',
    96: 'Temporale con grandine lieve',
    99: 'Temporale con grandine forte',
}

IT_DAYS    = ['Dom', 'Lun', 'Mar', 'Mer', 'Gio', 'Ven', 'Sab']
IT_MONTHS  = ['Gen', 'Feb', 'Mar', 'Apr', 'Mag', 'Giu',
              'Lug', 'Ago', 'Set', 'Ott', 'Nov', 'Dic']
DAY_LABELS = {0: 'OGGI', 1: 'DOMANI', 2: 'DOPODOMANI'}

# ------------------------------------------------------------------ #
# HELPERS
# ------------------------------------------------------------------ #

def wmo_desc(code):
    return WMO.get(int(code), 'Cond. {}'.format(code))


def uv_level(val):
    if val is None:
        return ''
    v = float(val)
    if v <= 2:   return 'Basso'
    if v <= 5:   return 'Moderato'
    if v <= 7:   return 'Alto'
    if v <= 10:  return 'Molto alto'
    return 'Estremo'


def wind_dir(deg):
    dirs = ['N','NNE','NE','ENE','E','ESE','SE','SSE',
            'S','SSO','SO','OSO','O','ONO','NO','NNO']
    return dirs[round(float(deg) / 22.5) % 16]


def r1(v):
    return round(float(v) * 10) / 10


def time_from_iso(iso):
    parts = iso.split('T')
    return parts[1][:5] if len(parts) > 1 else iso


def day_name_from_iso(iso):
    y, m, d = iso.split('-')
    dt = datetime.date(int(y), int(m), int(d))
    return IT_DAYS[dt.isoweekday() % 7]


def format_datetime(dt):
    return (IT_DAYS[dt.isoweekday() % 7] + ' ' +
            str(dt.day).zfill(2) + ' ' +
            IT_MONTHS[dt.month - 1] + ' ' +
            str(dt.year) + ' ' +
            str(dt.hour).zfill(2) + ':' +
            str(dt.minute).zfill(2))

# ------------------------------------------------------------------ #
# CALCOLO SOLARE
# ------------------------------------------------------------------ #

def calc_solar(temp, ghi):
    """Modello termico standard: P = P_stc * (G/G_stc) * (1 + gamma*(T_mod - T_stc))"""
    if ghi is None or ghi == 0:
        return 0.0
    t_mod = float(temp) + (25.0 / 800.0) * float(ghi)
    power = config.P_STC * (float(ghi) / config.G_STC) * (1.0 + config.GAMMA * (t_mod - config.T_STC))
    return max(0.0, r1(power))

# ------------------------------------------------------------------ #
# ICONE SVG
# ------------------------------------------------------------------ #

_S = ' stroke="#000" stroke-linecap="round" stroke-linejoin="round"'

# Falce di luna: arco esterno grande + arco interno più stretto che crea il taglio
_MOON = (
    '<path d="M50,15 A35,35 0 1 0 50,85 A25,30 0 1 1 50,15Z"'
    ' fill="none" stroke="#000" stroke-width="4.5"' + _S + '/>'
)

# Falce piccola per "notte parzialmente nuvoloso" (sostituisce il sole piccolo)
_MOON_SMALL = (
    '<path d="M30,9 A16,16 0 1 0 30,41 A11,14 0 1 1 30,9Z"'
    ' fill="none" stroke="#000" stroke-width="3.5"' + _S + '/>'
)


def _rl(x1, y1, x2, y2):
    return '<line x1="{}" y1="{}" x2="{}" y2="{}" stroke="#000" stroke-width="4" stroke-linecap="round"/>'.format(x1, y1, x2, y2)


def _sf(cx, cy):
    return (
        '<line x1="{}" y1="{}" x2="{}" y2="{}" stroke="#000" stroke-width="3.5" stroke-linecap="round"/>'.format(cx-9, cy, cx+9, cy) +
        '<line x1="{}" y1="{}" x2="{}" y2="{}" stroke="#000" stroke-width="3.5" stroke-linecap="round"/>'.format(cx-5, cy+8, cx+5, cy-8) +
        '<line x1="{}" y1="{}" x2="{}" y2="{}" stroke="#000" stroke-width="3.5" stroke-linecap="round"/>'.format(cx+5, cy+8, cx-5, cy-8)
    )


def _wmo_inner(code, night=False):
    code = int(code)

    if night and code <= 1:
        return _MOON
    if night and code == 2:
        cloud_big_night = (
            '<path d="M18,72 Q5,72 5,57 Q5,43 18,41 Q19,25 36,25 Q48,25 53,35'
            ' Q64,30 72,39 Q87,39 87,55 Q87,72 72,72Z"'
            ' fill="none" stroke="#000" stroke-width="5"' + _S + '/>'
        )
        return _MOON_SMALL + cloud_big_night

    sun = (
        '<circle cx="50" cy="50" r="20" fill="none" stroke="#000" stroke-width="5"/>' +
        '<line x1="50" y1="8"  x2="50" y2="22"'  + _S + ' stroke-width="4"/>' +
        '<line x1="50" y1="78" x2="50" y2="92"'  + _S + ' stroke-width="4"/>' +
        '<line x1="8"  y1="50" x2="22" y2="50"'  + _S + ' stroke-width="4"/>' +
        '<line x1="78" y1="50" x2="92" y2="50"'  + _S + ' stroke-width="4"/>' +
        '<line x1="20" y1="20" x2="30" y2="30"'  + _S + ' stroke-width="4"/>' +
        '<line x1="70" y1="70" x2="80" y2="80"'  + _S + ' stroke-width="4"/>' +
        '<line x1="80" y1="20" x2="70" y2="30"'  + _S + ' stroke-width="4"/>' +
        '<line x1="20" y1="80" x2="30" y2="70"'  + _S + ' stroke-width="4"/>'
    )
    cloud = (
        '<path d="M14,55 Q2,55 2,42 Q2,30 14,28 Q15,14 30,14 Q41,14 47,23'
        ' Q57,19 65,27 Q78,27 78,41 Q78,55 63,55Z"'
        ' fill="none" stroke="#000" stroke-width="4.5"' + _S + '/>'
    )
    cloud_big = (
        '<path d="M18,72 Q5,72 5,57 Q5,43 18,41 Q19,25 36,25 Q48,25 53,35'
        ' Q64,30 72,39 Q87,39 87,55 Q87,72 72,72Z"'
        ' fill="none" stroke="#000" stroke-width="5"' + _S + '/>'
    )

    if code <= 1:
        return sun
    if code == 2:
        return (
            '<circle cx="35" cy="32" r="13" fill="none" stroke="#000" stroke-width="4"/>' +
            _rl(35,11,35,16) + _rl(35,48,35,53) + _rl(14,32,19,32) + _rl(51,32,56,32) +
            _rl(21,18,25,22) + _rl(49,18,45,22) + _rl(21,46,25,42) + _rl(49,46,45,42) +
            '<path d="M22,78 Q10,78 10,65 Q10,53 22,51 Q23,37 38,37 Q49,37 54,46'
            ' Q64,42 72,50 Q85,50 85,64 Q85,78 70,78Z"'
            ' fill="white" stroke="#000" stroke-width="4"' + _S + '/>'
        )
    if code == 3:
        return cloud_big
    if 45 <= code <= 48:
        return (
            '<line x1="10" y1="28" x2="90" y2="28" stroke="#000" stroke-width="5" stroke-linecap="round"/>' +
            '<line x1="15" y1="50" x2="85" y2="50" stroke="#000" stroke-width="5" stroke-linecap="round"/>' +
            '<line x1="10" y1="72" x2="90" y2="72" stroke="#000" stroke-width="5" stroke-linecap="round"/>'
        )
    if 51 <= code <= 57:
        return cloud + _rl(28,63,25,73) + _rl(46,63,43,73) + _rl(64,63,61,73)
    if 61 <= code <= 67:
        return cloud + _rl(28,63,22,83) + _rl(46,63,40,83) + _rl(64,63,58,83)
    if 71 <= code <= 77:
        return cloud + _sf(27,74) + _sf(50,78) + _sf(73,74)
    if 80 <= code <= 82:
        return cloud + _rl(20,60,13,82) + _rl(34,60,27,82) + _rl(48,60,41,82) + _rl(62,60,55,82) + _rl(76,60,69,82)
    if 85 <= code <= 86:
        return cloud + _sf(27,71) + _sf(50,76) + _sf(73,71)
    if code >= 95:
        return cloud + '<polyline points="55,55 44,72 53,72 42,92" fill="none" stroke="#000" stroke-width="5"' + _S + '/>'
    return cloud_big


def is_night(daily, generated_at):
    """True se l'orario di generazione è tra tramonto e alba (ora locale)."""
    if not daily.get('sunrise') or not daily.get('sunset'):
        return False
    sunrise_str = time_from_iso(daily['sunrise'][0])
    sunset_str  = time_from_iso(daily['sunset'][0])
    cur = generated_at.hour * 60 + generated_at.minute
    sr  = int(sunrise_str[:2]) * 60 + int(sunrise_str[3:])
    ss  = int(sunset_str[:2])  * 60 + int(sunset_str[3:])
    return cur < sr or cur >= ss


def wmo_icon(code, night=False):
    """SVG senza width/height espliciti: dimensionato via CSS dinamico (scaleFactor)."""
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">{}</svg>'.format(_wmo_inner(code, night))


def solar_icon():
    """SVG senza width/height espliciti: dimensionato via CSS dinamico (scaleFactor)."""
    s = ' stroke="#000" stroke-linecap="round"'
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">' +
        '<rect x="8" y="16" width="84" height="58" fill="none" stroke="#000" stroke-width="4" rx="2"/>' +
        '<line x1="29" y1="16" x2="29" y2="74"' + s + ' stroke-width="2"/>' +
        '<line x1="50" y1="16" x2="50" y2="74"' + s + ' stroke-width="2"/>' +
        '<line x1="71" y1="16" x2="71" y2="74"' + s + ' stroke-width="2"/>' +
        '<line x1="8"  y1="35" x2="92" y2="35"' + s + ' stroke-width="2"/>' +
        '<line x1="8"  y1="55" x2="92" y2="55"' + s + ' stroke-width="2"/>' +
        '<line x1="28" y1="74" x2="22" y2="88"' + s + ' stroke-width="3.5"/>' +
        '<line x1="72" y1="74" x2="78" y2="88"' + s + ' stroke-width="3.5"/>' +
        '<line x1="16" y1="88" x2="34" y2="88"' + s + ' stroke-width="3"/>' +
        '<line x1="66" y1="88" x2="84" y2="88"' + s + ' stroke-width="3"/>' +
        '</svg>'
    )

# ------------------------------------------------------------------ #
# CSS  (solo struttura — niente dimensioni, gestite da build_scaling_js)
# ------------------------------------------------------------------ #

def build_css():
    structural = (
        '* { margin: 0; padding: 0; box-sizing: border-box; }\n'
        'body { background: #fff; color: #000; font-family: Arial, Helvetica, sans-serif; overflow: hidden; }\n'
        '.header { text-align: center; border-bottom: 3px solid #000; }\n'
        '.location { font-weight: bold; letter-spacing: 2px; }\n'
        '.clock { font-weight: bold; }\n'
        '.datestamp { color: #444; }\n'
        '.section-title { font-weight: bold; font-style: italic; border-top: 4px solid #000; border-bottom: 2px solid #000; text-align: center; }\n'
        '.solar-section { text-align: center; }\n'
        '.solar-label { font-weight: bold; color: #444; }\n'
        '.solar-power { font-weight: bold; line-height: 1; }\n'
        '.solar-unit  { font-weight: bold; }\n'
        '.icon-solar svg  { display: inline-block; vertical-align: middle; }\n'
        '.icon-current svg { display: block; margin: 0 auto; }\n'
        '.icon-forecast svg { display: block; }\n'
        '.col-left  { vertical-align: top; }\n'
        '.col-center { text-align: center; vertical-align: top; border-left: 2px solid #ccc; border-right: 2px solid #ccc; }\n'
        '.col-right { vertical-align: top; }\n'
        '.label { color: #444; font-weight: bold; }\n'
        '.value { font-weight: bold; }\n'
        '.temp-big  { font-weight: bold; line-height: 1; }\n'
        '.temp-unit { font-weight: bold; }\n'
        '.feels    { color: #444; }\n'
        '.cond-desc { font-weight: bold; }\n'
        '.forecast-day { vertical-align: top; }\n'
        '.f-day-name { font-weight: bold; text-transform: uppercase; }\n'
        '.f-temps    { font-weight: bold; }\n'
        '.f-value    { font-weight: bold; }\n'
        '.f-label    { color: #444; }\n'
        '.footer { color: #444; border-top: 2px solid #000; text-align: center; }\n'
    )

    if config.CSS_LEVEL == 'basic':
        layout = (
            '.conditions-wrap { display: table; width: 100%; border-collapse: collapse; }\n'
            '.col { display: table-cell; width: 33.33%; }\n'
            '.forecast-wrap { display: table; width: 100%; border-collapse: collapse; }\n'
            '.forecast-day { display: table-cell; width: 33.33%; border-right: 2px solid #ccc; }\n'
            '.forecast-day:last-child { border-right: none; }\n'
        )
    else:  # flexbox
        layout = (
            '.conditions-wrap { display: -webkit-flex; display: flex; }\n'
            '.col { -webkit-flex: 1; flex: 1; }\n'
            '.forecast-wrap { display: -webkit-flex; display: flex; }\n'
            '.forecast-day { -webkit-flex: 1; flex: 1; border-right: 2px solid #ccc; }\n'
            '.forecast-day:last-child { border-right: none; }\n'
        )

    return structural + layout


# ------------------------------------------------------------------ #
# SCALING JS  (va nel <head>, ES5 puro — legge ?w=&h= e scala tutto)
# ------------------------------------------------------------------ #

def build_scaling_js():
    """
    Replica il meccanismo dell'originale index.html:
    BASE_W/BASE_H vengono da config, ?w=&h= li sovrascrivono,
    scaleFactor adatta tutte le dimensioni proporzionalmente.
    """
    BW = config.DISPLAY_W
    BH = config.DISPLAY_H
    return (
        '<script>\n'
        '  function _qp(name) {\n'
        '    var m = RegExp("[?&]" + name + "=([^&]*)").exec(window.location.search);\n'
        '    return m ? decodeURIComponent(m[1]) : null;\n'
        '  }\n'
        '  var BASE_W = ' + str(BW) + ';\n'
        '  var BASE_H = ' + str(BH) + ';\n'
        '  var screenW = parseInt(_qp("w"), 10) || BASE_W;\n'
        '  var screenH = parseInt(_qp("h"), 10) || BASE_H;\n'
        '  var scaleFactor = Math.min(screenW / BASE_W, screenH / BASE_H);\n'
        '  function px(b) { return Math.round(b * scaleFactor) + "px"; }\n'
        '\n'
        '  var mv = document.getElementById("metaViewport");\n'
        '  if (mv) mv.setAttribute("content", "width=" + screenW + ", height=" + screenH);\n'
        '\n'
        '  var _css = [\n'
        '    "body { width:" + screenW + "px; height:" + screenH + "px; }",\n'
        '    ".header { padding:" + px(24) + " " + px(48) + " " + px(16) + "; }",\n'
        '    ".location { font-size:" + px(56) + "; }",\n'
        '    ".header-sub { font-size:" + px(40) + "; margin-top:" + px(8) + "; }",\n'
        '    ".datestamp { margin-right:" + px(24) + "; }",\n'
        '    ".section-title { font-size:" + px(38) + "; padding:" + px(10) + " " + px(48) + "; }",\n'
        '    ".solar-section { padding:" + px(18) + " " + px(48) + "; }",\n'
        '    ".solar-label { font-size:" + px(30) + "; margin-bottom:" + px(10) + "; }",\n'
        '    ".solar-power { font-size:" + px(80) + "; }",\n'
        '    ".solar-unit  { font-size:" + px(44) + "; }",\n'
        '    ".icon-solar svg  { width:" + px(90)  + "; height:" + px(90)  + "; }",\n'
        '    ".icon-current svg { width:" + px(130) + "; height:" + px(130) + "; }",\n'
        '    ".icon-forecast svg { width:" + px(80)  + "; height:" + px(80)  + "; }",\n'
        '    ".col-left  { padding:" + px(16) + " " + px(32) + "; }",\n'
        '    ".col-center { padding:" + px(16) + " 0; }",\n'
        '    ".col-right { padding:" + px(16) + " " + px(32) + "; }",\n'
        '    ".item { padding:" + px(10) + " 0; }",\n'
        '    ".label { font-size:" + px(28) + "; margin-bottom:" + px(4) + "; }",\n'
        '    ".value { font-size:" + px(40) + "; }",\n'
        '    ".temp-big  { font-size:" + px(96) + "; }",\n'
        '    ".temp-unit { font-size:" + px(52) + "; }",\n'
        '    ".feels    { font-size:" + px(30) + "; margin-top:" + px(6) + "; }",\n'
        '    ".cond-desc { font-size:" + px(36) + "; margin-top:" + px(8) + "; }",\n'
        '    ".forecast-day { padding:" + px(12) + " " + px(24) + "; }",\n'
        '    ".f-day-name { font-size:" + px(42) + "; }",\n'
        '    ".f-cond     { font-size:" + px(26) + "; margin-top:" + px(4) + "; }",\n'
        '    ".f-temps    { font-size:" + px(50) + "; margin-top:" + px(8) + "; }",\n'
        '    ".f-row      { margin-top:" + px(6) + "; }",\n'
        '    ".f-label    { font-size:" + px(24) + "; }",\n'
        '    ".f-value    { font-size:" + px(30) + "; }",\n'
        '    ".footer { font-size:" + px(24) + "; padding:" + px(8) + " " + px(48) + "; }"\n'
        '  ].join("");\n'
        '\n'
        '  var _s = document.createElement("style");\n'
        '  _s.appendChild(document.createTextNode(_css));\n'
        '  document.head.appendChild(_s);\n'
        '</script>\n'
    )

# ------------------------------------------------------------------ #
# ONERROR + FEATURE DETECTION  (ES5 puro — solo per profili di test)
# ------------------------------------------------------------------ #

def _build_onerror_js():
    """Cattura errori JS nel head — senza accesso al DOM (body non ancora parsato)."""
    return (
        '<script>\n'
        '  var _dbgLastError = "";\n'
        '  window.onerror = function(msg, src, line) {\n'
        '    _dbgLastError = "JS ERR: " + msg + " (" + (src || "").split("/").pop() + ":" + (line || "") + ")";\n'
        '  };\n'
        '</script>\n'
    )


def _build_debug_overlay_html(page_refresh_s):
    """
    Pannello fisso in basso (position:fixed) — non occupa spazio nella pagina.
    Stile: sfondo scuro semitrasparente, testo verde monocromatico, font monospace.
    Adattato dalla vecchia versione: rimossi fetch/API (non usati), aggiunti scale e innerWindow.
    """
    return (
        '<style>\n'
        '  .dbg-panel{display:none;position:fixed;bottom:0;left:0;right:0;'
        'background:rgba(0,0,0,0.88);color:#0f0;font-family:monospace;'
        'font-size:22px;padding:10px 14px;z-index:9999;word-break:break-all;}\n'
        '  .dbg-row{margin:3px 0;}\n'
        '  .dbg-err{color:#ff5555;}\n'
        '</style>\n'
        '<div class="dbg-panel" id="dbgPanel">\n'
        '  <div class="dbg-row" id="dbgDims"></div>\n'
        '  <div class="dbg-row" id="dbgScreen"></div>\n'
        '  <div class="dbg-row" id="dbgOnline"></div>\n'
        '  <div class="dbg-row" id="dbgUA"></div>\n'
        '  <div class="dbg-row dbg-err" id="dbgError"></div>\n'
        '</div>\n'
        '<script>\n'
        '  (function() {\n'
        '    var p = document.getElementById("dbgPanel");\n'
        '    if (!p) return;\n'
        '    p.style.display = "block";\n'
        '    var dims = document.getElementById("dbgDims");\n'
        '    var scr  = document.getElementById("dbgScreen");\n'
        '    var onl  = document.getElementById("dbgOnline");\n'
        '    var ua   = document.getElementById("dbgUA");\n'
        '    var err  = document.getElementById("dbgError");\n'
        '    if (dims) dims.textContent = "viewport: " + screenW + "x" + screenH\n'
        '      + " | scale: " + (typeof scaleFactor !== "undefined" ? scaleFactor.toFixed(3) : "?")\n'
        '      + " | window: " + window.innerWidth + "x" + window.innerHeight;\n'
        '    if (scr)  scr.textContent  = "screen: " + screen.width + "x" + screen.height\n'
        '      + " | colorDepth: " + screen.colorDepth\n'
        '      + " | pixelRatio: " + (window.devicePixelRatio || "?");\n'
        '    if (onl)  onl.textContent  = "online: " + navigator.onLine + " | " + new Date().toLocaleTimeString();\n'
        '    if (ua)   ua.textContent   = "UA: " + navigator.userAgent;\n'
        '    if (err && _dbgLastError)  err.textContent = _dbgLastError;\n'
        '  })();\n'
        '</script>\n'
    )


def _build_feature_detection_html():
    """Pannello feature-detection ES5 puro: mostra cosa supporta il browser."""
    return (
        '<div style="border-top:3px solid #000;padding:16px 32px;font-family:Arial,sans-serif;">\n'
        '<div style="font-weight:bold;font-size:28px;margin-bottom:12px;">FEATURE DETECTION — WEBKIT 538</div>\n'
        '<div id="feat-list" style="column-count:2;font-size:22px;line-height:1.6;"></div>\n'
        '<script>\n'
        '  (function() {\n'
        '    var checks = [\n'
        '      ["fetch",             function(){ return typeof fetch !== "undefined"; }],\n'
        '      ["Promise",           function(){ return typeof Promise !== "undefined"; }],\n'
        '      ["XMLHttpRequest",    function(){ return typeof XMLHttpRequest !== "undefined"; }],\n'
        '      ["JSON",              function(){ return typeof JSON !== "undefined"; }],\n'
        '      ["querySelector",     function(){ return typeof document.querySelector !== "undefined"; }],\n'
        '      ["addEventListener",  function(){ return typeof document.addEventListener !== "undefined"; }],\n'
        '      ["localStorage",      function(){ try { return typeof localStorage !== "undefined"; } catch(e){ return false; } }],\n'
        '      ["classList",         function(){ return "classList" in document.createElement("div"); }],\n'
        '      ["flexbox",           function(){ try { return !!(window.CSS && CSS.supports && CSS.supports("display","flex")); } catch(e){ return false; } }],\n'
        '      ["grid",              function(){ try { return !!(window.CSS && CSS.supports && CSS.supports("display","grid")); } catch(e){ return false; } }],\n'
        '      ["Array.includes",    function(){ return typeof Array.prototype.includes === "function"; }],\n'
        '      ["Object.assign",     function(){ return typeof Object.assign === "function"; }],\n'
        '      ["arrow functions",   function(){ try { eval("var _f = () => 1"); return true; } catch(e){ return false; } }],\n'
        '      ["const/let",         function(){ try { eval("const _x=1; let _y=2"); return true; } catch(e){ return false; } }],\n'
        '      ["template literals", function(){ try { eval("var _t = `hi`"); return true; } catch(e){ return false; } }],\n'
        '      ["async/await",       function(){ try { eval("async function _af(){}"); return true; } catch(e){ return false; } }]\n'
        '    ];\n'
        '    var html = "";\n'
        '    for (var i = 0; i < checks.length; i++) {\n'
        '      var ok = false;\n'
        '      try { ok = checks[i][1](); } catch(e) {}\n'
        '      html += "<div style=\\"margin:4px 16px 4px 0;\\">" + (ok ? "\\u2713" : "\\u2717") + " " + checks[i][0] + "</div>";\n'
        '    }\n'
        '    document.getElementById("feat-list").innerHTML = html;\n'
        '  })();\n'
        '</script>\n'
        '</div>\n'
    )


# ------------------------------------------------------------------ #
# CLOCK JS  (ES5 puro — gira su WebKit 538)
# ------------------------------------------------------------------ #

def build_clock_js():
    if not config.ENABLE_CLOCK:
        return ''
    interval_ms = config.CLOCK_INTERVAL_S * 1000
    return (
        '<script>\n'
        '  var _IT_DAYS   = ["Dom","Lun","Mar","Mer","Gio","Ven","Sab"];\n'
        '  var _IT_MONTHS = ["Gen","Feb","Mar","Apr","Mag","Giu","Lug","Ago","Set","Ott","Nov","Dic"];\n'
        '  function _pad(n) { return n < 10 ? "0" + String(n) : String(n); }\n'
        '  function _updateClock() {\n'
        '    var now = new Date();\n'
        '    var ed = document.getElementById("clock-date");\n'
        '    var et = document.getElementById("clock-time");\n'
        '    if (ed) ed.innerHTML = _IT_DAYS[now.getDay()] + " " + _pad(now.getDate()) + " " + _IT_MONTHS[now.getMonth()] + " " + now.getFullYear();\n'
        '    if (et) et.innerHTML = _pad(now.getHours()) + ":" + _pad(now.getMinutes());\n'
        '  }\n'
        '  _updateClock();\n'
        '  var _n = new Date();\n'
        '  var _msToMin = (60 - _n.getSeconds()) * 1000 - _n.getMilliseconds() + 50;\n'
        '  setTimeout(function() { _updateClock(); setInterval(_updateClock, ' + str(interval_ms) + '); }, _msToMin);\n'
        '</script>'
    )

# ------------------------------------------------------------------ #
# GENERAZIONE HTML
# ------------------------------------------------------------------ #

def build_html(data, generated_at, feature_detection=False, capture_errors=False):
    cur   = data['current']
    daily = data['daily']

    temp   = r1(cur['temperature_2m'])
    feels  = r1(cur['apparent_temperature'])
    hum    = round(cur['relative_humidity_2m'])
    wspeed = round(cur['wind_speed_10m'])
    wgust  = round(cur['wind_gusts_10m'])
    wdeg   = cur['wind_direction_10m']
    rain   = r1(cur['precipitation'])
    cloud  = round(cur['cloud_cover'])
    uv     = r1(cur['uv_index'])     if cur.get('uv_index')           is not None else None
    ghi    = round(cur['shortwave_radiation']) if cur.get('shortwave_radiation') is not None else None
    code   = int(cur['weather_code'])

    power  = calc_solar(temp, ghi) if ghi is not None else None

    wind_str = str(wspeed) + ' km/h ' + wind_dir(wdeg)
    if wgust > wspeed:
        wind_str += ' (raffica ' + str(wgust) + ')'

    uv_str  = (str(uv)  + ' (' + uv_level(uv)  + ')') if uv  is not None else '—'
    ghi_str = (str(ghi) + ' W/m²')                     if ghi is not None else '—'

    ts       = format_datetime(generated_at)
    next_upd = (generated_at + datetime.timedelta(seconds=config.PAGE_REFRESH_S)).strftime('%H:%M')

    # ---- sezione solare ----
    solar_html = ''
    if config.ENABLE_SOLAR:
        icon_html  = '<div class="icon-solar">' + solar_icon() + '</div>' if config.SHOW_ICONS else ''
        power_str  = str(r1(power)) if power is not None else '—'
        solar_html = (
            '<div class="solar-section">\n'
            '  <div class="solar-label">PRODUZIONE STIMATA</div>\n'
            '  <div>' + icon_html +
            '  <span class="solar-power">' + power_str + '</span>'
            '  <span class="solar-unit"> kW</span></div>\n'
            '</div>\n'
        )

    # ---- icona condizioni (luna di notte, sole di giorno) ----
    night    = is_night(daily, generated_at)
    icon_cur = '<div class="icon-current">' + wmo_icon(code, night) + '</div>' if config.SHOW_ICONS else ''

    # ---- griglia condizioni ----
    conditions_html = (
        '<div class="conditions-wrap">\n'
        '  <div class="col col-left">\n'
        '    <div class="item"><div class="label">Umidità</div>'
        '<div class="value">' + str(hum) + '%</div></div>\n'
        '    <div class="item"><div class="label">Precipitazioni</div>'
        '<div class="value">' + str(rain) + ' mm</div></div>\n'
        '    <div class="item"><div class="label">Indice UV</div>'
        '<div class="value">' + uv_str + '</div></div>\n'
        '  </div>\n'
        '  <div class="col col-center">\n'
        '    ' + icon_cur + '\n'
        '    <div class="cond-desc">' + wmo_desc(code) + '</div>\n'
        '    <div><span class="temp-big">' + str(temp) + '</span>'
        '<span class="temp-unit">°C</span></div>\n'
        '    <div class="feels">percepiti ' + str(feels) + '°C</div>\n'
        '  </div>\n'
        '  <div class="col col-right">\n'
        '    <div class="item"><div class="label">Vento</div>'
        '<div class="value">' + wind_str + '</div></div>\n'
        '    <div class="item"><div class="label">Copertura nuvolosa</div>'
        '<div class="value">' + str(cloud) + '%</div></div>\n'
        '    <div class="item"><div class="label">Irradianza</div>'
        '<div class="value">' + ghi_str + '</div></div>\n'
        '  </div>\n'
        '</div>\n'
    )

    # ---- previsioni ----
    forecast_html = ''
    if config.ENABLE_FORECAST:
        days_html = ''
        for i in range(min(3, len(daily['time']))):
            iso    = daily['time'][i]
            label  = DAY_LABELS.get(i, day_name_from_iso(iso))
            fcode  = int(daily['weather_code'][i])
            tmax   = round(daily['temperature_2m_max'][i])
            tmin   = round(daily['temperature_2m_min'][i])
            precip = r1(daily['precipitation_sum'][i])
            pprob  = round(daily['precipitation_probability_max'][i])
            uv_max = r1(daily['uv_index_max'][i])
            rad    = daily.get('shortwave_radiation_sum')
            rad_str = (str(r1(rad[i] * 0.277778)) + ' kWh/m²') if rad else '—'
            sunrise = time_from_iso(daily['sunrise'][i]) if daily.get('sunrise') else '—'
            sunset  = time_from_iso(daily['sunset'][i])  if daily.get('sunset')  else '—'
            f_icon = '<div class="icon-forecast">' + wmo_icon(fcode) + '</div>' if config.SHOW_ICONS else ''

            days_html += (
                '<div class="forecast-day">\n'
                '  ' + f_icon + '\n'
                '  <div class="f-day-name">' + label + '</div>\n'
                '  <div class="f-cond">' + wmo_desc(fcode) + '</div>\n'
                '  <div class="f-temps">' + str(tmin) + '° / ' + str(tmax) + '°</div>\n'
                '  <div class="f-row"><div class="f-label">Pioggia</div>'
                '<div class="f-value">' + str(precip) + ' mm (' + str(pprob) + '%)</div></div>\n'
                '  <div class="f-row"><div class="f-label">Indice UV max</div>'
                '<div class="f-value">' + str(uv_max) + ' (' + uv_level(uv_max) + ')</div></div>\n'
                '  <div class="f-row"><div class="f-label">Irraggiamento</div>'
                '<div class="f-value">' + rad_str + '</div></div>\n'
                '  <div class="f-row"><div class="f-label">Alba / Tramonto</div>'
                '<div class="f-value">' + sunrise + ' – ' + sunset + '</div></div>\n'
                '</div>\n'
            )
        forecast_html = (
            '<div class="section-title">PREVISIONI</div>\n'
            '<div class="forecast-wrap">\n' + days_html + '</div>\n'
        )

    # ---- footer ----
    footer_content = 'Aggiornato: ' + ts + ' — prossimo: ' + next_upd
    if config.DEBUG:
        footer_content += (
            ' | CSS: ' + config.CSS_LEVEL +
            ' | Icone: ' + ('sì' if config.SHOW_ICONS else 'no') +
            ' | Display: ' + str(config.DISPLAY_W) + 'x' + str(config.DISPLAY_H) +
            ' | Refresh: ' + str(config.PAGE_REFRESH_S) + 's'
        )

    clock_js    = build_clock_js()
    onerror_js  = _build_onerror_js() if capture_errors else ''
    feat_html   = _build_feature_detection_html() if feature_detection else ''
    overlay_html = _build_debug_overlay_html(config.PAGE_REFRESH_S) if capture_errors else ''

    # ---- header clock placeholder ----
    if config.ENABLE_CLOCK:
        clock_date_el = '<span class="datestamp" id="clock-date">' + ts[:15] + '</span>'
        clock_time_el = '<span class="clock" id="clock-time">' + ts[16:21] + '</span>'
    else:
        clock_date_el = '<span class="datestamp">' + ts + '</span>'
        clock_time_el = ''

    return (
        '<!DOCTYPE html>\n'
        '<html lang="it">\n'
        '<head>\n'
        '  <meta charset="UTF-8">\n'
        '  <meta http-equiv="refresh" content="' + str(config.PAGE_REFRESH_S) + '">\n'
        '  <meta id="metaViewport" name="viewport" content="width=' + str(config.DISPLAY_W) + ', height=' + str(config.DISPLAY_H) + '">\n'
        '  <title>Meteo — Officine Edison Torino</title>\n'
        + onerror_js +
        '  <style>\n' + build_css() + '  </style>\n'
        + build_scaling_js() +
        '</head>\n'
        '<body>\n'
        '  <div class="header">\n'
        '    <div class="location">' + config.LOCATION + '</div>\n'
        '    <div class="header-sub">' + clock_date_el + clock_time_el + '</div>\n'
        '  </div>\n'
        '  <div class="section-title">CONDIZIONI ATTUALI</div>\n'
        + solar_html
        + conditions_html
        + forecast_html +
        '  <div class="footer">' + footer_content + '</div>\n'
        + feat_html
        + overlay_html
        + clock_js +
        '</body>\n'
        '</html>\n'
    )

# ------------------------------------------------------------------ #
# FETCH METEO
# ------------------------------------------------------------------ #

def fetch_weather():
    req = urllib.request.Request(
        API_URL,
        headers={'User-Agent': 'e-paper-dashboard/2.0'}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode('utf-8')
    except urllib.error.URLError as e:
        print('[ERRORE] Fetch meteo fallito: {}'.format(e), file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print('[ERRORE] Errore inatteso: {}'.format(e), file=sys.stderr)
        sys.exit(1)

    data = json.loads(raw)
    if data.get('error'):
        print('[ERRORE] API: {}'.format(data.get('reason', 'sconosciuto')), file=sys.stderr)
        sys.exit(1)

    return data
