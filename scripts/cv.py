#!/usr/bin/env python3
"""
Il curriculum in tre lingue, da HTML a PDF con WeasyPrint (font Inter installato nel sistema).

    pip install weasyprint
    python3 scripts/cv.py            # scrive public/cv/Gianlivio-Iemolo-CV-{IT,EN,ES}.pdf
"""
import html
import json
import os
import re
import sys

from weasyprint import HTML

QUI = os.path.dirname(os.path.abspath(__file__))
USCITA = os.path.join(QUI, "..", "public", "cv")

FONT = os.path.join(QUI, "..", "public", "manifesto", "font")

# Lo stile del sito manifesto, in sobrio, su una colonna sola con il margine dell'edizione critica:
# a sinistra, in IBM Plex Mono, date, luoghi ed etichette; a destra, in Inter, il lavoro. La testata nera
# con il nome in Anton e il nastro giallo dei servizi; due soli accenti: il giallo per la struttura
# (nastro, titoli delle sezioni), il rosso per i punti degli elenchi.
CSS = """
@font-face { font-family: Anton; src: url(FONT/anton-latin-400-normal.woff2), url(FONT/anton-latin-ext-400-normal.woff2); }
@font-face { font-family: Plex; font-weight: 400; src: url(FONT/ibm-plex-mono-latin-400-normal.woff2), url(FONT/ibm-plex-mono-latin-ext-400-normal.woff2); }
@font-face { font-family: Plex; font-weight: 500; src: url(FONT/ibm-plex-mono-latin-500-normal.woff2), url(FONT/ibm-plex-mono-latin-ext-500-normal.woff2); }
@page { size: A4; margin: 26pt 36pt 26pt;
  @bottom-left { content: "GIANLIVIO IEMOLO · CV"; font: 400 6.6pt Plex; letter-spacing: .08em; color: #8A8B85; }
  @bottom-right { content: counter(page) " / " counter(pages); font: 400 6.6pt Plex; color: #8A8B85; } }
@page :first { margin-top: 0; }
* { margin: 0; padding: 0; box-sizing: border-box; }
body { font-family: Inter; color: #151515; font-size: 7.9pt; line-height: 1.28; }
header { margin: 0 -36pt 12pt; background: #151515; color: #F1ECE0; padding: 18pt 36pt 0; }
h1 { font: 400 31pt/1 Anton; letter-spacing: .015em; }
.titolo { font: 500 8.6pt Plex; color: #FFD23F; letter-spacing: .02em; margin-top: 4pt; padding-bottom: 10pt; }
.nastro { margin: 0 -36pt; padding: 3.6pt 36pt 3.2pt; background: #FFD23F; color: #151515;
  font: 500 6.6pt Plex; text-transform: uppercase; letter-spacing: .1em; white-space: nowrap; overflow: hidden; }
section { margin-bottom: 0; }
h2 { margin: 5pt 0 7.5pt; font: 400 10.4pt/1 Anton; text-transform: uppercase; letter-spacing: .04em; page-break-after: avoid; }
/* la riga gialla sta su uno span dentro il titolo: con display:table il PDF taggato annidava più titoli H2 uno nell'altro */
h2 span { padding: 0 1pt 1.6pt; border-bottom: 2.6pt solid #FFD23F; }
/* ogni riga: il margine a sinistra, il testo a destra */
.riga { position: relative; padding-left: 124pt; margin-bottom: 3.2pt; }
/* un lavoro lungo può continuare nella pagina dopo, ma mai il solo titolo in fondo né un punto spezzato */
.riga h3, .riga h3 + p { page-break-after: avoid; }
li, .riga.breve { page-break-inside: avoid; }
p, li { orphans: 2; widows: 2; }
.margine { position: absolute; left: 0; top: .6pt; width: 112pt; font: 400 6.6pt/1.42 Plex; color: #6B6B66; }
.margine .data { display: block; font-weight: 500; color: #151515; }
.margine span { display: block; }
.riga h3 { font-size: 8.7pt; font-weight: 700; line-height: 1.3; }
.riga p + p, .riga h3 + p { margin-top: 1.6pt; }
.sotto { color: #4A4A45; }
.breve h3, .breve .sotto { display: inline; }
.breve .sotto::before { content: " — "; }
.riga.breve { margin-bottom: 1.2pt; }
.riga.ultima { margin-bottom: 8pt; }
.intro p { font-size: 8.5pt; line-height: 1.34; }
.intro p + p { margin-top: 3pt; font-size: 8pt; }
b { font-weight: 600; }
a { color: inherit; text-decoration: none; }
ul { list-style: none; margin-top: 2pt; }
li { padding-left: 9pt; text-indent: -6.8pt; margin-top: 1.4pt; }
li::before { content: ""; display: inline-block; width: 3pt; height: 3pt; margin: 0 3.8pt .9pt 0; background: #FF3B1F; text-indent: 0; }
.valori { font-size: 7.8pt; }
""".replace("FONT/", "file://" + os.path.abspath(FONT) + "/")


def e(s):
    """Il testo con **grassetto** in HTML."""
    s = html.escape(s, quote=False)
    parti = s.split("**")
    return "".join(f"<b>{p}</b>" if i % 2 else p for i, p in enumerate(parti))


DOMINIO = re.compile(r"\b[a-z0-9-]+(?:\.[a-z0-9-]+)+(?:/[\w./-]*)?")


def collega(x):
    """Un recapito o un indirizzo come link cliccabile nel PDF."""
    t = html.escape(x, quote=False)
    if "@" in x:
        return f'<a href="mailto:{x}">{t}</a>'
    if x.startswith("+"):
        return f'<a href="tel:{x.replace(" ", "")}">{t}</a>'
    if DOMINIO.fullmatch(x):
        return f'<a href="https://{x}">{t}</a>'
    return t


