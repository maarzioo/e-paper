#!/usr/bin/env python3
"""
Entry point: scarica i dati meteo, genera index.html e lo scrive su disco.
Chiamato da GitHub Actions ogni ora e usabile localmente per test.

Uso:
    python generate.py
"""

import sys
import datetime

import config
from core import fetch_weather, build_html


def main():
    print('Fetch dati meteo...')
    data = fetch_weather()

    print('Generazione HTML...')
    now  = datetime.datetime.now()
    html = build_html(data, now)

    with open(config.OUTPUT, 'w', encoding='utf-8') as f:
        f.write(html)

    print('Scritto {} ({} bytes)'.format(config.OUTPUT, len(html)))


if __name__ == '__main__':
    main()
