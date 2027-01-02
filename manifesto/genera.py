"""Genera la versione manifesto del portfolio in italiano, inglese e spagnolo.

Sorgenti: manifesto/sito.html (italiano, con i segnaposto __LAVORI__, __CRONO__, __SCHERMATE__),
manifesto/lavori.json, manifesto/cronoregistro.json, manifesto/lingue.py (traduzioni),
dictionaries/en.json e dictionaries/es.json (testi dei lavori), manifesto/piccole.json (le versioni nome-m.webp
per il telefono, larghe 2,5 volte la misura massima mostrata fra 360 e 430 px: le sceglie piccola() nei modelli
e srcset nei tag scritti per intero).
Uscita: public/manifesto/it.html, en.html, es.html, servite su /it, /en, /es (vedi next.config.ts).
La stanza 3D sta su /it/stanza, /en/stanza, /es/stanza.
Uso: python3 manifesto/genera.py (dalla radice del repository).
"""
import html
import json
import re
from pathlib import Path

from lingue import CATEGORIE, COMUNI, CRONO

QUI = Path(__file__).resolve().parent
RADICE = QUI.parent
SITO = "https://gianlivioiemolo.com"
LOCALE = {"it": "it_IT", "en": "en_GB", "es": "es_ES"}

modello = (QUI / "sito.html").read_text()
lavori_it = json.loads((QUI / "lavori.json").read_text())
crono_it = json.loads((QUI / "cronoregistro.json").read_text())
schermate = ["bellelli", "8fly", "sanires", "ghigomiranda", "osservatorio", "canili", "violenza", "livellozero", "ndnluxury", "esh",
             "beautybroker", "allstudios", "jointoyou", "copystudio", "hetaweb", "shop", "blog", "futuraauthor"]
dizionari = {l: json.loads((RADICE / "dictionaries" / f"{l}.json").read_text()) for l in ("it", "en", "es")}
# le versioni piccole per il telefono (nome-m.webp): M è la larghezza massima mostrata fra 360 e 430 px, m quella del file
piccole = json.loads((QUI / "piccole.json").read_text())


def misure_webp(percorso):
    """Larghezza e altezza di un file webp, lette dall'intestazione."""
    b = percorso.read_bytes()[:30]
    if b[12:16] == b"VP8 ":
        return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
    if b[12:16] == b"VP8L":
        v = int.from_bytes(b[21:25], "little")
        return (v & 0x3FFF) + 1, ((v >> 14) & 0x3FFF) + 1
    return int.from_bytes(b[24:27], "little") + 1, int.from_bytes(b[27:30], "little") + 1


SENZA_MISURE = {"/manifesto/aerei/aereo-0.webp", "/manifesto/lavori/osservatorio.webp", "/manifesto/lavori/canili.webp"}


def immagini_scritte(s):
    """Ai tag <img> scritti per intero aggiunge larghezza e altezza e, se c'è, la versione piccola per il telefono."""
    dentro = [False]

    def tag(m):
        t, src = m.group(0), m.group(1)
        f = RADICE / "public" / src.lstrip("/")
        if "${" in t or not f.exists():
            return t
        w, h = misure_webp(f)
        # SENZA_MISURE: lì il CSS fissa la sola larghezza, e l'altezza scritta deformerebbe l'immagine
        extra = "" if " width=" in t or dentro[0] or src in SENZA_MISURE else f' width="{w}" height="{h}"'
        if src in piccole and "srcset=" not in t:
            p = piccole[src]
            extra += f' srcset="{src[:-5]}-m.webp {p["M"] * 3}w, {src} {w}w" sizes="(max-width:480px) {p["M"]}px, {w}px"'
        return t[:4] + extra + t[4:]
    # le misure solo nell'HTML scritto, non nei modelli dentro gli script: lì il CSS spesso fissa la sola larghezza
    pezzi = re.split(r"(<script\b.*?</script>)", s, flags=re.S)
    for k, p in enumerate(pezzi):
        dentro[0] = p.startswith("<script")
        pezzi[k] = re.sub(r'<img\b[^>]*?\ssrc="(/manifesto/[^"]+\.webp)"[^>]*>', tag, p)
    return "".join(pezzi)