def con_link(s):
    """Il testo di una riga di dettaglio, con gli indirizzi dei siti cliccabili."""
    return DOMINIO.sub(lambda m: f'<a href="https://{m[0]}">{m[0]}</a>', e(s))


ANNO = re.compile(r"\d{4}")


def margine(parti, data=True):
    """La colonna di sinistra: la prima parte (la data) in evidenza, le altre sotto, una per riga."""
    if not parti:
        return '<div class="margine"></div>'
    testa, *resto = parti
    return ('<div class="margine">' + (f'<span class="data">{con_link(testa)}</span>' if data else f"<span>{con_link(testa)}</span>")
            + "".join(f"<span>{con_link(x)}</span>" for x in resto) + "</div>")


def voce(v):
    """Un lavoro: date, luogo e sito nel margine; titolo, descrizione e punti a destra."""
    out = ['<div class="riga">', margine(v["meta"].split(" · ")), f"<h3>{e(v['titolo'])}</h3>"]
    if v.get("testo"):
        out.append(f"<p>{e(v['testo'])}</p>")
    if v.get("punti"):
        out.append("<ul>" + "".join(f"<li>{e(p)}</li>" for p in v["punti"]) + "</ul>")
    return "".join(out) + "</div>"


def breve(v):
    """Un titolo di studio o un'esperienza breve: nel margine solo gli anni, ente e luogo sotto il titolo."""
    parti = v["meta"].split(" · ")
    anni = [x for x in parti if ANNO.fullmatch(x.strip()) or re.fullmatch(r"\d{4} (e|and|y) \d{4}", x)]
    altro = [x for x in parti if x not in anni]
    return (f'<div class="riga breve">{margine(anni)}<h3>{e(v["titolo"])}</h3>'
            + (f'<p class="sotto">{con_link(" · ".join(altro))}</p>' if altro else "") + "</div>")


def etichetta(nome, corpo, classe=""):
    """Una riga con l'etichetta nel margine (contatti, lingue, voci dello stack)."""
    return f'<div class="riga breve{classe}"><div class="margine"><span class="data">{e(nome)}</span></div><p>{corpo}</p></div>'


def pagina(d):
    a = d["lato"]
    *principali, (titolo_x, voci_x), (titolo_f, voci_f) = d["sezioni"]
    corpo = ['<section class="intro">',
             etichetta(a["contatti"], " · ".join(collega(x) for x in a["recapiti"]) + "<br>" + " · ".join(collega(x) for x in a["link"])),
             etichetta(a["lingue"], " · ".join(e(x) for x in a["idiomi"]), " ultima"),
             f"<h2><span>{d['profilo'][0]}</span></h2>",
             '<div class="riga">' + margine([]) + "".join(f"<p>{e(p)}</p>" for p in d["profilo"][1:]) + "</div></section>",
             "<section><h2><span>Stack</span></h2>" + "".join(etichetta(k, e(v), " valori") for k, v in a["stack"]) + "</section>"]
    for titolo, voci in principali:
        corpo.append(f"<section><h2><span>{titolo}</span></h2>" + "".join(voce(v) for v in voci) + "</section>")
    for titolo, voci in ((titolo_f, voci_f), (titolo_x, voci_x)):
        corpo.append(f"<section><h2><span>{titolo}</span></h2>" + "".join(breve(v) for v in voci) + "</section>")

    return f"""<!doctype html><html lang="{d['lang']}"><head><meta charset="utf-8"><title>Gianlivio Iemolo — CV</title><meta name="author" content="Gianlivio Iemolo">
<style>{CSS}</style></head><body>
<header><h1>GIANLIVIO IEMOLO</h1><p class="titolo">Full Stack Web Developer · Freelance</p><p class="nastro">{d['nastro']}</p></header>
<main>{''.join(corpo)}</main></body></html>"""


STACK = {
    "it": ["Linguaggi", "Front-end", "Back-end / Dati", "Integrazioni", "Tracciamento / SEO", "Piattaforme", "Tooling", "AI"],
    "en": ["Languages", "Front-end", "Back-end / Data", "Integrations", "Tracking / SEO", "Platforms", "Tooling", "AI"],
    "es": ["Lenguajes", "Front-end", "Back-end / Datos", "Integraciones", "Seguimiento / SEO", "Plataformas", "Herramientas", "IA"],
}
STACK_VALORI = [
    "JavaScript · TypeScript · PHP · SQL · Python",
    "HTML · CSS/SASS · Tailwind · React · Next.js · Vue.js",
    "Node.js · Laravel · MySQL · PostgreSQL/Prisma · Supabase",
    "REST API · Webhook · OAuth 2.0 · Cron",
    "GTM · GA4 · Consent Mode v2 · Schema.org · Lighthouse · Search Console",
    "Open2B/Scriggo · WordPress/WooCommerce · Shopify · Brevo · Vercel",
    "Git · GitHub Actions · Postman · Figma · Cloudflare",
    "OpenAI API · Claude API · Prompt Engineering",
]
RECAPITI = ["gianlivioiemolo@gmail.com", "+39 331 946 2396"]
LINK = ["linkedin.com/in/gianlivio-iemolo", "github.com/gianlivio", "gianlivioiemolo.com"]

