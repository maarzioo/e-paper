# Brief — Test di compatibilità su display e-ink GDS ETL32002

## Stato attuale (aggiornato 2026-06-03)

**L'architettura è stata completamente riscritta.** Il problema originale (`fetch not found`) è risolto spostando tutta la logica lato Python. Il browser del device non fa più chiamate di rete.

La sequenza di test descritta sotto è quella da eseguire **in presenza sul device** per verificare cosa funziona e cosa no su WebKit 538.1.

---

## Contesto del problema originale

Il display monta **Linux + Qt WebKit 538.1** (`einkapp-qt`). User-Agent:

```
Mozilla/5.0 (Unknown; Linux) AppleWebKit/538.1 (KHTML, like Gecko) einkapp-qt Safari/538.1
```

WebKit 538 corrisponde a Safari ~7 / fine 2013. Limitazioni note:
- `fetch()` non disponibile → era la causa dell'errore originale
- No Promise nativo, no async/await, no arrow functions, no const/let, no template literals
- Solo ES5: `var`, `function`, `for`, `document.getElementById`, `XMLHttpRequest`

**Soluzione adottata**: Python genera HTML statico ogni ora via GitHub Actions. Il browser carica una pagina con dati già incorporati, zero chiamate di rete lato client.

---

## Vincoli del dispositivo

- **Pannello**: 2560×1440 px, 92 ppi, 16 livelli di grigio (4-bit a 0-50°C; 1-bit sotto 0°C)
- **Rapporto contrasto**: minimo 10:1
- **Refresh e-ink**: max 1-2/min; mai più di 1 ogni 30s → clock JS aggiorna ogni 60s
- **Connettività**: 4G LTE — banda limitata, costi per MB → una sola pagina statica
- **Nessuna tastiera**: URL configurato nel DMS, non modificabile sul posto senza accesso admin
- **Temperatura esterna**: 35°C+ → sopra 50°C il display cade a 1-bit (solo B/N)
- **Vendor note**: "Qualora il rendering non rispecchiasse il layout previsto, includere Babel Polyfill nell'header" — non necessario con l'architettura statica attuale

---

## Cambiamenti architetturali rispetto alla versione originale

| Aspetto | Prima (problematica) | Dopo (attuale) |
|---|---|---|
| Fetch dati meteo | JS lato browser → `fetch()` → errore WebKit 538 | Python → `urllib` → HTML statico |
| Compatibilità JS | ES6+ non supportato → crash | ES5 puro, zero chiamate di rete |
| Aggiornamento dati | Ogni caricamento pagina (falliva) | Ogni ora via GitHub Actions |
| Clock | `setInterval` dal load (ritardo fino a 59s) | `setTimeout` sincronizzato al minuto → ritardo < 1s |
| Icone | N/A | SVG inline monocromatiche (sole/luna/nuvole) |
| Scaling | URL `?w=&h=` → `scaleFactor = Math.min(w/BASE_W, h/BASE_H)` | Invariato, ripristinato dopo refactoring |
| Layout CSS | Flexbox (instabile su WebKit 538) | CSS table display (garantito) |
| Debug | `?debug=1` → overlay runtime | Stesso pannello, aggiornato: UA + scale + colorDepth + feature detection |

---

## File di test disponibili su GitHub Pages

```
https://maarzioo.github.io/e-paper/minimal.html          ← livello 1
https://maarzioo.github.io/e-paper/clock-test.html       ← livello 1b
https://maarzioo.github.io/e-paper/no-svg.html           ← livello 2
https://maarzioo.github.io/e-paper/debug.html            ← livello 3
https://maarzioo.github.io/e-paper/                      ← produzione
```

Aggiungere `?debug=1` a qualsiasi URL di test per attivare il pannello diagnostico.
Aggiungere `?w=2560&h=1440` per forzare la risoluzione del device.
Combinare: `debug.html?w=2560&h=1440&debug=1`

---

## Sequenza di test in presenza

### Livello 1 — `minimal.html?debug=1`

**Testa**: CSS table layout, rendering HTML base, JS di scaling in head.  
**Non testa**: clock, icone SVG, layout completo.

Esito atteso OK:
- Testo visibile, font corretti
- Pannello verde in basso visibile
- UA: `AppleWebKit/538.1 ... einkapp-qt`
- `colorDepth: 4` o `16` (greyscale e-ink)
- `online: true`
- Nessun errore JS in rosso

Se fallisce → problema nel CSS base o nel JS di scaling (unico JS presente).

---

### Livello 1b — `clock-test.html?debug=1`

**Testa**: `setTimeout` e `setInterval` ES5 (clock live).  
**Non testa**: icone, layout completo.

Esito atteso OK:
- L'ora in alto si aggiorna ogni minuto
- Dopo 2 minuti di attesa l'ora è corretta
- Nessun errore JS

