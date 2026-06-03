#!/usr/bin/env python3
"""
Entry point: scarica i dati meteo UNA VOLTA e genera tutti i profili HTML.
Chiamato da GitHub Actions ogni ora e usabile localmente per test.

Uso:
    python3 generate.py
"""

import datetime

import config
from core import fetch_weather, build_html

# ------------------------------------------------------------------ #
# PROFILI
# Ogni profilo sovrascrive i flag di config.py per quella generazione.
# Una sola chiamata API, N file in output.
# ------------------------------------------------------------------ #

PROFILES = [
    {
        'output': 'index.html',
        'overrides': {},
        'feature_detection': False,
        'capture_errors':    False,
    },
    {
        'output': 'minimal.html',
        'overrides': {
            'ENABLE_SOLAR':    False,
            'ENABLE_FORECAST': False,
            'ENABLE_CLOCK':    False,
            'SHOW_ICONS':      False,
            'DEBUG':           False,
        },
        'feature_detection': True,
        'capture_errors':    False,
    },
    {
        'output': 'no-svg.html',
        'overrides': {
            'SHOW_ICONS': False,
        },
        'feature_detection': False,
        'capture_errors':    False,
    },
    {
        'output': 'debug.html',
        'overrides': {
            'DEBUG': True,
        },
        'feature_detection': True,
        'capture_errors':    True,
    },
    {
        'output': 'flexbox.html',
        'overrides': {
            'DEBUG':     True,
            'CSS_LEVEL': 'flexbox',
        },
        'feature_detection': True,
        'capture_errors':    True,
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
    now  = datetime.datetime.now()

    for profile in PROFILES:
        saved = _apply(profile.get('overrides', {}))
        html  = build_html(
            data, now,
            feature_detection=profile.get('feature_detection', False),
            capture_errors=profile.get('capture_errors', False),
        )
        _restore(saved)

        path = profile['output']
        with open(path, 'w', encoding='utf-8') as f:
            f.write(html)
        print('Scritto {} ({} bytes)'.format(path, len(html)))


if __name__ == '__main__':
    main()