IT = {
    "lang": "it",
    "nastro": "Siti · E-commerce · Gestionali · Integrazioni e API · Dati · SEO e GEO · Testi · Aperto anche di notte",
    "lato": {
        "contatti": "Contatti", "lingue": "Lingue",
        "recapiti": RECAPITI + ["Italia · lavoro da remoto"], "link": LINK,
        "idiomi": ["Italiano — madrelingua", "Inglese — B2", "Spagnolo — B2"],
        "stack": list(zip(STACK["it"], STACK_VALORI)),
    },
    "profilo": [
        "Profilo",
        "Sviluppatore web full stack. Progetto, sviluppo e mantengo siti, e-commerce e gestionali: integrazioni e API, tracciamento e analisi dei dati, SEO e GEO, testi e contenuti. Freelance con partita IVA, lavoro da remoto.",
        "Su Open2B/Scriggo ho costruito da zero il tema di **shop.puntoluce.net** e per quasi due anni ne ho curato checkout, integrazioni e applicazioni interne; per i progetti nuovi lavoro in Next.js e TypeScript. Dalla semiotica, studiata a Bologna, mi viene la cura dei testi.",
    ],
    "sezioni": [
        ("Esperienza", [
            {"titolo": "Punto Luce / EDIF — full stack developer",
             "meta": "ott 2024 – giu 2026 · Sasso Marconi (BO) · dipendente, tempo indeterminato",
             "testo": "Sviluppo e manutenzione di **shop.puntoluce.net**, e-commerce B2B/B2C di materiale elettrico e termoidraulico su Open2B, multilingua (IT/EN/ES/FR).",
             "punti": [
                 "Tema nuovo da zero su Open2B/Scriggo: home, liste e schede prodotto, carrello, checkout con regole fra pagamenti e spedizioni, area cliente; mobile-first, dark mode, filtri dinamici",
                 "15+ applicazioni PHP sulle API Open2B: feed per Trovaprezzi e Kelkoo, 50.000 clienti assegnati ai gruppi fiscali, codici duplicati controllati su 25.000 prodotti, descrizioni prodotto con l'API OpenAI",
                 "20+ integrazioni REST/webhook: Brevo (decine di migliaia di contatti e 23.550 prodotti in tempo reale), Feedaty, Doofinder, DocFinance, Facebook Graph API, Google Identity Services",
                 "Tracciamento GTM: GA4 e-commerce, Meta Pixel, Microsoft UET, Clarity; Cookiebot e Consent Mode v2; partita IVA verificata con Cerved e VIES in 28 paesi UE",
                 "Performance: LCP da 12 s a 4 s, TBT −40%; audit di accessibilità WAVE/axe",
                 "Blog tecnico «Come fare» (puntoluce.net/comefare) su WordPress: linea editoriale, testi, SEO e GEO con Search Console e DataForSEO, articoli richiamati nelle pagine dello shop",
             ]},
            {"titolo": "Boolean — Junior Web Developer Trainee",
             "meta": "feb – lug 2024 · tempo pieno · 700 ore",
             "punti": [
                 "Applicazioni full stack in Laravel e Vue.js: clone di WhatsApp con API Laravel, gestionale per appartamenti (CRUD), travel app multi-step",
                 "API REST, test con Postman, lavoro in team con Git e branch",
             ]},
        ]),
        ("Lavori per clienti (freelance)", [
            {"titolo": "Bellelli Linea Ufficio — web developer",
             "meta": "ott 2026 – in corso · bellelliufficio.it",
             "testo": "E-commerce Open2B di sedie, sgabelli, tavoli e poltrone di design, in italiano, francese e tedesco.",
             "punti": [
                 "Schede di prodotti affini collegate («Disponibile anche in») senza toccare il catalogo; dati strutturati JSON-LD, versione mobile, nuovi blocchi in home",
                 "Google Merchant Center: categorie Google per 392 prodotti in tre lingue, dati del feed controllati per Shopping",
             ]},
            {"titolo": "8FLY — web developer, SEO e GEO",
             "meta": "nov 2026 – in corso · 8fly.it",
             "testo": "E-commerce Open2B (template 2018) di aeromodellismo dinamico: circa 1.300 prodotti in oltre 200 reparti.",
             "punti": [
                 "660 schede riordinate con un'importazione Excel per mettere in vista i prodotti disponibili; 129 reparti ordinati",
                 "SEO e GEO su home e 16 reparti in italiano e inglese; JSON-LD Product e OnlineStore, test dei risultati avanzati superato",
                 "Rinnovo grafico provato prima sulle pagine vere: testata, griglia responsive, scheda prodotto con disponibilità da magazzino",
             ]},
            {"titolo": "Maxit Abbigliamento — web developer",
             "meta": "nov 2026 – in corso · maxitabbigliamento.it",
             "testo": "E-commerce Open2B di abbigliamento, per privati e rivenditori.",
             "punti": [
                 "Analisi del sito e piano di interventi in ordine di priorità",
                 "Checkout: codice fiscale richiesto solo alle aziende, soglia di spedizione gratuita, gestione degli indirizzi di spedizione",
             ]},
            {"titolo": "Ghigo Miranda — web developer",
             "meta": "nov 2026 – in corso · ghigomiranda.it",
             "testo": "Negozio WordPress di un'azienda agricola piemontese, prodotti a base di miele.",
             "punti": [
                 "Feed per Google Shopping e prodotti rifiutati sbloccati nel Merchant Center; tariffe di spedizione per provincia",
                 "Restyling, adattamento a telefono e tablet, velocità da mobile",
             ]},
            {"titolo": "Sanires — web developer",
             "meta": "nov 2026 · sanires.com",
             "testo": "E-commerce Open2B di guanti monouso e prodotti per l'igiene professionale.",
             "punti": [
                 "SEO tecnica: titoli, metadati, dati strutturati, testi per Google",
                 "Velocità e accessibilità, rinnovo grafico del layout esistente, privacy e cookie con iubenda",
             ]},
            {"titolo": "ALLSTUDIA (GOAT YOU S.R.L.) — full stack developer, copy e naming",
             "meta": "giu 2026 – in corso · remoto · allstudia.com",
             "testo": "Piattaforma web per produrre contenuti con l'AI: drive condiviso e canvas a nodi, con crediti, piani e marketplace.",
             "punti": [
                 "Modelli OpenAI GPT Image 2.6 nel nodo immagini: costi misurati a token, tabella dei crediti, dashboard con costo e margine per voce",
                 "Marketplace dei progetti: Prisma/PostgreSQL, acquisto con crediti prenotati e rimborsati se la consegna fallisce, email transazionali, test end-to-end",
                 "Le nove pagine del sito riscritte in inglese, con un vocabolario di prodotto preso dallo studio cinematografico",
             ]},
            {"titolo": "Livello Zero — full stack developer",
             "meta": "giu 2026 – in corso · livellozero.games",
             "testo": "Sito editoriale sui videogiochi, sviluppato da zero.",
             "punti": [
                 "Next.js e TypeScript su Vercel, CMS su misura con cui il committente pubblica da solo",
                 "Manutenzione continuativa con canone annuale dopo la consegna",
             ]},
            {"titolo": "AuctoRank — full stack developer, editor, copywriter SEO/GEO",
             "meta": "giu 2026 – in corso · remoto",
             "testo": "Piattaforma editoriale con agenti AI, progettata e sviluppata con un collega dall'idea al lancio: sviluppo in Next.js/TypeScript, prompt degli agenti, revisione editoriale e SEO/GEO, Search Console.",
             },
            {"titolo": "NDN Luxury, ESH – Erasmus Student Housing — web developer, SEO e linea editoriale",
             "meta": "mag 2026 – in corso · remoto",
             "testo": "Per un marchio di pavimenti in resina e microcemento e per una piattaforma di alloggi per studenti Erasmus: linea editoriale del blog e delle pagine di servizio, testi, SEO e GEO con Search Console e DataForSEO, nuove pagine e manutenzione; per NDN anche animazioni 3D e il piano delle campagne Meta e Google Ads.",
             },
            {"titolo": "Beauty Broker World — web developer, test",
             "meta": "nov 2025 – apr 2026 · remoto",
             "punti": [
                 "22+ scenari di test end-to-end su flussi critici (OTP, inviti, IBAN, referral, checkout); issue su GitHub con riproduzione degli errori, regression testing dopo ogni fix",
                 "Team distribuito fra Italia, Brasile e USA: branch, PR e code review",
             ]},
            {"titolo": "COPYSTUDIO — copywriting e brand identity",
             "meta": "nov 2023 – lug 2024",
             "testo": "Copy e identità di brand per siti aziendali, dopo interviste con la committenza su tono di voce, target e posizionamento.",
             },
            {"titolo": "Hetaweb — Web Content Manager",
             "meta": "mag – nov 2023 · Lucca",
             "testo": "Gestione editoriale dei blog di 30+ realtà, tra cui la Nazionale Italiana Rugby: articoli SEO e analisi su Google Search Console.",
             },
            {"titolo": "JoinToYou — web developer e contenuti",
             "meta": "2021/2022 · jointoyou.it",
             "testo": "Il blog di jointoyou.it, creato da zero su WordPress: scrittura degli articoli, caricamento e pulizia dei dati.",
             },
        ]),
        ("Dati pubblici", [
            {"titolo": "Osservatorio Accoglienza — web developer, dati",
             "meta": "2026 · osservatorioaccoglienza.org",
             "testo": "Archivio pubblico sui contratti per l'accoglienza dei migranti in Italia.",
             "punti": [
                 "18.000 record da tre dataset ANAC puliti in Python; 90 PDF ministeriali letti con pdfplumber",
                 "Sito statico in Next.js/TypeScript su Cloudflare Pages; ogni mese GitHub Actions apre un promemoria per l'aggiornamento",
             ]},
            {"titolo": "Osservatorio Canili — ideazione, dati e sviluppo",
             "meta": "2027 · osservatoriocanili.org",
             "testo": "I contratti pubblici per il ricovero dei cani randagi, Comune per Comune, dal 2015 al 2025.",
             "punti": ["4.982 contratti ANAC puliti in Python, dati personali omessi in automatico, sito statico su Cloudflare Pages"]},
            {"titolo": "Violenza contro gli uomini — web developer, dati",
             "meta": "2026 · violenzacontrogliuomini.org",
             "testo": "Osservatorio sui dati pubblici della violenza subita dagli uomini in Italia.",
             "punti": ["Dati ISTAT in JSON con script Python, mappa SVG, controlli automatici con GitHub Actions"]},
        ]),
        ("Fuori dal codice", [
            {"titolo": "Educatore per minori stranieri non accompagnati e per maggiorenni",
             "meta": "Open Group, cooperativa sociale · Bologna · 2022 e 2024"},
        ]),
        ("Formazione", [
            {"titolo": "Laurea Magistrale in Semiotica", "meta": "Università di Bologna · 2020 · Erasmus+ all'Universidad de Granada, 2019"},
            {"titolo": "Laurea Triennale in Filosofia", "meta": "Università di Bologna · 2017"},
            {"titolo": "Certificazione Google Analytics", "meta": "Google Skillshop · 2025"},
            {"titolo": "Master in Digital Copywriting", "meta": "2022"},
        ]),
    ],
}