Se fallisce (clock fermo) → `setTimeout`/`setInterval` non funzionano.  
Azione: `ENABLE_CLOCK = False` in `config.py` → il device mostra l'ora di generazione statica.

---

### Livello 2 — `no-svg.html?debug=1`

**Testa**: layout a 3 colonne, sezione solare, previsioni, tutti i dati meteo reali, senza SVG.

Esito atteso OK:
- 3 colonne allineate (umidità | temperatura+icona | vento)
- Sezione "PRODUZIONE STIMATA" con valore kW
- Previsioni OGGI/DOMANI/DOPODOMANI visibili
- Footer con timestamp recente (entro l'ultima ora)

Se fallisce → il problema è nel layout completo o in una sezione specifica. Usare `?debug=1` per vedere errori JS.

---

### Livello 3 — `debug.html?debug=1`

**Testa**: tutto il livello 2 + icone SVG inline.

Esito atteso OK:
- Icone meteo visibili (sole/luna/nuvola/pioggia)
- Icona condizioni attuali corretta (sole di giorno, luna di notte)
- Icone previsioni visibili
- Nessuna differenza di layout rispetto a `no-svg.html`

Se fallisce (icone invisibili o corrotte) → SVG inline non supportato o bug nel path.  
Azione: `SHOW_ICONS = False` in `config.py`.

---

### Produzione — `index.html`

Solo dopo aver verificato i livelli precedenti.

Esito atteso OK:
- Identico a `debug.html` ma senza pannello verde
- Footer: "Aggiornato: [timestamp] — prossimo: [ora futura]"
- Clock si aggiorna ogni minuto

---

## Tabella risultati (da compilare in presenza)

| File | Render OK | Clock OK | Layout OK | Icone OK | colorDepth | UA WebKit | Errori JS | Note |
|---|---|---|---|---|---|---|---|---|
| minimal.html | | — | — | — | | | | |
| clock-test.html | | | — | — | | | | |
| no-svg.html | | | | — | | | | |
| debug.html | | | | | | | | |
| index.html | | | | | | | | |

---

## Interpretazione dei risultati

| Primo livello che fallisce | Causa probabile | Azione |
|---|---|---|
| minimal.html | CSS table o JS scaling | Verificare errori JS nel pannello; testare senza `?debug=1` |
| clock-test.html | `setTimeout`/`setInterval` | `ENABLE_CLOCK = False` |
| no-svg.html | Layout completo o dati | Guardare quale sezione manca; errori JS nel pannello |
| debug.html | SVG inline | `SHOW_ICONS = False` |

Se **tutto funziona**: `index.html` è pronto per produzione stabile.

---

## Feature detection — guida di riferimento per il debug

Per ogni feature: valore atteso sul device, se il nostro codice la usa, e cosa fare se risulta ✗.

---

### `fetch` — Atteso: ✗

**Cos'è**: API moderna per HTTP requests, alternativa a XMLHttpRequest.  
**Nostro codice la usa?** No — il refactoring l'ha eliminata completamente. Python fa il fetch, non il browser.  
**Se ✗**: normale, nessun impatto.  
**Se ✓**: inaspettato su WebKit 538, probabilmente il device ha un browser aggiornato o polyfillato.

---

### `Promise` — Atteso: ✗

**Cos'è**: meccanismo per gestire operazioni asincrone in modo concatenabile.  
**Nostro codice la usa?** No — ES5 puro, nessun async.  
**Se ✗**: normale, nessun impatto sulla dashboard attuale.  
**Se ✓**: il device supporta più di quanto atteso.

---

### `XMLHttpRequest` — Atteso: ✓

**Cos'è**: API classica per HTTP requests, disponibile da Internet Explorer 5 (1999).  
**Nostro codice la usa?** No — ma è un indicatore fondamentale: se manca, il browser è in una modalità molto restrittiva.  
**Se ✗**: problema grave — il browser è sandboxed o configurato in modo anomalo. Contattare il vendor GDS.

---

### `JSON` — Atteso: ✓

**Cos'è**: API per parsing/serializzazione di dati JSON (`JSON.parse`, `JSON.stringify`).  
**Nostro codice la usa?** No direttamente nell'HTML, ma è un indicatore di salute del JS engine.  
**Se ✗**: problema grave — JS engine molto limitato. Verificare UA e versione browser.

---

### `querySelector` — Atteso: ✓

**Cos'è**: `document.querySelector()` — seleziona elementi DOM con selettori CSS.  
**Nostro codice la usa?** No — usiamo `document.getElementById()` che è più vecchio e più sicuro.  
**Se ✗**: il browser è molto datato. Il nostro codice usa solo `getElementById` quindi funziona comunque.

---

### `addEventListener` — Atteso: ✓

**Cos'è**: metodo per agganciare eventi al DOM.  
**Nostro codice la usa?** No direttamente.  
**Se ✗**: bassa priorità per noi, ma indica un browser molto vecchio.

---

### `localStorage` — Atteso: ✓ o ✗

**Cos'è**: storage persistente nel browser (chiave/valore).  
**Nostro codice la usa?** No.  
**Se ✗**: normale in ambienti embedded o con storage disabilitato. Nessun impatto.

---

### `classList` — Atteso: ✓

**Cos'è**: API moderna per gestire classi CSS degli elementi (`el.classList.add`, `.remove`, `.toggle`).  
**Nostro codice la usa?** No — manipoliamo solo `style` e `innerHTML`.  
**Se ✗**: nessun impatto diretto, ma indica WebKit molto vecchio.

---

### `flexbox` — Atteso: ✗ (o ✓ ma instabile)

**Cos'è**: sistema di layout CSS moderno (`display: flex`).  
**Nostro codice la usa?** No — usiamo `display: table` (CSS_LEVEL = 'basic'). Flexbox è stato testato e risulta rotto.  
**Se ✗**: confermato — corretta scelta di usare CSS table.  
**Se ✓**: tecnicamente il browser lo dichiara supportato, ma visivamente potrebbe comunque essere rotto (come sul PC). Non cambiare CSS_LEVEL.

---

### `grid` — Atteso: ✗

**Cos'è**: sistema di layout CSS a griglia (`display: grid`).  
**Nostro codice la usa?** No.  
**Se ✗**: normale, nessun impatto.

---

### `Array.includes` — Atteso: ✗

**Cos'è**: metodo ES2016 per verificare se un array contiene un valore.  
**Nostro codice la usa?** No — ES5 puro.  
**Se ✗**: normale, nessun impatto.

---

### `Object.assign` — Atteso: ✗

**Cos'è**: metodo ES2015 per copiare proprietà tra oggetti.  
**Nostro codice la usa?** No — ES5 puro.  
**Se ✗**: normale, nessun impatto.

---

### `arrow functions` — Atteso: ✗ ⚠️

**Cos'è**: sintassi ES2015 `() => {}` — problema a livello di **parser**, non di runtime.  
**Nostro codice la usa?** No — ES5 puro con `function(){}`.  
**Se ✗**: normale e atteso. Conferma che usare ES5 è la scelta giusta.  
**Se ✓**: il browser è più moderno di quanto pensassimo — in futuro potremmo usare ES6.  
**⚠️ Importante**: se per errore finisse una arrow function nell'HTML generato, l'intero `<script>` fallirebbe silenziosamente (errore di parsing, non di runtime). Questo è il motivo per cui il nostro codice è strettamente ES5.

---

### `const/let` — Atteso: ✗ ⚠️

**Cos'è**: dichiarazioni di variabile ES2015 — problema di **parser**.  
**Nostro codice la usa?** No — solo `var`.  
**Se ✗**: normale. Stesso rischio delle arrow functions: una sola `const` nell'HTML romperebbe tutto lo script silenziosamente.

---

### `template literals` — Atteso: ✗ ⚠️

**Cos'è**: stringhe con backtick ES2015 `` `testo ${variabile}` `` — problema di **parser**.  
**Nostro codice la usa?** No.  
**Se ✗**: normale. Stesso rischio: un backtick in uno script romperebbe tutto il blocco.

---

### `async/await` — Atteso: ✗

**Cos'è**: sintassi ES2017 per codice asincrono — problema di **parser**.  
**Nostro codice la usa?** No.  
**Se ✗**: normale, nessun impatto.

---

## Valori pannello debug — riferimento rapido

### `colorDepth`
| Valore | Significato |
|---|---|
| `4` | 16 livelli di grigio (modalità e-ink 4-bit, 0-50°C) — atteso |
| `1` | Solo bianco/nero (modalità e-ink 1-bit, sopra 50°C o sotto 0°C) |
| `24` | Browser moderno su PC (non il device) |
| `8` | Display a 256 colori — inatteso |

### `scale`
| Valore | Significato |
|---|---|
| `1.000` | ?w=2560&h=1440 — risoluzione nativa, tutto a dimensioni reali |
| `< 1.000` | URL con ?w e/o ?h inferiori a 2560×1440 — tutto scalato proporzionalmente |
| `?` | scaleFactor non definito — errore nel JS di scaling |

### `window` vs `screen`
- `screen: WxH` = dimensioni fisiche del display come le vede il browser
- `window: WxH` = dimensioni del viewport attuale (dipende da zoom, frame, ecc.)
- Sul device i due valori dovrebbero coincidere se il browser è a schermo intero

### UA atteso sul device
```
Mozilla/5.0 (Unknown; Linux) AppleWebKit/538.1 (KHTML, like Gecko) einkapp-qt Safari/538.1
```
Se l'UA è diverso (es. Chrome, Safari moderno), stai guardando un browser diverso dal device reale.