def lavori_in(lingua):
    if lingua == "it":
        return lavori_it
    voci = dizionari[lingua]["lavori"]
    fuori = []
    for l in lavori_it:
        t = dict(l)
        for campo in ("titolo", "tipo", "ruolo", "riga", "compiti", "strumenti"):
            if campo in voci.get(l["id"], {}):
                t[campo] = voci[l["id"]][campo]
        fuori.append(t)
    return fuori


def coppie_dai_lavori(lingua):
    """I testi dei lavori ripetuti a mano nella pagina (per esempio i compiti di Bellelli)."""
    it, tr = dizionari["it"]["lavori"], dizionari[lingua]["lavori"]
    coppie = []
    for k, v in it.items():
        for campo in ("riga", "ruolo", "tipo"):
            if isinstance(v.get(campo), str) and campo in tr.get(k, {}):
                coppie.append((v[campo], tr[k][campo]))
        for a, b in zip(v.get("compiti", []), tr.get(k, {}).get("compiti", [])):
            coppie.append((a, b))
    return coppie


PAROLE = {"it": ("Cosa ho fatto", "Visita il sito ↗"), "en": ("What I did", "Visit the site ↗"), "es": ("Qué hice", "Visita la web ↗")}
IN_EVIDENZA = ("shop", "osservatorio")


def voci_statiche(lingua):
    return "".join(f'<li><a href="#{l["id"]}" data-id="{l["id"]}"><span class="n">{html.escape(l["titolo"])}</span>'
                   f'<span class="t">{html.escape(l["tipo"])}{" · " + html.escape(l["anno"]) if l["anno"] else ""}</span></a></li>'
                   for l in lavori_in(lingua))


def schede_statiche(lingua):
    cosa, visita = PAROLE[lingua]
    out = []
    for l in lavori_in(lingua):
        if l["id"] in IN_EVIDENZA:
            continue
        e = html.escape
        compiti = "".join(f"<li>{e(c)}</li>" for c in l.get("compiti", []))
        out.append(f'<section class="slide" id="{l["id"]}" aria-label="{e(l["titolo"])}"><div class="testo">'
                   f'<span class="tipo">{e(l["tipo"])}{" · " + e(l["anno"]) if l["anno"] else ""}</span><h3>{e(l["titolo"])}</h3>'
                   f'<p class="ruolo">{e(l["ruolo"])}</p><p class="riga">{e(l["riga"])}</p>'
                   + (f'<details><summary>{cosa}</summary><ul>{compiti}</ul>' + (f'<p class="str">{e(l["strumenti"])}</p>' if l.get("strumenti") else "") + '</details>' if compiti else "")
                   + (f'<a class="visita" href="{e(l["link"][0])}">{visita}</a>' if l.get("link") else "")
                   + '</div></section>')
    return "".join(out)


def ferma_deboli(s):
    copie = []
    for m in re.finditer(r"@media ?\(prefers-reduced-motion: ?reduce\) ?\{", s):
        i, prof = m.end(), 1
        while prof:
            prof += {"{": 1, "}": -1}.get(s[i], 0); i += 1
        dentro = s[m.end():i - 1]
        regole = re.findall(r"([^{}]+)\{([^{}]*)\}", dentro)
        copie.append("".join(",".join("html.fermo " + x.strip() for x in sel.split(",")) + "{" + dec + "}" for sel, dec in regole))
    return s.replace("</head>", "<style>" + "".join(copie) + "</style>\n</head>", 1) if copie else s


