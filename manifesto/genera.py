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
schermate = ["bellelli", "8fly", "sanires", "ghigomiranda", "osservatorio", "violenza", "livellozero", "ndnluxury", "esh",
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


SENZA_MISURE = {"/manifesto/aerei/aereo-0.webp", "/manifesto/lavori/osservatorio.webp"}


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
    s = (s.replace("__LAVORI__", json.dumps(lavori_in(lingua), ensure_ascii=False))
          .replace("__CRONO__", json.dumps(crono, ensure_ascii=False))
          .replace("__SCHERMATE__", json.dumps(schermate)))

    # i collegamenti: la stanza 3D, l'uliveto, il CV e le altre lingue
    s = s.replace(f'href="{SITO}/it/olio"', f'href="/{lingua}/olio"')
    s = s.replace(f'href="{SITO}/it"', f'href="/{lingua}/stanza"')
    s = s.replace(f'href="{SITO}/cv/GianlivioIemolo_CV_IT.pdf"', f'href="/cv/GianlivioIemolo_CV_{lingua.upper()}.pdf"')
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

    (RADICE / "public" / "manifesto" / f"{lingua}.html").write_text(s)
    print(f"public/manifesto/{lingua}.html", len(s))


for lingua in ("it", "en", "es"):
    genera(lingua)
