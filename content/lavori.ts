/**
 * I lavori che compaiono nella scena, in ordine sull'anello.
 * I testi (tipo, titolo, riga) stanno nei dizionari sotto lavori.<id>.
 *
 * motivo: il disegno della copertina quando manca la schermata del sito.
 * tinta: colore di fondo della copertina, dalle sei tinte del vecchio sfondo.
 * Le schermate vere, se presenti, sono in public/lavori/<id>.webp e sono elencate
 * in content/schermate.json (lo genera scripts/schermate.sh).
 */

export type Motivo = "negozio" | "editoriale" | "dati" | "app" | "sito" | "testo" | "cantiere";

/** I lavori di sviluppo vengono prima; quelli di editoria, SEO e copywriting dopo, in una sezione a parte. */
export type Sezione = "sviluppo" | "editoria";

/** Gli oggetti che accompagnano alcuni lavori nella scena (components/lavori3d/supporti.ts). */
export type Supporto = "sedia" | "arnia" | "gommone";

/**
 * Dove sta il lavoro nella scena. Tutti i lavori stanno sullo stesso anello, alla stessa distanza e con la stessa grandezza
 * (components/Esperienza.tsx, DISTANZA e GRANDEZZA), e fra l'uno e l'altro resta un varco per lo sfondo.
 * passo: la direzione, in passi da 0 a 14 (components/zona.ts). Restano liberi: la zona dello sviluppatore, a 12
 * (da 10,95 a 12,8, con Livio che si allena al Mook Jong a 11,1 e lo studietto dei sintetizzatori); il cancello dell'uliveto a 5 e, accanto, il podere dell'ulivo
 * (da 4,7 a 5,9); Umberto Eco alla lavagna, ai piedi di Bologna, da 9,8 a 10,55 (components/ospiti/aula.ts).
 * Un pannello occupa circa 0,17 passi per parte: due lavori vicini stanno a 0,55-0,6 passi l'uno dall'altro.
 * supporto: l'oggetto che accompagna il lavoro (components/lavori3d/supporti.ts), solo per alcuni.
 */
export type Posto = { passo: number; supporto?: Supporto };

export type Lavoro = {
  id: string;
  sezione: Sezione;
  posto: Posto;
  anno: string;
  motivo: Motivo;
  tinta: string;
  link: { href: string; etichetta: string } | null;
  /**
   * Il cliente non ha ancora dato il permesso di pubblicare il nome: online va la versione senza nome
   * (dizionari, lavori.<id>.anonimo), senza link e senza schermata. Col permesso si toglie e basta.
   */
  riservato?: boolean;
};

/** I testi di un lavoro nei dizionari; anonimo sostituisce i campi che dicono chi è il cliente. */
export type TestiLavoro = {
  tipo: string;
  titolo: string;
  riga: string;
  ruolo: string;
  compiti: string[];
  strumenti: string;
  anonimo?: Partial<Omit<TestiLavoro, "anonimo">>;
};

/** I testi da mostrare: per un lavoro riservato, la versione senza nome. */
export function testiDi(tutti: unknown, l: Lavoro): TestiLavoro {
  const t = (tutti as Record<string, TestiLavoro>)[l.id];
  return l.riservato && t.anonimo ? { ...t, ...t.anonimo } : t;
}