EN = {
    "lang": "en",
    "nastro": "Websites · E-commerce · Management software · Integrations and APIs · Data · SEO and GEO · Copy · Open at night too",
    "lato": {
        "contatti": "Contact", "lingue": "Languages",
        "recapiti": RECAPITI + ["Based in Italy · working remotely"], "link": LINK,
        "idiomi": ["Italian — native", "English — B2", "Spanish — B2"],
        "stack": list(zip(STACK["en"], STACK_VALORI)),
    },
    "profilo": [
        "Profile",
        "Full stack web developer. I design, build and maintain websites, e-commerce stores and management software: integrations and APIs, tracking and data analysis, SEO and GEO, copy and content. Freelance, registered as self-employed in Italy (P.IVA), working remotely.",
        "On Open2B/Scriggo I built the theme of **shop.puntoluce.net** from scratch and for almost two years looked after its checkout, integrations and internal applications; for new projects I work in Next.js and TypeScript. Semiotics, which I studied in Bologna, is where my care for the text comes from.",
    ],
    "sezioni": [
        ("Experience", [
            {"titolo": "Punto Luce / EDIF — full stack developer",
             "meta": "Oct 2024 – Jun 2026 · Sasso Marconi (BO) · employee, permanent contract",
             "testo": "Development and maintenance of **shop.puntoluce.net**, a B2B/B2C e-commerce for electrical and plumbing/HVAC supplies on Open2B, in four languages (IT/EN/ES/FR).",
             "punti": [
                 "New theme from scratch on Open2B/Scriggo: home, product lists and pages, cart, checkout with rules between payment and shipping, customer area; mobile-first, dark mode, dynamic filters",
                 "15+ PHP applications on the Open2B API: Trovaprezzi and Kelkoo feeds, 50,000 customers assigned to tax groups, duplicate codes checked across 25,000 products, product descriptions with the OpenAI API",
                 "20+ REST/webhook integrations: Brevo (tens of thousands of contacts and 23,550 products in real time), Feedaty, Doofinder, DocFinance, Facebook Graph API, Google Identity Services",
                 "GTM tracking: GA4 e-commerce, Meta Pixel, Microsoft UET, Clarity; Cookiebot and Consent Mode v2; VAT numbers checked with Cerved and VIES in 28 EU countries",
                 "Performance: LCP from 12 s to 4 s, TBT −40%; WAVE/axe accessibility audit",
                 "Technical blog «Come fare» (puntoluce.net/comefare) on WordPress: editorial line, copy, SEO and GEO with Search Console and DataForSEO, articles featured on the shop's pages",
             ]},
            {"titolo": "Boolean — Junior Web Developer Trainee",
             "meta": "Feb – Jul 2024 · full time · 700 hours",
             "punti": [
                 "Full stack applications in Laravel and Vue.js: WhatsApp clone with a Laravel API, apartment management dashboard (CRUD), multi-step travel app",
                 "REST APIs, testing with Postman, teamwork with Git and branches",
             ]},
        ]),
        ("Client work (freelance)", [
            {"titolo": "Bellelli Linea Ufficio — web developer",
             "meta": "Oct 2026 – present · bellelliufficio.it",
             "testo": "Open2B e-commerce of design chairs, stools, tables and armchairs, in Italian, French and German.",
             "punti": [
                 "Pages of related products linked (“Also available in”) without touching the catalogue; JSON-LD structured data, mobile version, new home page blocks",
                 "Google Merchant Center: Google categories for 392 products in three languages, feed data checked for Shopping",
             ]},
            {"titolo": "8FLY — web developer, SEO and GEO",
             "meta": "Nov 2026 – present · 8fly.it",
             "testo": "Open2B e-commerce (2018 template) of radio-controlled model aircraft: about 1,300 products in over 200 departments.",
             "punti": [
                 "660 product pages reordered with an Excel import to put products in stock up front; 129 departments sorted",
                 "SEO and GEO for the home page and 16 departments in Italian and English; JSON-LD Product and OnlineStore, Rich Results Test passed",
                 "Redesign tried first on the real pages: header, responsive grid, product page with availability from stock",
             ]},
            {"titolo": "Maxit Abbigliamento — web developer",
             "meta": "Nov 2026 – present · maxitabbigliamento.it",
             "testo": "Open2B clothing e-commerce, for consumers and resellers.",
             "punti": [
                 "Site analysis and a plan of interventions in order of priority",
                 "Checkout: tax code required only from businesses, free-shipping threshold, shipping address management",
             ]},
            {"titolo": "Ghigo Miranda — web developer",
             "meta": "Nov 2026 – present · ghigomiranda.it",
             "testo": "WordPress shop of a farm in Piedmont, honey-based products.",
             "punti": [
                 "Google Shopping feed and rejected products unblocked in Merchant Center; shipping rates by province",
                 "Restyling, phone and tablet layout, mobile speed",
             ]},
            {"titolo": "Sanires — web developer",
             "meta": "Nov 2026 · sanires.com",
             "testo": "Open2B e-commerce of disposable gloves and professional hygiene products.",
             "punti": [
                 "Technical SEO: titles, metadata, structured data, texts for Google",
                 "Speed and accessibility, graphic renewal of the existing layout, privacy and cookies with iubenda",
             ]},
            {"titolo": "ALLSTUDIA (GOAT YOU S.R.L.) — full stack developer, copy and naming",
             "meta": "Jun 2026 – present · remote · allstudia.com",
             "testo": "Web platform for producing AI content: a shared drive and a node-based canvas, with credits, plans and a marketplace.",
             "punti": [
                 "OpenAI GPT Image 2.6 models in the image node: per-token costs measured, credit table, dashboard with cost and margin per item",
                 "Project marketplace: Prisma/PostgreSQL, purchase with credits held and refunded if delivery fails, transactional emails, end-to-end tests",
                 "The site's nine pages rewritten in English, with a product vocabulary drawn from film studios",
             ]},
            {"titolo": "Livello Zero — full stack developer",
             "meta": "Jun 2026 – present · livellozero.games",
             "testo": "Editorial website about video games, built from scratch.",
             "punti": [
                 "Next.js and TypeScript on Vercel, custom CMS the client publishes with on his own",
                 "Ongoing maintenance on an annual fee after delivery",
             ]},
            {"titolo": "AuctoRank — full stack developer, editor, SEO/GEO copywriter",
             "meta": "Jun 2026 – present · remote",
             "testo": "Editorial platform with AI agents, designed and built with a colleague from idea to launch: development in Next.js/TypeScript, agent prompts, editorial review and SEO/GEO, Search Console.",
             },
            {"titolo": "NDN Luxury, ESH – Erasmus Student Housing — web developer, SEO and editorial line",
             "meta": "May 2026 – present · remote",
             "testo": "For a resin and microcement flooring brand and a housing platform for Erasmus students: editorial line of the blog and service pages, copy, SEO and GEO with Search Console and DataForSEO, new pages and maintenance; for NDN also 3D animations and the Meta and Google Ads campaign plan.",
             },
            {"titolo": "Beauty Broker World — web developer, testing",
             "meta": "Nov 2025 – Apr 2026 · remote",
             "punti": [
                 "22+ end-to-end test scenarios on critical flows (OTP, invites, IBAN, referral, checkout); GitHub issues reproducing the errors, regression testing after every fix",
                 "Team distributed across Italy, Brazil and the USA: branches, PRs and code reviews",
             ]},
            {"titolo": "COPYSTUDIO — copywriting and brand identity",
             "meta": "Nov 2023 – Jul 2024",
             "testo": "Copy and brand identity for corporate websites, after client interviews on tone of voice, target and positioning.",
             },
            {"titolo": "Hetaweb — Web Content Manager",
             "meta": "May – Nov 2023 · Lucca",
             "testo": "Editorial management of the blogs of 30+ organisations, including the Italian National Rugby Team: SEO articles and Google Search Console analysis.",
             },
            {"titolo": "JoinToYou — web developer and content",
             "meta": "2021/2022 · jointoyou.it",
             "testo": "The jointoyou.it blog, built from scratch on WordPress: article writing, data upload and cleaning.",
             },
        ]),
        ("Public data", [
            {"titolo": "Osservatorio Accoglienza — web developer, data",
             "meta": "2026 · osservatorioaccoglienza.org",
             "testo": "Public archive of migrant reception contracts in Italy.",
             "punti": [
                 "18,000 records from three ANAC datasets cleaned in Python; 90 ministerial PDFs read with pdfplumber",
                 "Static site in Next.js/TypeScript on Cloudflare Pages; GitHub Actions opens a monthly reminder for the update",
             ]},
            {"titolo": "Osservatorio Canili — concept, data and development",
             "meta": "2027 · osservatoriocanili.org",
             "testo": "Public contracts for the care of stray dogs in Italy, town by town, from 2015 to 2025.",
             "punti": ["4,982 ANAC contracts cleaned in Python, personal data removed by an automated check, static site on Cloudflare Pages"]},
            {"titolo": "Violenza contro gli uomini — web developer, data",
             "meta": "2026 · violenzacontrogliuomini.org",
             "testo": "Observatory of public data on violence against men in Italy.",
             "punti": ["ISTAT data to JSON with Python scripts, SVG map, automated checks with GitHub Actions"]},
        ]),
        ("Beyond code", [
            {"titolo": "Educator for unaccompanied foreign minors and for adults",
             "meta": "Open Group, social cooperative · Bologna · 2022 and 2024"},
        ]),
        ("Education", [
            {"titolo": "Master's Degree in Semiotics", "meta": "University of Bologna · 2020 · Erasmus+ at the University of Granada, 2019"},
            {"titolo": "Bachelor's Degree in Philosophy", "meta": "University of Bologna · 2017"},
            {"titolo": "Google Analytics Certification", "meta": "Google Skillshop · 2025"},
            {"titolo": "Master's in Digital Copywriting", "meta": "2022"},
        ]),
    ],
}

