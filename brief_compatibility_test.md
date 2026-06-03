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

## Feature detection — valori attesi su WebKit 538

| Feature | Atteso su device | Motivo |
|---|---|---|
| fetch | ✗ | Non disponibile su WebKit 538 |
| Promise | ✗ | ES2015, non nativo su Safari 7 |
| XMLHttpRequest | ✓ | Disponibile da sempre |
| JSON | ✓ | Disponibile da Safari 4 |
| querySelector | ✓ | Disponibile da Safari 3.1 |
| addEventListener | ✓ | Disponibile da Safari 1 |
| localStorage | ✓ / ✗ | Dipende dalla configurazione del browser |
| classList | ✓ | Disponibile da Safari 7 |
| flexbox | ✗ / ✓ | Incerto — testato come rotto su WebKit 538 |
| grid | ✗ | Non supportato |
| Array.includes | ✗ | ES2016 |
| Object.assign | ✗ | ES2015 |
| arrow functions | ✗ | ES2015 parser |
| const/let | ✗ | ES2015 parser |
| template literals | ✗ | ES2015 parser |
| async/await | ✗ | ES2017 parser |

Se sul device `XMLHttpRequest`, `JSON`, `querySelector`, `addEventListener` risultano ✗, c'è un problema più fondamentale nel browser (configurazione restrittiva, modalità sandbox, ecc.).