const elenco: Lavoro[] = [
  {
    id: "shop",
    sezione: "sviluppo",
    posto: { passo: 12.9 },
    anno: "2024–2026",
    motivo: "negozio",
    tinta: "#C7D2DA",
    link: { href: "https://shop.puntoluce.net/", etichetta: "shop.puntoluce.net" },
  },
  {
    id: "bellelli",
    sezione: "sviluppo",
    posto: { passo: 13.52, supporto: "sedia" },
    anno: "2026 →",
    motivo: "negozio",
    tinta: "#CDCBD6",
    link: { href: "https://www.bellelliufficio.it", etichetta: "bellelliufficio.it" },
  },
  {
    id: "8fly",
    sezione: "sviluppo",
    posto: { passo: 4.44 },
    anno: "2026 →",
    motivo: "negozio",
    tinta: "#C7D2DA",
    link: { href: "https://www.8fly.it", etichetta: "8fly.it" },
  },
  {
    id: "sanires",
    sezione: "sviluppo",
    posto: { passo: 8.97 },
    anno: "2026",
    motivo: "negozio",
    tinta: "#CBD6C9",
    link: { href: "https://www.sanires.com", etichetta: "sanires.com" },
  },
  {
    id: "ghigomiranda",
    sezione: "sviluppo",
    posto: { passo: 8.41, supporto: "arnia" },
    anno: "2026 →",
    motivo: "negozio",
    tinta: "#D8D1C0",
    link: { href: "https://www.ghigomiranda.it", etichetta: "ghigomiranda.it" },
  },
  {
    id: "osservatorio",
    sezione: "sviluppo",
    posto: { passo: 10.72, supporto: "gommone" },
    anno: "2026",
    motivo: "dati",
    tinta: "#D8D1C0",
    link: { href: "https://osservatorioaccoglienza.org", etichetta: "osservatorioaccoglienza.org" },
  },
  {
    id: "canili",
    sezione: "sviluppo",
    posto: { passo: 9.52 },
    anno: "2027",
    motivo: "dati",
    tinta: "#D8D1C0",
    link: { href: "https://osservatoriocanili.org", etichetta: "osservatoriocanili.org" },
  },
  {
    id: "livellozero",
    sezione: "sviluppo",
    posto: { passo: 7.85 },
    anno: "2026 →",
    motivo: "editoriale",
    tinta: "#DBCBD0",
    link: { href: "https://livellozero.games", etichetta: "livellozero.games" },
  },
  {
    id: "futuraauthor",
    sezione: "sviluppo",
    posto: { passo: 2.6 },
    anno: "2026 →",
    motivo: "sito",
    tinta: "#0E0E0E",
    link: { href: "https://www.auctorank.it", etichetta: "auctorank.it" },
  },
  {
    id: "ndnluxury",
    sezione: "sviluppo",
    posto: { passo: 7.3 },
    anno: "2026",
    motivo: "sito",
    tinta: "#D2CFBE",
    link: { href: "https://www.ndnluxury.com", etichetta: "ndnluxury.com" },
  },
  {
    id: "esh",
    sezione: "sviluppo",
    posto: { passo: 3.82 },
    anno: "2026",
    motivo: "sito",
    tinta: "#CBD6C9",
    link: { href: "https://www.eshousing.com", etichetta: "eshousing.com" },
  },
  {
    id: "beautybroker",
    sezione: "sviluppo",
    posto: { passo: 6.18 },
    anno: "2025–2026",
    motivo: "app",
    tinta: "#DBCBD0",
    link: { href: "https://www.beautybrokerworld.com", etichetta: "beautybrokerworld.com" },
  },
  {
    id: "allstudios",
    sezione: "sviluppo",
    posto: { passo: 3.2 },
    anno: "2026",
    motivo: "app",
    tinta: "#0E0E0E",
    link: { href: "https://www.allstudia.com", etichetta: "allstudia.com" },
  },
  {
    // fra Beauty Broker e NDN Luxury, ultimo dei lavori di sviluppo
    id: "violenza",
    sezione: "sviluppo",
    posto: { passo: 6.74 },
    anno: "2026",
    motivo: "dati",
    tinta: "#D8D1C0",
    link: { href: "https://violenzacontrogliuomini.org", etichetta: "violenzacontrogliuomini.org" },
  },
  {
    id: "jointoyou",
    sezione: "editoria",
    posto: { passo: 0.13 },
    anno: "",
    motivo: "editoriale",
    tinta: "#DBCBD0",
    link: { href: "https://jointoyou.it", etichetta: "jointoyou.it" },
  },
  {
    id: "blog",
    sezione: "editoria",
    posto: { passo: 1.36 },
    anno: "2024–2026",
    motivo: "editoriale",
    tinta: "#C7D2DA",
    link: { href: "https://www.puntoluce.net/comefare/", etichetta: "puntoluce.net/comefare" },
  },
  {
    id: "copystudio",
    sezione: "editoria",
    posto: { passo: 0.75 },
    anno: "2023–2024",
    motivo: "testo",
    tinta: "#CDCBD6",
    link: { href: "https://www.copystudio.it", etichetta: "copystudio.it" },
  },
  {
    id: "hetaweb",
    sezione: "editoria",
    posto: { passo: 1.98 },
    anno: "2023",
    motivo: "testo",
    tinta: "#D2CFBE",
    link: { href: "https://hetaweb.it", etichetta: "hetaweb.it" },
  },
];

/** I lavori come vanno online: a quelli riservati si toglie il link (il nome del sito è il nome del cliente). */
export const lavori: Lavoro[] = elenco.map((l) => (l.riservato ? { ...l, link: null } : l));

/** Identificativo della carta che apre il modulo di contatto, ultima sull'anello. */
export const ID_CONTATTO = "contatto";
/** L'ingresso dell'uliveto: il cancello, alle spalle di chi entra. */
export const ID_ULIVETO = "uliveto";
