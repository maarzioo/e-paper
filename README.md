# Dashboard Meteo — Stazione Fotovoltaica

Dashboard meteo per display e-ink industriale **GDS ETL32002** installato sul tetto di **Officine Edison a Torino** (2560 × 1440 px, landscape).

Mostra condizioni meteo attuali, stima di produzione del pannello fotovoltaico e previsioni a 3 giorni.

---

## Architettura

```
GitHub Actions (ogni ora al :05)
  → generate.py scarica Open-Meteo UNA VOLTA
  → genera 5 file HTML statici con dati già incorporati
  → commit + push automatico su GitHub Pages

Display e-ink
  → carica index.html (nessuna chiamata API lato browser)
  → clock aggiornato ogni minuto via JS ES5 (sincronizzato al minuto)
  → pagina si ricarica automaticamente ogni ora (meta refresh)
```

Il browser del dispositivo gira su **Qt WebKit 538.1** (Safari ~7, 2013): l'HTML generato non usa `fetch`, `Promise`, o sintassi ES6+. Tutti i dati sono calcolati lato Python e incorporati nell'HTML statico.

---

## Funzionalità

- **Condizioni attuali** — temperatura, temperatura percepita, umidità, precipitazioni, vento (velocità, direzione, raffiche), copertura nuvolosa, indice UV, irradianza (W/m²)
- **Stima produzione FV** — modello termico standard calcolato lato Python
- **Previsioni a 3 giorni** — icona meteo, descrizione, min/max, precipitazioni, indice UV massimo, irraggiamento giornaliero, alba e tramonto
- **Orologio** aggiornato al minuto, sincronizzato al boundary del minuto (ritardo < 1s)
- **Icone meteo** SVG inline monocromatiche — sole di giorno, falce di luna di notte (WMO 0/1/2)
- **Scaling responsivo** tramite parametri URL `?w=&h=`

---

## Modello di stima della potenza FV

```
T_mod = T_amb + (25 / 800) × G
P     = P_stc × (G / G_stc) × (1 + γ × (T_mod − T_stc))
```

| Parametro | Valore     | Descrizione                        |
|-----------|------------|------------------------------------|
| `P_STC`   | 1.445 kW   | Potenza nominale del pannello      |
| `G_STC`   | 1000 W/m²  | Irradianza in condizioni standard  |
| `T_STC`   | 25 °C      | Temperatura in condizioni standard |
| `γ`       | −0.0029/°C | Coefficiente termico di potenza    |

---

## Configurazione

Tutti i parametri si trovano in `config.py`:

```python
# Coordinate e fuso orario
LATITUDE  = 45.06746916243669
LONGITUDE = 7.656264472723151
TIMEZONE  = 'Europe/Rome'

# Pannello FV
P_STC = 1.445  # kW

# Risoluzione display base
DISPLAY_W = 2560
DISPLAY_H  = 1440
```

### Feature flags

```python
ENABLE_SOLAR    = True    # sezione produzione FV
ENABLE_FORECAST = True    # previsioni 3 giorni
ENABLE_CLOCK    = True    # clock JS minuto-level
SHOW_ICONS      = True    # icone SVG inline
CSS_LEVEL       = 'basic' # 'basic' (CSS table layout — unica opzione stabile)
DEBUG           = False   # footer diagnostico esteso
```

---

## File di test per compatibilità progressiva

Oltre a `index.html` (produzione), vengono generati automaticamente 4 file di test per verificare la compatibilità con WebKit 538:

| File | Cosa testa | Differenze da produzione |
|---|---|---|
| `minimal.html` | CSS table, rendering HTML base | No solar, no forecast, no clock, no icons |
| `clock-test.html` | `setTimeout`/`setInterval` ES5 | No solar, no forecast, no icons |
| `no-svg.html` | Layout completo senza icone SVG | No icons |
| `debug.html` | Dashboard completa | Footer diagnostico esteso |

### Pannello debug (`?debug=1`)

Tutti i file di test supportano il parametro `?debug=1` nell'URL. Attiva un overlay fisso in basso con:

- Dimensioni viewport, scale factor, dimensioni finestra
- Dimensioni fisiche schermo, colorDepth, devicePixelRatio
- Stato connettività e ora locale
- User-Agent completo
- Feature detection: ✓/✗ per fetch, Promise, XHR, flexbox, arrow functions, const/let, ecc.
- Errori JS catturati da `window.onerror`

```
https://maarzioo.github.io/e-paper/debug.html?w=1920&h=1080&debug=1
```

Il pannello è assente da `index.html` (produzione).

---

## Scaling per display

La dashboard usa `DISPLAY_W × DISPLAY_H` come dimensioni base. Il JS in `<head>` legge i parametri URL e scala tutto proporzionalmente:

```
https://maarzioo.github.io/e-paper/?w=2560&h=1440
https://maarzioo.github.io/e-paper/debug.html?w=1920&h=1080&debug=1
```

Senza parametri usa i valori di default da `config.py` (2560×1440).

---

## Esecuzione locale

```bash
python3 generate.py
```

Genera tutti e 5 i file HTML con dati meteo reali. Nessuna dipendenza esterna: solo stdlib Python 3.

---

## Struttura del progetto

```
config.py                        — parametri e feature flags
core.py                          — logica: fetch, calcolo FV, SVG, HTML, debug panel
generate.py                      — entry point: genera tutti i profili HTML
index.html                       — produzione (generato automaticamente)
minimal.html                     — test livello 1: HTML/CSS base
clock-test.html                  — test livello 1b: + clock JS
no-svg.html                      — test livello 2: layout completo senza icone
debug.html                       — test livello 3: dashboard completa + footer esteso
.github/workflows/update.yml     — GitHub Actions: rigenera ogni ora
```