ES = {
    "lang": "es",
    "nastro": "Webs · E-commerce · Software de gestión · Integraciones y API · Datos · SEO y GEO · Textos · Abierto también de noche",
    "lato": {
        "contatti": "Contacto", "lingue": "Idiomas",
        "recapiti": RECAPITI + ["Con base en Italia · trabajo en remoto"], "link": LINK,
        "idiomi": ["Italiano — lengua materna", "Inglés — B2", "Español — B2"],
        "stack": list(zip(STACK["es"], STACK_VALORI)),
    },
    "profilo": [
        "Perfil",
        "Desarrollador web full stack. Diseño, desarrollo y mantengo sitios web, tiendas online y software de gestión: integraciones y API, seguimiento y análisis de datos, SEO y GEO, textos y contenidos. Freelance (autónomo, P.IVA italiana), trabajo en remoto.",
        "En Open2B/Scriggo construí desde cero el tema de **shop.puntoluce.net** y durante casi dos años me ocupé de su checkout, sus integraciones y sus aplicaciones internas; en los proyectos nuevos trabajo con Next.js y TypeScript. De la semiótica, que estudié en Bolonia, me viene el cuidado de los textos.",
    ],
    "sezioni": [
        ("Experiencia", [
            {"titolo": "Punto Luce / EDIF — full stack developer",
             "meta": "oct 2024 – jun 2026 · Sasso Marconi (BO) · empleado, contrato indefinido",
             "testo": "Desarrollo y mantenimiento de **shop.puntoluce.net**, e-commerce B2B/B2C de material eléctrico y de fontanería/climatización en Open2B, en cuatro idiomas (IT/EN/ES/FR).",
             "punti": [
                 "Tema nuevo desde cero en Open2B/Scriggo: home, listados y fichas de producto, carrito, checkout con reglas entre pagos y envíos, área de cliente; mobile-first, dark mode, filtros dinámicos",
                 "15+ aplicaciones PHP sobre la API de Open2B: feeds para Trovaprezzi y Kelkoo, 50.000 clientes asignados a grupos fiscales, códigos duplicados controlados en 25.000 productos, descripciones de producto con la API de OpenAI",
                 "20+ integraciones REST/webhook: Brevo (decenas de miles de contactos y 23.550 productos en tiempo real), Feedaty, Doofinder, DocFinance, Facebook Graph API, Google Identity Services",
                 "Seguimiento GTM: GA4 e-commerce, Meta Pixel, Microsoft UET, Clarity; Cookiebot y Consent Mode v2; NIF-IVA verificado con Cerved y VIES en 28 países de la UE",
                 "Rendimiento: LCP de 12 s a 4 s, TBT −40%; auditoría de accesibilidad WAVE/axe",
                 "Blog técnico «Come fare» (puntoluce.net/comefare) en WordPress: línea editorial, textos, SEO y GEO con Search Console y DataForSEO, artículos destacados en las páginas de la tienda",
             ]},
            {"titolo": "Boolean — Junior Web Developer Trainee",
             "meta": "feb – jul 2024 · jornada completa · 700 horas",
             "punti": [
                 "Aplicaciones full stack en Laravel y Vue.js: clon de WhatsApp con API Laravel, panel de gestión de apartamentos (CRUD), app de viajes multipaso",
                 "API REST, pruebas con Postman, trabajo en equipo con Git y branches",
             ]},
        ]),
        ("Trabajos para clientes (freelance)", [
            {"titolo": "Bellelli Linea Ufficio — web developer",
             "meta": "oct 2026 – actualidad · bellelliufficio.it",
             "testo": "E-commerce Open2B de sillas, taburetes, mesas y sillones de diseño, en italiano, francés y alemán.",
             "punti": [
                 "Fichas de productos afines enlazadas («Disponible también en») sin tocar el catálogo; datos estructurados JSON-LD, versión móvil, nuevos bloques en la home",
                 "Merchant Center: categorías de Google para 392 productos en tres idiomas, feed revisado para Shopping",
             ]},
            {"titolo": "8FLY — web developer, SEO y GEO",
             "meta": "nov 2026 – actualidad · 8fly.it",
             "testo": "E-commerce Open2B (plantilla 2018) de aeromodelismo: unos 1.300 productos en 200+ secciones.",
             "punti": [
                 "660 fichas reordenadas con una importación de Excel para poner a la vista los productos disponibles; 129 secciones ordenadas",
                 "SEO y GEO de la home y de 16 secciones en italiano e inglés; JSON-LD Product y OnlineStore, prueba de resultados enriquecidos superada",
                 "Rediseño probado antes sobre las páginas reales: cabecera, cuadrícula responsive, ficha de producto con disponibilidad del almacén",
             ]},
            {"titolo": "Maxit Abbigliamento — web developer",
             "meta": "nov 2026 – actualidad · maxitabbigliamento.it",
             "testo": "E-commerce Open2B de ropa, para particulares y revendedores.",
             "punti": [
                 "Análisis del sitio y plan de intervenciones por orden de prioridad",
                 "Checkout: código fiscal solicitado solo a empresas, umbral de envío gratuito, direcciones de envío",
             ]},
            {"titolo": "Ghigo Miranda — web developer",
             "meta": "nov 2026 – actualidad · ghigomiranda.it",
             "testo": "Tienda WordPress de una empresa agrícola del Piamonte, productos a base de miel.",
             "punti": [
                 "Feed de Google Shopping, productos rechazados desbloqueados en Merchant Center, envíos por provincia",
                 "Rediseño, adaptación a móvil y tablet, velocidad en móvil",
             ]},
            {"titolo": "Sanires — web developer",
             "meta": "nov 2026 · sanires.com",
             "testo": "E-commerce Open2B de guantes desechables y productos de higiene profesional.",
             "punti": [
                 "SEO técnico: títulos, metadatos, datos estructurados, textos para Google",
                 "Velocidad y accesibilidad, renovación gráfica del diseño existente, privacidad y cookies con iubenda",
             ]},
            {"titolo": "ALLSTUDIA (GOAT YOU S.R.L.) — full stack developer, copy y naming",
             "meta": "jun 2026 – actualidad · remoto · allstudia.com",
             "testo": "Plataforma web para crear contenidos con IA: drive compartido, canvas de nodos, créditos, planes y marketplace.",
             "punti": [
                 "Modelos OpenAI GPT Image 2.6 en el nodo de imágenes: costes medidos por token, tabla de créditos, panel con coste y margen por concepto",
                 "Marketplace de proyectos: Prisma/PostgreSQL, compra con créditos reservados y devueltos si la entrega falla, emails transaccionales, pruebas end-to-end",
                 "Las nueve páginas del sitio reescritas en inglés, con un vocabulario de producto tomado del estudio cinematográfico",
             ]},
            {"titolo": "Livello Zero — full stack developer",
             "meta": "jun 2026 – actualidad · livellozero.games",
             "testo": "Sitio editorial sobre videojuegos, desarrollado desde cero.",
             "punti": [
                 "Next.js y TypeScript en Vercel, CMS a medida con el que el cliente publica solo",
                 "Mantenimiento continuo con cuota anual tras la entrega",
             ]},
            {"titolo": "AuctoRank — full stack developer, editor, copywriter SEO/GEO",
             "meta": "jun 2026 – actualidad · remoto",
             "testo": "Plataforma editorial con agentes de IA, diseñada y desarrollada con un colega desde la idea hasta el lanzamiento: desarrollo en Next.js/TypeScript, prompts de agentes, revisión editorial, SEO/GEO, Search Console.",
             },
            {"titolo": "NDN Luxury, ESH – Erasmus Student Housing — web developer, SEO y línea editorial",
             "meta": "may 2026 – actualidad · remoto",
             "testo": "Para una marca de pavimentos de resina y una plataforma de alojamientos Erasmus: línea editorial del blog y de las páginas de servicio, textos, SEO y GEO (Search Console, DataForSEO), nuevas páginas y mantenimiento; para NDN, también animaciones 3D y plan de campañas Meta y Google Ads.",
             },
            {"titolo": "Beauty Broker World — web developer, pruebas",
             "meta": "nov 2025 – abr 2026 · remoto",
             "punti": [
                 "22+ escenarios end-to-end en flujos críticos (OTP, invitaciones, IBAN, referral, checkout); issues en GitHub con los pasos para reproducir cada error, regression testing",
                 "Equipo distribuido entre Italia, Brasil y EE. UU.: branches, PR y code review",
             ]},
            {"titolo": "COPYSTUDIO — copywriting e identidad de marca",
             "meta": "nov 2023 – jul 2024",
             "testo": "Copy e identidad de marca para webs corporativas, tras entrevistas sobre tono, público y posicionamiento.",
             },
            {"titolo": "Hetaweb — Web Content Manager",
             "meta": "may – nov 2023 · Lucca",
             "testo": "Gestión editorial de los blogs de más de 30 entidades, entre ellas la Selección Italiana de Rugby: artículos SEO y análisis en Google Search Console.",
             },
            {"titolo": "JoinToYou — web developer y contenidos",
             "meta": "2021/2022 · jointoyou.it",
             "testo": "El blog de jointoyou.it, creado desde cero en WordPress: artículos, carga y limpieza de datos.",
             },
        ]),
        ("Datos públicos", [
            {"titolo": "Osservatorio Accoglienza — web developer, datos",
             "meta": "2026 · osservatorioaccoglienza.org",
             "testo": "Archivo público sobre los contratos de acogida de migrantes en Italia.",
             "punti": [
                 "18.000 registros de tres datasets de ANAC limpiados en Python; 90 PDF ministeriales con pdfplumber",
                 "Sitio estático en Next.js/TypeScript en Cloudflare Pages; cada mes GitHub Actions abre un recordatorio para actualizarlo",
             ]},
            {"titolo": "Osservatorio Canili — idea, datos y desarrollo",
             "meta": "2027 · osservatoriocanili.org",
             "testo": "Los contratos públicos para la acogida de perros callejeros en Italia, municipio por municipio, de 2015 a 2025.",
             "punti": ["4.982 contratos de ANAC limpiados en Python, datos personales omitidos automáticamente, sitio en Cloudflare Pages"]},
            {"titolo": "Violenza contro gli uomini — web developer, datos",
             "meta": "2026 · violenzacontrogliuomini.org",
             "testo": "Observatorio de datos públicos sobre la violencia que sufren los hombres en Italia.",
             "punti": ["Datos ISTAT en JSON con scripts Python, mapa SVG, controles con GitHub Actions"]},
        ]),
        ("Fuera del código", [
            {"titolo": "Educador de menores extranjeros no acompañados y de mayores de edad",
             "meta": "Open Group, cooperativa social · Bolonia · 2022 y 2024"},
        ]),
        ("Formación", [
            {"titolo": "Máster Universitario en Semiótica", "meta": "Universidad de Bolonia · 2020 · Erasmus+ en Granada, 2019"},
            {"titolo": "Grado en Filosofía", "meta": "Universidad de Bolonia · 2017"},
            {"titolo": "Certificación Google Analytics", "meta": "Google Skillshop · 2025"},
            {"titolo": "Máster en Digital Copywriting", "meta": "2022"},
        ]),
    ],
}

