"""Genera la versione manifesto del portfolio, servita su /it.

Sorgente: manifesto/sito.html (con i segnaposto __LAVORI__, __CRONO__, __SCHERMATE__),
manifesto/lavori.json e manifesto/cronoregistro.json.
Uscita: public/manifesto/index.html. Le immagini stanno già in public/manifesto/.
Uso: python3 manifesto/genera.py (dalla radice del repository).
"""
import json
import re
from pathlib import Path

QUI = Path(__file__).resolve().parent
RADICE = QUI.parent
SITO = "https://gianlivioiemolo.com"

s = (QUI / "sito.html").read_text()
lavori = json.loads((QUI / "lavori.json").read_text())
crono = json.loads((QUI / "cronoregistro.json").read_text())
schermate = ["bellelli", "8fly", "sanires", "ghigomiranda", "osservatorio", "violenza", "livellozero", "ndnluxury", "esh",
             "beautybroker", "allstudios", "jointoyou", "copystudio", "hetaweb", "shop", "blog", "futuraauthor"]
s = (s.replace("__LAVORI__", json.dumps(lavori, ensure_ascii=False))
      .replace("__CRONO__", json.dumps(crono, ensure_ascii=False))
      .replace("__SCHERMATE__", json.dumps(schermate)))

# la testa: titolo, descrizione, canonico, lingue, anteprima social
descrizione = ("Sviluppatore full stack freelance. Soprattutto e-commerce su Open2B e dati: temi, integrazioni, tracciamento "
               "GA4, Meta e Google Ads, SEO e GEO. Poi siti da zero, gestionali su misura, GDPR e accessibilità.")
testa = f"""<title>Gianlivio Iemolo — Full Stack Web Developer</title>
<meta name="description" content="{descrizione}">
<link rel="canonical" href="{SITO}/it">
<link rel="alternate" hreflang="it" href="{SITO}/it">
<link rel="alternate" hreflang="en" href="{SITO}/en">
<link rel="alternate" hreflang="es" href="{SITO}/es">
<link rel="alternate" hreflang="x-default" href="{SITO}/it">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<meta property="og:title" content="Gianlivio Iemolo — Full Stack Web Developer">
<meta property="og:description" content="{descrizione}">
<meta property="og:type" content="profile">
<meta property="og:url" content="{SITO}/it">
<meta property="og:image" content="{SITO}/og.png">
<meta property="og:locale" content="it_IT">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITO}/og.png">"""
s = re.sub(r"<title>.*?</title>\n<meta name=\"claude:search\"[^>]*>", lambda m: testa, s, count=1, flags=re.S)
assert "claude:search" not in s

# i collegamenti: la stanza 3D ora sta su /it/stanza; inglese e spagnolo restano la versione 3D
s = s.replace(f'href="{SITO}/it/olio"', 'href="/it/olio"')
s = s.replace(f'href="{SITO}/it"', 'href="/it/stanza"')
s = s.replace(f'href="{SITO}/cv/', 'href="/cv/')
s = s.replace('<span class="lingue">IT · EN · ES</span>',
              '<span class="lingue">IT · <a href="/en" hreflang="en" lang="en">EN</a> · <a href="/es" hreflang="es" lang="es">ES</a></span>')

# le immagini: percorsi assoluti sotto /manifesto/, perché la pagina è servita su /it
s = re.sub(r'(["`(])(lavori|clienti|foto|scacchi|aerei|oss|visita)/', r'\1/manifesto/\2/', s)

(RADICE / "public" / "manifesto" / "index.html").write_text(s)
print("public/manifesto/index.html", len(s))
