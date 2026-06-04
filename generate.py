#!/usr/bin/env python3
"""
Entry point: scarica i dati meteo UNA VOLTA e genera tutti i profili HTML.
Chiamato da GitHub Actions ogni ora e usabile localmente per test.

Uso:
    python3 generate.py
"""

import datetime
from zoneinfo import ZoneInfo

import config
from core import fetch_weather, build_html

# ------------------------------------------------------------------ #
# PROFILI
# Ogni profilo sovrascrive i flag di config.py per quella generazione.
# Una sola chiamata API, N file in output.
# Il pannello debug è attivabile su ogni file con ?debug=1 nell'URL.
# ------------------------------------------------------------------ #

PROFILES = [
    {
        'output':      'index.html',   # produzione: nessun pannello debug
        'overrides':   {},
        'debug_panel': False,
    },
    {
        'output':      'minimal.html', # livello 1: solo HTML/CSS, no JS/icone
        'overrides':   {
            'ENABLE_SOLAR':    False,
            'ENABLE_FORECAST': False,
            'ENABLE_CLOCK':    False,
            'SHOW_ICONS':      False,
            'DEBUG':           False,
        },
        'debug_panel': True,
    },
    {
        'output':      'clock-test.html', # livello 1b: minimal + clock JS (testa setTimeout/setInterval)
        'overrides':   {
            'ENABLE_SOLAR':    False,
            'ENABLE_FORECAST': False,
            'SHOW_ICONS':      False,
            'DEBUG':           False,
        },
        'debug_panel': True,
    },
    {
        'output':      'no-svg.html',  # livello 2: tutto senza icone SVG
        'overrides':   {'SHOW_ICONS': False},
        'debug_panel': True,
    },
    {
        'output':      'debug.html',   # livello 3: dashboard completa
        'overrides':   {'DEBUG': True},
        'debug_panel': True,
    },
]


def _apply(overrides):
    saved = {}
    for k, v in overrides.items():
        saved[k] = getattr(config, k)
        setattr(config, k, v)
    return saved


def _restore(saved):
    for k, v in saved.items():
        setattr(config, k, v)


def main():
    print('Fetch dati meteo...')
    data = fetch_weather()
    now  = datetime.datetime.now(tz=ZoneInfo(config.TIMEZONE))

    for profile in PROFILES:
        saved = _apply(profile.get('overrides', {}))
        html  = build_html(data, now, debug_panel=profile.get('debug_panel', False))
        _restore(saved)

        path = profile['output']
        with open(path, 'w', encoding='utf-8') as f:
            f.write(html)
        print('Scritto {} ({} bytes)'.format(path, len(html)))


if __name__ == '__main__':
    main()