def genera(lingua):
    s = modello
    if lingua != "it":
        for a, b in sorted(COMUNI[lingua], key=lambda c: -len(c[0])):
            assert a in s, f"{lingua}: non trovo {a[:70]!r}"
            s = s.replace(a, b)
        for a, b in sorted(coppie_dai_lavori(lingua), key=lambda c: -len(c[0])):
            if len(a) > 25:
                s = s.replace(a, b)
        cat = CATEGORIE[lingua]
        crono = {cat[k]: CRONO[lingua][k] for k in crono_it}
        assert all(len(CRONO[lingua][k]) == len(crono_it[k]) for k in crono_it), "cronoregistro: conti diversi"
    else:
        crono = crono_it
    # i lavori scritti anche nell'HTML: chi legge senza JavaScript (i lettori delle intelligenze artificiali, molti crawler)
    # trova nomi, ruoli, descrizioni e collegamenti; con JavaScript la pagina li riscrive uguali, con le scene
    # la versione ferma per i dispositivi deboli (html.fermo, deciso dal primo script) è la stessa di chi chiede meno movimento:
    # ogni blocco @media(prefers-reduced-motion:reduce) viene ricopiato con i selettori preceduti da html.fermo
    s = ferma_deboli(s)
    # chi non ha JavaScript non vedrebbe mai arrivare i caratteri rimandati: per lui la stessa regola, in <noscript>
    m = re.search(r'<style id="font-dopo" media="not all">(.*?)</style>', s, flags=re.S)
    if m:
        s = s.replace(m.group(0), m.group(0) + "\n<noscript><style>" + m.group(1) + "</style></noscript>", 1)
    s = s.replace('<ol class="fasce" id="voci"></ol>', '<ol class="fasce" id="voci">' + voci_statiche(lingua) + '</ol>')
    s, n = re.subn(r'(<div class="binario" id="binario"[^>]*>)(</div>)', lambda m: m.group(1) + schede_statiche(lingua) + m.group(2), s)
    assert n == 1, "non trovo il binario dei lavori"
    s = (s.replace("__LAVORI__", json.dumps(lavori_in(lingua), ensure_ascii=False))
          .replace("__CRONO__", json.dumps(crono, ensure_ascii=False))
          .replace("__SCHERMATE__", json.dumps(schermate)))

    # i collegamenti: la stanza 3D, l'uliveto, il CV e le altre lingue
    s = s.replace(f'href="{SITO}/it/olio"', f'href="/{lingua}/olio"')
    s = s.replace(f'href="{SITO}/it"', f'href="/{lingua}/stanza"')
    s = s.replace(f'href="{SITO}/cv/Gianlivio-Iemolo-CV-IT.pdf"', f'href="/cv/Gianlivio-Iemolo-CV-{lingua.upper()}.pdf"')
    voci = [l.upper() if l == lingua else f'<a href="/{l}" hreflang="{l}" lang="{l}">{l.upper()}</a>' for l in ("it", "en", "es")]
    s = s.replace('<span class="lingue">IT · EN · ES</span>', f'<span class="lingue">{" · ".join(voci)}</span>')

    # la testa, dopo i collegamenti (che altrimenti cambierebbero canonico e hreflang): titolo, descrizione, canonico, lingue, anteprima social
    meta = dizionari[lingua]["meta"]
    testa = f"""<title>{meta['titolo']}</title>
<meta name="description" content="{meta['descrizione']}">
<link rel="canonical" href="{SITO}/{lingua}">
<link rel="alternate" hreflang="it" href="{SITO}/it">
<link rel="alternate" hreflang="en" href="{SITO}/en">
<link rel="alternate" hreflang="es" href="{SITO}/es">
<link rel="alternate" hreflang="x-default" href="{SITO}/it">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:title" content="{meta['titolo']}">
<meta property="og:description" content="{meta['descrizione']}">
<meta property="og:type" content="profile">
<meta property="og:url" content="{SITO}/{lingua}">
<meta property="og:image" content="{SITO}/og.png">
<meta property="og:locale" content="{LOCALE[lingua]}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITO}/og.png">"""
    s = re.sub(r"<title>.*?</title>\n<meta name=\"claude:search\"[^>]*>", lambda m: testa, s, count=1, flags=re.S)
    assert "claude:search" not in s
    s = s.replace('<html lang="it">', f'<html lang="{lingua}">')


    # le immagini: percorsi assoluti sotto /manifesto/, perché la pagina è servita su /it, /en, /es
    s = re.sub(r'(["`(])(lavori|clienti|foto|scacchi|aerei|oss|visita|giochi)/', r'\1/manifesto/\2/', s)
    s = immagini_scritte(s).replace("__PICCOLE__", json.dumps(sorted(piccole)))

    # i collegamenti ad altri siti si aprono in un'altra scheda: chi visita il portfolio non lo perde
    s = re.sub(r'<a\b(?![^>]*\btarget=)([^>]*\bhref="https?://[^"]*")', r'<a target="_blank" rel="noopener"\1', s)

    (RADICE / "public" / "manifesto" / f"{lingua}.html").write_text(s)
    print(f"public/manifesto/{lingua}.html", len(s))


