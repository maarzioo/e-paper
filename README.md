# Dashboard Meteo — Stazione Fotovoltaica

Dashboard meteo a pagina singola pensata per un display e-paper (1200 × 1600 px).  
Mostra le condizioni meteo attuali, la stima di produzione del pannello fotovoltaico e le previsioni a 3 giorni per la sede di **Officine Edison a Torino**.

Non richiede build, nessuna dipendenza, nessuna chiave API.

---

## Funzionalità

- **Condizioni attuali** — temperatura, temperatura percepita, umidità, precipitazioni, vento (velocità, direzione, raffiche), copertura nuvolosa, indice UV, irradianza (W/m²)
- **Stima produzione FV** — calcolo fisico in tempo reale basato su irradianza e temperatura
- **Previsioni a 3 giorni** — icona meteo, descrizione, min/max, precipitazioni, indice UV massimo, irraggiamento giornaliero, alba e tramonto
- **Aggiornamento automatico** ogni ora tramite [Open-Meteo](https://open-meteo.com/) (API gratuita, senza registrazione)
- **Orologio** aggiornato al secondo
- **Scaling responsive** tramite parametri URL `?w=&h=`

---

## Modello di stima della potenza FV

La potenza istantanea viene calcolata con il modello termico standard:

```
T_mod = T_amb + (25 / 800) × G
P     = P_stc × (G / G_stc) × (1 + γ × (T_mod − T_stc))
```

| Parametro | Valore    | Descrizione                        |
|-----------|-----------|------------------------------------|
| `P_stc`   | 1.445 kW  | Potenza nominale del pannello      |
| `G_stc`   | 1000 W/m² | Irradianza in condizioni standard  |
| `T_stc`   | 25 °C     | Temperatura in condizioni standard |
| `γ`       | −0.0029/°C| Coefficiente termico di potenza    |

`G` e `T_amb` vengono letti in tempo reale dall'API meteo.  
Per adattare la dashboard a un impianto diverso, modifica `P_STC` in `index.html`.

---

## Configurazione

Tutti i parametri configurabili si trovano nella sezione `CONFIGURATION` di `index.html`:

```js
var LATITUDE           = 45.50601919052363;
var LONGITUDE          = 9.164928488052135;
var TIMEZONE           = 'Europe/Rome';
var WEATHER_REFRESH_MS = 60 * 60 * 1000; // 1 ora
```

E nella funzione `renderCurrent()`:

```js
var P_STC = 1.445; // kW — potenza nominale del pannello
```

---

## Scaling per display

La dashboard è progettata per una risoluzione base di 1200 × 1600 px.  
Per adattarla a display di dimensioni diverse, passa le dimensioni reali come parametri URL:

```
index.html?w=800&h=1200
```

Tutti i font e gli spaziature vengono scalati proporzionalmente.

---

## Struttura del progetto

```
index.html   — unico file, auto-contenuto (HTML + CSS + JS inline)
```
