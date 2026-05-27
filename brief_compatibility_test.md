# Brief per Claude Code — Test di compatibilità progressiva su display e-ink GDS ETL32002

## Contesto del problema

Sto sviluppando una dashboard meteo/fotovoltaica (`index.html`) destinata a un display e-ink industriale **GDS ETL32002** installato sul tetto di un edificio a Torino. Il dispositivo monta **Linux + Qt WebKit 538.1** (vendor di rendering: `einkapp-qt`, basato su QtWebKit, documentazione su https://www.qtweb.net/).

L'attuale `index.html` produce questo errore nei log diagnostici del device:

```
JS ERR: ReferenceError: Can't find variable: fetch
```

Quindi la `fetch()` API **non è disponibile** in questo motore di rendering. Probabilmente mancano anche altre API moderne (async/await runtime, AbortController, possibilmente alcune Array/Object methods). Lo User-Agent osservato è:

```
Mozilla/5.0 (Unknown; Linux) AppleWebKit/538.1 (KHTML, like Gecko) einkapp-qt Safari/538.1
```

Per riferimento: WebKit 538 corrisponde a Safari ~7 / fine 2013, **pre-fetch API, pre-ES2015 nativo completo**.

### Vincoli del dispositivo (da datasheet)

- **Pannello**: 2560×1440 px, 92 ppi, 16 livelli di grigio (4-bit a 0-50°C; 1-bit a -20-0°C)
- **Rapporto contrasto**: minimo 10:1
- **Refresh**: < 2 secondi per aggiornamento pannello; consigliati max 1-2 refresh/min; mai più di 1 ogni 30s
- **Connettività**: 4G LTE — banda limitata, latenza variabile, costi per MB
- **Rendering engine**: Qt WebKit (NON Chromium, NON WebKit moderno)
- **Vendor note ufficiale**: "Qualora il rendering della pagina web non rispecchiasse fedelmente il layout previsto, è necessario includere il Babel Polyfill nell'header della pagina."

### Obiettivo

Determinare empiricamente **quanto in alto posso spingermi sulla scala di complessità** prima che il device smetta di rendere correttamente. Voglio una serie di **file HTML standalone numerati progressivamente**, ognuno aggiunge una sola classe di feature rispetto al precedente. Ogni file va caricato sul device e si verifica visivamente cosa funziona.

## Specifiche generali per TUTTI i livelli

Queste regole valgono per ogni file generato:

1. **Singolo file HTML standalone** — niente file esterni linkati salvo CDN espressamente indicati.
2. **Viewport 2560×1440** ottimizzato; il layout deve essere leggibile a 92 ppi da distanza media.
3. **Palette monocromatica ad alto contrasto**: nero (#000000), bianco (#FFFFFF), e al massimo 2-3 grigi (#333, #666, #BBB). **Niente gradienti, niente ombre soft, niente trasparenze**.
4. **Font**: solo sans-serif di sistema (`font-family: Arial, Helvetica, sans-serif`) a peso ≥400. Niente font web. Dimensioni grandi (titoli ≥48px, corpo ≥24px) per leggibilità a distanza.
5. **Bordi**: netti, almeno 2px, neri puri. Niente `border-radius` esagerati (max 4px), niente outline glow.
6. **DOCTYPE HTML5 + meta charset utf-8 + meta viewport**.
7. **Ogni file deve mostrare in alto un banner di intestazione** con:
   - Titolo: `TEST LIVELLO N — <nome_test>`
   - Timestamp di rendering (calcolato a runtime con `new Date()`)
   - User-Agent (`navigator.userAgent`)
   - Una checklist visiva delle feature attive a quel livello
8. **Banner diagnostico in basso** (sempre presente, anche se il JS principale fallisce):
   - Esito di una serie di feature-detection (vedi sotto)
   - Errori JavaScript catturati via `window.onerror`
9. **Auto-reload disabilitato** in tutti i livelli di test (l'idea è osservare uno stato statico, non testare il refresh).
10. **Tutto il CSS inline nel `<head>`**, tutto il JS inline a fine `<body>`. Niente `<link>` o `<script src>` esterni se non esplicitamente richiesto.

## Sistema di feature-detection (da includere in TUTTI i livelli)

In fondo a ogni pagina, eseguire e mostrare i risultati di questi check (uno per riga, con ✓ o ✗):

```javascript
var checks = {
  'fetch':           typeof fetch !== 'undefined',
  'Promise':         typeof Promise !== 'undefined',
  'XMLHttpRequest':  typeof XMLHttpRequest !== 'undefined',
  'JSON':            typeof JSON !== 'undefined',
  'querySelector':   typeof document.querySelector !== 'undefined',
  'addEventListener':typeof document.addEventListener !== 'undefined',
  'localStorage':    typeof localStorage !== 'undefined',
  'classList':       'classList' in document.createElement('div'),
  'flexbox':         CSS && CSS.supports && CSS.supports('display','flex'),
  'grid':            CSS && CSS.supports && CSS.supports('display','grid'),
  'Array.includes':  typeof Array.prototype.includes === 'function',
  'Object.assign':   typeof Object.assign === 'function',
  'arrow_fns':       (function(){ try { eval('var f = ()=>1'); return true; } catch(e){ return false; } })(),
  'const_let':       (function(){ try { eval('const x=1; let y=2'); return true; } catch(e){ return false; } })(),
  'template_literals':(function(){ try { eval('var x = `t`'); return true; } catch(e){ return false; } })(),
  'async_await':     (function(){ try { eval('async function f(){}'); return true; } catch(e){ return false; } })()
};
```

Non usare sintassi che potrebbe fallire **prima** del check (es. niente arrow functions nello script di check stesso — usare solo `function` ES5 puro).

## Sequenza di test progressiva

### LIVELLO 0 — HTML puro

**Obiettivo**: verificare che il device renderizzi HTML/CSS basilare e che il sistema di feature-detection funzioni.

- Solo HTML statico + CSS
- Niente JS dinamico, **eccetto** lo script di feature-detection in fondo
- Layout: una griglia 2×2 con quattro box (Temperatura, Umidità, Vento, Pressione) con valori **hardcoded fittizi**
- CSS: solo proprietà supportate da WebKit 538 — float/inline-block per il layout, NIENTE flexbox o grid
- Nome file: `test_00_static.html`

### LIVELLO 1 — HTML + CSS moderno

**Obiettivo**: testare flexbox e grid CSS.

- Stesso layout di Livello 0, ma usando **flexbox** per la griglia
- Aggiungere un secondo file `test_01b_grid.html` identico ma con **CSS Grid** al posto di flexbox
- Sempre dati hardcoded
- Nome file: `test_01a_flexbox.html` e `test_01b_grid.html`

### LIVELLO 2 — JS ES5 puro (DOM manipulation)

**Obiettivo**: verificare che JavaScript ES5 + DOM API classiche funzionino.

- Layout flexbox (assumendo Livello 1a passi)
- I valori dei box sono popolati via JS a runtime, ma da un **oggetto JS locale hardcoded** — niente network
- Usare **solo ES5**: `var`, `function`, `for` loop classici, `document.getElementById`, `element.innerHTML`
- Mostrare orario corrente con `new Date()` aggiornato ogni secondo via `setInterval`
- Nome file: `test_02_es5_dom.html`

### LIVELLO 3 — JS ES5 + XMLHttpRequest verso API esterna

**Obiettivo**: verificare che network requests funzionino via XHR (no fetch).

- Tutto come Livello 2, ma i dati meteo vengono presi da **Open-Meteo** via `XMLHttpRequest`
- Endpoint: `https://api.open-meteo.com/v1/forecast?latitude=45.07&longitude=7.66&current=temperature_2m,relative_humidity_2m,wind_speed_10m,surface_pressure&timezone=Europe%2FRome`
- Parsing della risposta con `JSON.parse`
- Gestione errori con `xhr.onerror` e `xhr.onreadystatechange`
- Mostrare visibilmente nella pagina lo stato della richiesta: `IN CORSO` / `OK` / `ERRORE: <dettaglio>`
- Nome file: `test_03_xhr.html`

### LIVELLO 4 — JS ES5 + fetch polyfill XHR-based

**Obiettivo**: verificare che un polyfill inline di `fetch()` (basato su XHR) consenta di scrivere codice fetch-style.

- Stesso comportamento del Livello 3, ma il codice usa **`fetch()`** invece di XHR diretto
- Includere un polyfill inline a inizio script che definisce `window.fetch` solo se non esiste:

```javascript
if (typeof window.fetch === 'undefined') {
  window.fetch = function(url, opts) {
    return new Promise(function(resolve, reject) {
      var xhr = new XMLHttpRequest();
      xhr.open((opts && opts.method) || 'GET', url);
      if (opts && opts.headers) {
        for (var h in opts.headers) { xhr.setRequestHeader(h, opts.headers[h]); }
      }
      xhr.onload = function() {
        resolve({
          ok: xhr.status >= 200 && xhr.status < 300,
          status: xhr.status,
          json: function() { return Promise.resolve(JSON.parse(xhr.responseText)); },
          text: function() { return Promise.resolve(xhr.responseText); }
        });
      };
      xhr.onerror = function() { reject(new TypeError('Network request failed')); };
      xhr.send((opts && opts.body) || null);
    });
  };
}
```

- **Attenzione**: questo polyfill richiede `Promise`. Se il feature-detect del Livello 0 mostra `Promise: ✗`, allora bisogna aggiungere anche un polyfill di Promise. In tal caso usare `es6-promise` da CDN o inline.
- Nome file: `test_04_fetch_polyfill.html`

### LIVELLO 5 — fetch polyfill + Promise polyfill (se necessario)

**Obiettivo**: testare l'aggiunta di Promise polyfill se mancante.

- Tutto come Livello 4, ma con polyfill di Promise inline (versione minimale, max ~3KB) prima del polyfill di fetch
- Usare la versione minimale di `promise-polyfill` adattata inline (NON da CDN, per testare offline-resilience)
- Nome file: `test_05_promise_polyfill.html`

### LIVELLO 6 — Babel polyfill ufficiale via CDN

**Obiettivo**: replicare la raccomandazione ufficiale del vendor GDS.

- Stesso codice del Livello 4, ma in cima al `<head>` aggiungere:

```html
<script src="https://cdn.jsdelivr.net/npm/babel-polyfill@6.26.0/dist/polyfill.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/whatwg-fetch@3.6.20/dist/fetch.umd.js"></script>
```

- Il resto del JS può usare `fetch()` direttamente senza polyfill inline
- Nome file: `test_06_babel_cdn.html`

### LIVELLO 7 — Sintassi ES6+ moderna

**Obiettivo**: testare se WebKit 538 (con o senza polyfill) accetta sintassi moderna a livello di PARSER, non solo di runtime.

⚠️ Nota critica: i polyfill **non risolvono problemi di sintassi**. Se WebKit 538 non parsa `const`, `let`, arrow functions, template literals, allora l'intero script verrà rifiutato all'inizio. Questo livello serve a verificare il limite del parser.

- Riscrivere il codice del Livello 4 usando: `const`/`let`, arrow functions, template literals, destructuring base, `Array.prototype.map/filter`
- Nome file: `test_07_es6_syntax.html`

### LIVELLO 8 — async/await

**Obiettivo**: testare se il parser accetta async/await.

- Come Livello 7 ma con `async function` e `await` per le chiamate fetch
- Nome file: `test_08_async_await.html`

### LIVELLO 9 — Versione finale realistica

**Obiettivo**: replicare la complessità della dashboard `index.html` originale, ma usando solo le feature che hanno passato i livelli precedenti.

- A questo punto si conoscono i limiti reali; produrre una versione di `index.html` che usi:
  - Il livello più alto di sintassi che ha funzionato
  - Le API che hanno funzionato (XHR o fetch polyfillato)
  - Il modello PV semplificato già presente in `index.html`
  - Open-Meteo come fonte dati
  - Calcolo solare (sunrise/sunset, UV index, radiazione)
- Nome file: `test_09_final_index.html`

## Output atteso da Claude Code

Per ciascun livello, generare il file HTML completo e funzionante secondo le specifiche sopra. I file devono essere:

1. **Autocontenuti** e immediatamente caricabili sul device per il test
2. **Visivamente identificabili** — ogni livello mostra chiaramente in alto quale livello è e cosa sta testando
3. **Diagnostici** — anche in caso di fallimento parziale, il banner in basso deve mostrare cosa è andato storto

Generare anche un file riassuntivo `README_test_protocol.md` che spieghi:
- Come caricare i file sul device (assumere upload via portale GDS DMS o copia su webserver locale)
- L'ordine di test consigliato
- Una tabella vuota da compilare con i risultati per ciascun livello (colonne: file, render OK, dati visualizzati OK, errori JS, note)
- Una sezione "Interpretazione dei risultati" che spieghi cosa fare in base al primo livello che fallisce

## Note finali

- **Non includere riferimenti a font esterni**, anche se Google Fonts dovesse funzionare — sono un fattore di latenza e di possibile fallimento su 4G.
- **Tutti i fetch verso Open-Meteo** devono includere un timeout di 10 secondi e gestione dell'errore visibile.
- **I valori meteo hardcoded** nei livelli 0-2 devono essere plausibili per Torino in stagione corrente (es. T=22°C, RH=55%, vento=8 km/h, pressione=1015 hPa).
- I file devono essere salvati in `/home/claude/test_levels/` per essere poi presentati all'utente.