# il controllo delle traduzioni: se in inglese o in spagnolo resta una frase italiana (un testo cambiato senza la sua coppia
# in lingue.py), la generazione si ferma e dice quale. Restano in italiano solo i titoli di giornale del collage, che sono citazioni.
PAROLINE = re.compile(r"\b(il|la|le|gli|del|della|che|per|con|una|non|sono|alla|dei|delle|nel|nella)\b")


def frasi(pagina):
    pagina = re.sub(r"<style.*?</style>", "", pagina, flags=re.S)
    script = " ".join(re.findall(r"<script[^>]*>(.*?)</script>", pagina, flags=re.S))
    script = re.sub(r"(?<![:\"'`])//[^\n]*", "", script)
    testi = re.split(r"<[^>]+>", re.sub(r"<script.*?</script>", "", pagina, flags=re.S))
    for m in re.findall(r'"([^"\\\n]{6,400})"|`([^`]{6,600})`', script):
        testi += re.split(r"<[^>]+>|\$\{[^}]*\}", next(x for x in m if x))
    return {t for t in (re.sub(r"\s+", " ", html.unescape(p)).strip() for p in testi) if len(t) >= 12 and PAROLINE.search(t) and not t.startswith("http")}


citazioni = set(re.findall(r'h: "([^"]+)"', modello))
pagine = {}
for lingua in ("it", "en", "es"):
    genera(lingua)
    pagine[lingua] = (RADICE / "public" / "manifesto" / f"{lingua}.html").read_text()
italiane = frasi(pagine["it"])
for lingua in ("en", "es"):
    rimaste = sorted(t for t in italiane & frasi(pagine[lingua]) if t not in citazioni)
    assert not rimaste, f"{lingua}: frasi rimaste in italiano:\n  " + "\n  ".join(r[:100] for r in rimaste)
print("traduzioni: nessuna frase italiana rimasta in inglese e spagnolo")


# llms.txt: chi sono e cosa faccio, per gli assistenti e i motori che rispondono con l'AI (GEO). Scritto dai dati
# delle pagine (descrizione, lavori in lavori.json), così non si stacca dal sito.
descrizione = re.search(r'<meta name="description" content="([^"]*)"', pagine["it"])[1]
righe = ["# Gianlivio Iemolo", "", f"> {html.unescape(descrizione)}", "",
         "Sviluppatore web full stack freelance, con partita IVA. Lavora da remoto in italiano, inglese e spagnolo. "
         "Laurea magistrale in Semiotica e triennale in Filosofia all'Università di Bologna.", "",
         "## Pagine", "",
         f"- [Portfolio in italiano]({SITO}/it)", f"- [Portfolio in English]({SITO}/en)", f"- [Portfolio en español]({SITO}/es)",
         f"- [CV in italiano (PDF)]({SITO}/cv/Gianlivio-Iemolo-CV-IT.pdf)", f"- [CV in English (PDF)]({SITO}/cv/Gianlivio-Iemolo-CV-EN.pdf)",
         f"- [CV en español (PDF)]({SITO}/cv/Gianlivio-Iemolo-CV-ES.pdf)", "", "## Lavori", ""]
for l in lavori_in("it"):
    link = f"https://{l['link'][1]}" if l.get("link") else ""
    nome = f"[{l['titolo']}]({link})" if link else l["titolo"]
    righe.append(f"- {nome} ({l['anno'] or 's.d.'}) — {l['ruolo']}. {l['riga']}")
righe += ["", "## Contatti", "", "- Email: gianlivioiemolo@gmail.com", "- LinkedIn: https://www.linkedin.com/in/gianlivio-iemolo/",
          "- GitHub: https://github.com/gianlivio", ""]
(RADICE / "public" / "llms.txt").write_text("\n".join(righe))
print("public/llms.txt", len(righe), "righe")