# Il controllo con il sito: i lavori di manifesto/lavori.json devono comparire nel CV scritti allo stesso modo
# e con gli stessi anni («→» sul sito vuol dire «in corso» nel CV). I ruoli non si confrontano: vanno riletti a mano.
SITO = json.load(open(os.path.join(QUI, "..", "manifesto", "lavori.json")))
SOLO_SITO = set()                            # sul sito ma non nel CV: nessuno
DENTRO = {"blog": "puntoluce.net/comefare"}  # lavori che nel CV stanno dentro un'altra voce: basta trovarne l'indirizzo
NOME_CV = {"shop": "Punto Luce / EDIF"}      # nel CV quel lavoro porta il nome dell'azienda
IN_CORSO = ("in corso", "present", "actualidad")


def controlla(sigla, d):
    voci = [v for _, vv in d["sezioni"] for v in vv]
    errori = []
    for l in SITO:
        if l["id"] in SOLO_SITO:
            continue
        if l["id"] in DENTRO:
            if not any(DENTRO[l["id"]] in json.dumps(v, ensure_ascii=False) for v in voci):
                errori.append(f"{sigla}: «{l['titolo']}» ({DENTRO[l['id']]}) manca nel CV")
            continue
        nome = NOME_CV.get(l["id"], l["titolo"])
        v = next((v for v in voci if v["titolo"].startswith(nome) or f", {nome} —" in v["titolo"]), None)
        if v is None:
            simile = next((v["titolo"] for v in voci if nome.lower() in v["titolo"].lower()), None)
            errori.append(f"{sigla}: «{nome}» " + (f"scritto diversamente nel CV: «{simile}»" if simile else "manca nel CV"))
            continue
        anni_sito, anni_cv = set(re.findall(r"\d{4}", l["anno"])), set(re.findall(r"\b20\d\d\b", v["meta"]))
        corso_sito, corso_cv = "→" in l["anno"], any(w in v["meta"].lower() for w in IN_CORSO)
        if anni_sito != anni_cv or corso_sito != corso_cv:
            errori.append(f"{sigla}: «{nome}» sul sito «{l['anno']}», nel CV «{v['meta']}»")
    return errori


if __name__ == "__main__":
    argomenti = [a for a in sys.argv[1:] if a != "--forza"]
    errori = [x for sigla, d in (("IT", IT), ("EN", EN), ("ES", ES)) for x in controlla(sigla, d)]
    if errori:
        print("CV e sito non coincidono:\n  " + "\n  ".join(errori))
        if "--forza" not in sys.argv:
            sys.exit("PDF non scritti (python3 scripts/cv.py --forza per scriverli lo stesso)")
    dove = argomenti[0] if argomenti else USCITA
    os.makedirs(dove, exist_ok=True)
    for sigla, d in (("IT", IT), ("EN", EN), ("ES", ES)):
        f = os.path.join(dove, f"Gianlivio-Iemolo-CV-{sigla}.pdf")
        # pdf/ua-1: PDF taggato, leggibile dai lettori di schermo (titoli, elenchi, ordine di lettura, lingua)
        HTML(string=pagina(d)).write_pdf(f, pdf_variant="pdf/ua-1")
        print(f)
