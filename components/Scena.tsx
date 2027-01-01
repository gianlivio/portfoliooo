"use client";

import { Canvas, useFrame, useThree, type ThreeEvent } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import Cielo from "./Cielo";
import Portale from "./Portale";
import Fauna from "./Fauna";
import Suolo, { CieloDiGiorno, CieloDiNotte } from "./Suolo";
import { FLUO, type DatiCopertina, type Famiglie } from "./copertina";
import { mondo } from "./condivisi";
import { suono } from "./audio";
import { ANGOLO_ZONA, RAGGIO_ULIVETO } from "./zona";
import { supporto, muoviApi, sollevamento } from "./lavori3d/supporti";
import { PANNELLO, SCHERMO, disegnaPannello, disegnaApri, disegnaAlone, materialeSchermo, giroPagina, type Schermo } from "./lavori3d/pannello";
import { PELO_ACQUA } from "./condivisi";
import type { Supporto } from "@/content/lavori";
import { Zona, LIBRI, type Azione } from "./ospiti/zonaSviluppatore";
import { Etna } from "./ospiti/etna";
import { Citta } from "./ospiti/citta";
import { Lontano } from "./ospiti/lontano";
import { Riva } from "./ospiti/riva";
import { Rave } from "./ospiti/rave";
import { Luoghi } from "./ospiti/luoghi";
import { Ulivo } from "./ospiti/ulivo";
import { Ingresso } from "./ospiti/ingresso";

/**
 * La scena: chi visita sta al centro, i lavori intorno, a terra: più vicini e più grandi quelli che contano di più,
 * lontani e piccoli gli altri. Ogni lavoro sta su un oggetto che lo richiama (components/lavori3d/supporti.ts),
 * con lo schermo dove scorre la pagina del sito; sotto, la targa; sopra, in filigrana, il testo che sta dietro.
 * Si comincia guardando la zona dello sviluppatore. Si trascina per guardarsi intorno, si clicca (o Invio) per avvicinarsi.
 */

export type Tema = "scuro" | "chiaro";

export type Carta = {
  id: string;
  /** dove sta: angolo, distanza dal centro, grandezza, e l'oggetto che lo regge */
  posto: { a: number; r: number; s: number; supporto: Supporto | null };
  dati: Omit<DatiCopertina, "immagine" | "finestraVuota">;
  immagine: string | null;
  /** un video della pagina, al posto della schermata che scorre (la schermata resta come locandina) */
  video: string | null;
  frammento: string;
};

type Props = {
  carte: Carta[];
  selezionato: string | null;
  focale: number | null;
  onSeleziona: (id: string | null) => void;
  onInteragisci: () => void;
  onPronta: () => void;
  ridotto: boolean;
  stretto: boolean;
  tema: Tema;
  conIngresso: boolean;
  lingua: string;
  /** con il modulo aperto le carte affondano nel suolo, una dopo l'altra */
  moduloAperto: boolean;
  /** la scritta sopra il tavolino delle macchine: [accendi, spegni] */
  testiMusica: [string, string];
  /** le vignette di Umberto Eco, nella lingua della pagina */
  testiEco: string[];
  /** la scritta sopra l'ulivo, e dove porta */
  testoUlivo: string;
  /** il clic sull'ingresso dell'uliveto, col punto dello schermo da cui parte il passaggio */
  onOlio: (x: number, y: number) => void;
  /** dove guarda la camera (angolo sull'anello): lo scrive la regia, Invio apre la carta lì davanti */
  sguardoRef?: { current: number };
};

/* Ogni tema cambia più dei colori: luce, densità, peso dei segni. */
export const PALETTE = {
  scuro: {
    fondo: "#141C31",
    nebbia: 0.036,
    carta: "#F3F1EB",
    filigrana: "#E9E6DD",
    filigranaRiposo: 0.1,
    costellazione: "#E9E6DD",
  },
  chiaro: {
    fondo: "#E9ECEC",
    nebbia: 0.022,
    carta: "#FFFFFF",
    filigrana: "#16171A",
    filigranaRiposo: 0.12,
    costellazione: "#16171A",
  },
} as const;

/** a riposo lo sguardo scende appena: si vede il suolo, e lo specchio d'acqua non degenera in orizzontale */
const SGUARDO = -0.06;

/* Il faro: il segno sull'orizzonte fa un giro al minuto; quando passa sotto una carta,
   un fascio di luce la attraversa in diagonale. */
const GIRO_FARO = 60;
const ARCO_FARO = 0.32;
const faroAl = (t: number) => ARCO_FARO / 2 + (t * Math.PI * 2) / GIRO_FARO;
const DURATA_FASCIO = 0.34; // in radianti di giro del faro: circa 3,2 secondi

const RIFLESSO_VERT = `
varying vec2 vUv;
void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;

const RIFLESSO_FRAG = `
uniform float uFascia;
uniform float uForza;
uniform float uAlone;
uniform float uOpacita;
uniform float uAspetto;
uniform vec2 uPuntatore;
uniform vec3 uColore;
varying vec2 vUv;
float rettangolo(vec2 p, vec2 b, float r){
  vec2 q = abs(p) - b + r;
  return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}
void main(){
  // sagoma della carta con gli angoli arrotondati, in coordinate con le proporzioni vere
  vec2 p = (vUv - 0.5) * vec2(uAspetto, 1.0);
  float dentro = 1.0 - smoothstep(-0.004, 0.004, rettangolo(p, vec2(uAspetto * 0.5, 0.5), 0.022));
  // fascio diagonale: un alone largo e un filo più netto al centro
  float d = vUv.x - vUv.y * 0.55;
  float x = d - uFascia;
  float fascio = exp(-pow(x / 0.12, 2.0)) * 0.6 + exp(-pow(x / 0.022, 2.0)) * 0.28;
  // riflesso che segue il puntatore
  vec2 dp = (vUv - uPuntatore) * vec2(uAspetto, 1.0);
  float alone = exp(-dot(dp, dp) / 0.05) * uAlone;
  float luce = (fascio * uForza + alone * 0.16) * dentro * uOpacita;
  gl_FragColor = vec4(uColore * luce, 1.0);
}`;

/** Il centro del pannello, dal suolo. */
const MEZZO = PANNELLO.daTerra + PANNELLO.alto / 2;

/** Il centro dello schermo di un lavoro, in coordinate del mondo. */
function centroSchermo(c: Carta) {
  const { a, r, s } = c.posto;
  const y = PELO_ACQUA + (MEZZO + sollevamento(c.posto.supporto) + SCHERMO.y) * s;
  return new THREE.Vector3(Math.sin(a) * r, y, -Math.cos(a) * r);
}
const direzione = (yaw: number) => new THREE.Vector3(Math.sin(yaw), 0, -Math.cos(yaw));

/** Riporta b nel giro più vicino ad a, per non fare il giro lungo. */
function piuVicino(a: number, b: number) {
  const giro = Math.PI * 2;
  return b + Math.round((a - b) / giro) * giro;
}

function leggiFamiglie(): Famiglie {
  const s = getComputedStyle(document.documentElement);
  const v = (nome: string, riserva: string) => s.getPropertyValue(nome).trim() || riserva;
  return {
    serif: v("--font-serif", "Georgia, serif"),
    sans: v("--font-sans", "system-ui, sans-serif"),
    mono: v("--font-mono", "ui-monospace, monospace"),
  };
}

function caricaImmagine(src: string) {
  return new Promise<HTMLImageElement | null>((risolvi) => {
    const img = new Image();
    img.onload = () => risolvi(img);
    img.onerror = () => risolvi(null);
    img.src = src;
  });
}

/** Il frammento è disegnato in bianco: il colore lo dà il materiale, secondo il tema. */
function disegnaFrammento(testo: string, mono: string) {
  const tela = document.createElement("canvas");
  tela.width = 1024;
  tela.height = 440;
  const ctx = tela.getContext("2d");
  if (ctx) {
    ctx.fillStyle = "#FFFFFF";
    ctx.font = `400 25px ${mono}`;
    ctx.textBaseline = "top";
    testo.split("\n").slice(0, 10).forEach((riga, i) => ctx.fillText(riga, 8, 8 + i * 40));
  }
  const t = new THREE.CanvasTexture(tela);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

/* ------------------------------------------------------------------ carte */

type Grafica = {
  /** la faccia dei pannelli: finestra vuota se c'è la schermata, col motivo se no */
  pannelli: THREE.CanvasTexture[];
  /** lo schermo con la pagina del sito, se c'è la schermata */
  schermi: (Schermo | null)[];
  /** larghezza / altezza di ogni pagina */
  rapporti: number[];
  frammenti: THREE.CanvasTexture[];
  /** nastro da cantiere che scorre, per i lavori in costruzione */
  nastri: (THREE.CanvasTexture | null)[];
  lampada: THREE.CanvasTexture;
  apri: THREE.CanvasTexture;
  alone: THREE.CanvasTexture;
  /** per ridisegnare i pannelli quando cambia il tema, sulla stessa tela */
  conSchermo: boolean[];
  famiglie: Famiglie;
  tema: Tema;
};

/** Il nastro bianco e rosso dei cantieri, qui giallo fluo e nero: la scritta si ripete e scorre. */
function disegnaNastro(testo: string, mono: string) {
  const tela = document.createElement("canvas");
  tela.width = 1024;
  tela.height = 64;
  const c = tela.getContext("2d");
  if (c) {
    c.fillStyle = FLUO.giallo;
    c.fillRect(0, 0, 1024, 64);
    c.fillStyle = FLUO.nero;
    c.font = `500 30px ${mono}`;
    c.textBaseline = "middle";
    const pezzo = `▲ ${testo.toUpperCase()}   `;
    const w = c.measureText(pezzo).width;
    for (let x = 0; x < 1024; x += w) c.fillText(pezzo, x, 34);
  }
  const t = new THREE.CanvasTexture(tela);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = THREE.RepeatWrapping;
  return t;
}

/** La lampada che lampeggia sull'angolo del cartello. */
function disegnaLampada() {
  const tela = document.createElement("canvas");
  tela.width = tela.height = 128;
  const c = tela.getContext("2d");
  if (c) {
    const g = c.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, "#FFFFFF");
    g.addColorStop(0.18, FLUO.arancio);
    g.addColorStop(1, "rgba(255,107,0,0)");
    c.fillStyle = g;
    c.fillRect(0, 0, 128, 128);
  }
  const t = new THREE.CanvasTexture(tela);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

type Riflesso = THREE.ShaderMaterial & {
  uniforms: Record<"uFascia" | "uForza" | "uAlone" | "uOpacita" | "uAspetto", { value: number }> & {
    uPuntatore: { value: THREE.Vector2 };
    uColore: { value: THREE.Color };
  };
};

const APRI: Record<string, string> = { it: "Apri ↗", en: "Open ↗", es: "Abrir ↗" };

function Carte({
  carte, selezionato, focale, onSeleziona, ridotto, onPronta, tema, conIngresso, moduloAperto, attiva, lingua,
}: Omit<Props, "onInteragisci" | "stretto" | "testiMusica" | "testiEco" | "testoUlivo" | "onOlio"> & { attiva: React.MutableRefObject<string | null> }) {
  const [grafica, setGrafica] = useState<Grafica | null>(null);
  // i video degli schermi: nulla si scarica all'apertura; il video si chiede solo quando la sua carta
  // entra nell'inquadratura, e si ferma quando ne esce. Finché non gira, lo schermo mostra la schermata
  const filmati = useRef<(HTMLVideoElement | null)[]>([]);
  const inVideo = useRef<boolean[]>([]);
  const videoPronti = useRef(false);
  const vista = useMemo(() => ({ punto: new THREE.Vector3() }), []);
  const [sopra, setSopra] = useState<string | null>(null);
  const gruppi = useRef<(THREE.Group | null)[]>([]);
  const lastre = useRef<(THREE.Mesh | null)[]>([]);
  const materiali = useRef<(THREE.MeshBasicMaterial | null)[]>([]);
  const filigrane = useRef<(THREE.MeshBasicMaterial | null)[]>([]);
  const apriMat = useRef<(THREE.MeshBasicMaterial | null)[]>([]);
  const lampade = useRef<(THREE.SpriteMaterial | null)[]>([]);
  const nastriMat = useRef<(THREE.MeshBasicMaterial | null)[]>([]);
  // gli oggetti che accompagnano i lavori: si costruiscono una volta, i modelli arrivano quando arrivano
  const supporti = useMemo(() => carte.map((c) => (c.posto.supporto ? supporto(c.posto.supporto) : null)), [carte]);
  const riflessi = useMemo(
    () =>
      carte.map(
        () =>
          new THREE.ShaderMaterial({
            vertexShader: RIFLESSO_VERT,
            fragmentShader: RIFLESSO_FRAG,
            uniforms: {
              uFascia: { value: -1 },
              uForza: { value: 0 },
              uAlone: { value: 0 },
              uOpacita: { value: 0 },
              uAspetto: { value: PANNELLO.largo / PANNELLO.alto },
              uPuntatore: { value: new THREE.Vector2(0.5, 0.5) },
              uColore: { value: new THREE.Color() },
            },
            transparent: true,
            depthWrite: false,
            blending: THREE.AdditiveBlending,
            toneMapped: false,
          }) as Riflesso
      ),
    [carte]
  );
  useEffect(() => () => riflessi.forEach((r) => r.dispose()), [riflessi]);
  // il tema cambia il colore del riflesso, non i materiali
  useEffect(() => {
    riflessi.forEach((r) => r.uniforms.uColore.value.set(tema === "scuro" ? "#FFFFFF" : "#FFF8EC"));
  }, [riflessi, tema]);
  const puntatore = useRef(new THREE.Vector2());
  const moduloRif = useRef(false);
  const opacitaPortale = useRef({ current: 0 });
  const famiglie = useMemo(() => leggiFamiglie(), []);
  const cambio = useRef(-1e9);
  const inizio = useRef<number | null>(null);
  const gl = useThree((s) => s.gl);
  const scena3d = useThree((s) => s.scene);
  const camera = useThree((s) => s.camera);
  const p = PALETTE[tema];

  useEffect(() => {
    let annullato = false;
    (async () => {
      const f = leggiFamiglie();
      await Promise.all([
        document.fonts.load(`300 64px ${f.serif}`),
        document.fonts.load(`400 20px ${f.mono}`),
        document.fonts.load(`500 20px ${f.mono}`),
      ]).catch(() => undefined);
      const immagini = await Promise.all(
        carte.map((c) => (c.immagine ? caricaImmagine(c.immagine) : Promise.resolve(null)))
      );
      if (annullato) return;
      const anis = gl.capabilities.getMaxAnisotropy();
      const pannelli = carte.map((c, i) => {
        const tela = document.createElement("canvas");
        disegnaPannello(tela, c.dati, f, 1000 + i * 97, tema === "scuro", !!immagini[i]);
        const t = new THREE.CanvasTexture(tela);
        t.colorSpace = THREE.SRGBColorSpace;
        t.anisotropy = anis;
        return t;
      });
      const frammenti = carte.map((c) => {
        const t = disegnaFrammento(c.frammento, f.mono);
        t.anisotropy = anis;
        return t;
      });
      const pagine = immagini.map((img) => {
        if (!img) return null;
        const t = new THREE.Texture(img);
        t.colorSpace = THREE.SRGBColorSpace;
        t.anisotropy = anis;
        t.needsUpdate = true;
        return t;
      });
      const schermi = pagine.map((t) => (t ? materialeSchermo(t) : null));
      const rapporti = immagini.map((img) => (img ? img.naturalWidth / img.naturalHeight : 1));
      const nastri = carte.map((c) =>
        c.dati.motivo === "cantiere" ? disegnaNastro(c.dati.avviso ?? "", f.mono) : null
      );
      setGrafica({
        pannelli, schermi, rapporti, frammenti, nastri,
        lampada: disegnaLampada(), apri: disegnaApri(APRI[lingua] ?? APRI.it, f.mono), alone: disegnaAlone(),
        conSchermo: immagini.map((i) => !!i), famiglie: f, tema,
      });
      // Prima di aprire la stanza: si aspetta che React monti le carte, poi si compilano in anticipo
      // gli shader di tutto ciò che è nella scena (anche quello fuori inquadratura) e si caricano
      // le immagini sulla scheda video. Così il primo giro di camera non si inceppa a compilare.
      // Se la compilazione tarda oltre i quattro secondi, la stanza si apre comunque.
      await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
      if (annullato) return;
      await Promise.race([precompila(gl, scena3d, camera), new Promise((r) => setTimeout(r, 4000))]);
      if (annullato) return;
      [...pannelli, ...frammenti, ...pagine, ...nastri].forEach((t) => {
        if (t) gl.initTexture(t);
      });
      onPronta();
      // da qui i video possono partire, uno per volta, quando la camera arriva alla loro carta
      videoPronti.current = true;
      // gli ospiti che arrivano dopo (modelli scaricati con calma): altri passaggi nei primi venti secondi
      for (let i = 0; i < 8 && !annullato; i++) {
        await new Promise((r) => setTimeout(r, 2500));
        if (!annullato) await precompila(gl, scena3d, camera);
      }
    })();
    return () => {
      annullato = true;
      videoPronti.current = false;
      filmati.current.forEach((v) => {
        if (!v) return;
        v.pause();
        v.removeAttribute("src");
        v.load();
      });
      filmati.current = [];
      inVideo.current = [];
    };
    // la grafica dipende da lingua e tema: quando cambiano la scena si rimonta
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(
    () => () => {
      grafica?.pannelli.forEach((t) => t.dispose());
      grafica?.schermi.forEach((m) => {
        m?.uniforms.uPagina.value.dispose();
        m?.dispose();
      });
      grafica?.nastri.forEach((t) => t?.dispose());
      grafica?.lampada.dispose();
      grafica?.apri.dispose();
      grafica?.alone.dispose();
      grafica?.frammenti.forEach((t) => t.dispose());
    },
    [grafica]
  );

  // il tema cambia la carta dei pannelli: si ridisegnano sulle loro tele, senza ricreare la scena
  useEffect(() => {
    if (!grafica || grafica.tema === tema) return;
    grafica.tema = tema;
    carte.forEach((c, i) => {
      if (c.dati.contatto || c.dati.uliveto) return;
      const t = grafica.pannelli[i];
      disegnaPannello(t.image as HTMLCanvasElement, c.dati, grafica.famiglie, 1000 + i * 97, tema === "scuro", grafica.conSchermo[i]);
      t.needsUpdate = true;
    });
  }, [grafica, tema, carte]);

  // di notte gli oggetti si accendono appena
  useEffect(() => {
    supporti.forEach((sp) => sp?.setNotte(tema === "scuro"));
  }, [supporti, tema]);

  useEffect(() => {
    mondo.cartaSotto = sopra !== null;
    document.body.style.cursor = sopra ? "pointer" : "";
    if (sopra) suono.effetto("sfiora");
    return () => {
      document.body.style.cursor = "";
    };
  }, [sopra]);

  useFrame((stato, dt) => {
    if (!grafica) return;
    if (inizio.current === null) inizio.current = stato.clock.elapsedTime;
    const t = stato.clock.elapsedTime - inizio.current;
    const k = 1 - Math.exp(-dt * (ridotto ? 60 : 7));

    // il lavoro attivo, per il cielo: aperto, sotto il mouse o col fuoco da tastiera
    attiva.current = moduloAperto
      ? null
      : selezionato ?? sopra ?? (focale !== null ? carte[focale]?.id ?? null : null);

    mondo.modulo = moduloAperto;
    // a loop acceso il fascio di luce batte a tempo
    const b = mondo.battito;
    const aTempo = b.attivo && !ridotto ? 0.55 + 0.75 * Math.exp(-b.fase * 4) : 1;

    // il modulo aperto fa affondare i lavori uno dopo l'altro; alla chiusura riemergono
    if (moduloRif.current !== moduloAperto) {
      moduloRif.current = moduloAperto;
      cambio.current = stato.clock.elapsedTime;
    }
    const dalCambio = stato.clock.elapsedTime - cambio.current;

    carte.forEach((c, i) => {
      // il portale ha la sua grafica: qui gli si passa solo quanto deve essere visibile
      if (c.dati.contatto) {
        const entrataP = ridotto || !conIngresso ? 1 : THREE.MathUtils.smoothstep(t, 0.6 + i * 0.08, 1.8 + i * 0.08);
        const affondoP = moduloAperto
          ? THREE.MathUtils.smoothstep(dalCambio, 0, 1.2)
          : 1 - THREE.MathUtils.smoothstep(dalCambio, 0.3, 1.5);
        const bersaglio = entrataP * (1 - (ridotto ? (moduloAperto ? 1 : 0) : affondoP)) * (selezionato ? 0 : 1);
        opacitaPortale.current.current = THREE.MathUtils.lerp(opacitaPortale.current.current, bersaglio, k);
        return;
      }
      const g = gruppi.current[i];
      const lastra = lastre.current[i];
      const m = materiali.current[i];
      const fil = filigrane.current[i];
      if (!g || !lastra || !m || !fil) return;
      const { a, r, s } = c.posto;

      // ingresso: i pannelli salgono dal suolo, uno dopo l'altro
      const entrata = ridotto || !conIngresso ? 1 : THREE.MathUtils.smoothstep(t, 0.3 + i * 0.08, 0.3 + i * 0.08 + 0.9);
      const accesa = c.id === selezionato || (!selezionato && (c.id === sopra || focale === i));
      const altra = !!selezionato && c.id !== selezionato;

      // il pannello acceso si fa avanti e cresce appena
      const rr = r - (accesa && !selezionato ? 0.35 * s : 0);
      g.position.x = THREE.MathUtils.lerp(g.position.x, Math.sin(a) * rr, k);
      g.position.z = THREE.MathUtils.lerp(g.position.z, -Math.cos(a) * rr, k);
      const affondo = ridotto
        ? (moduloAperto ? 1 : 0)
        : moduloAperto
          ? THREE.MathUtils.smoothstep(dalCambio, i * 0.06, i * 0.06 + 1.6)
          : 1 - THREE.MathUtils.smoothstep(dalCambio, 0.15 + i * 0.04, 0.15 + i * 0.04 + 1.3);
      g.position.y = PELO_ACQUA - (1 - entrata) * 2.4 * s - affondo * affondo * 2.8 * s;
      g.visible = entrata > 0.01 && affondo < 0.99;
      const gs = s * (accesa && !selezionato ? 1.04 : 1);
      g.scale.setScalar(THREE.MathUtils.lerp(g.scale.x, gs, k));

      // inclinazione verso il puntatore, solo sul pannello sotto il mouse
      const inclina = c.id === sopra && !selezionato && !ridotto;
      lastra.rotation.x = THREE.MathUtils.lerp(lastra.rotation.x, inclina ? -puntatore.current.y * 0.08 : 0, k);
      lastra.rotation.y = THREE.MathUtils.lerp(lastra.rotation.y, inclina ? puntatore.current.x * 0.12 : 0, k);

      const sp = supporti[i];
      if (sp && !ridotto && c.posto.supporto === "arnia") muoviApi(sp.gruppo, stato.clock.elapsedTime);

      m.opacity = THREE.MathUtils.lerp(m.opacity, (altra ? 0.25 : 1) * entrata * (1 - affondo * 0.85), k);
      const am = apriMat.current[i];
      if (am) am.opacity = THREE.MathUtils.lerp(am.opacity, c.id === sopra && !selezionato ? 1 : 0, k);

      // la pagina nel suo giro: scorre, si allontana intera, torna in cima; ogni pannello col suo passo
      const schermo = grafica.schermi[i];
      // il video: si crea la prima volta che la carta sta nell'inquadratura, poi gira solo finché ci resta
      if (schermo && c.video && videoPronti.current && !ridotto) {
        const ndc = vista.punto.setFromMatrixPosition(g.matrixWorld).project(stato.camera);
        const inQuadro = g.visible && ndc.z < 1 && Math.abs(ndc.x) < 0.85 && Math.abs(ndc.y) < 1;
        let v = filmati.current[i];
        if (inQuadro && !v) {
          v = document.createElement("video");
          v.muted = true;
          v.loop = true;
          v.playsInline = true;
          v.preload = "none";
          v.src = c.video;
          const film = v;
          film.addEventListener(
            "playing",
            () => {
              if (!videoPronti.current) return;
              const vt = new THREE.VideoTexture(film);
              vt.colorSpace = THREE.SRGBColorSpace;
              const vecchia = schermo.uniforms.uPagina.value;
              schermo.uniforms.uPagina.value = vt;
              vecchia.dispose();
              inVideo.current[i] = true;
            },
            { once: true }
          );
          filmati.current[i] = film;
        }
        if (v && inQuadro && v.paused) v.play().catch(() => undefined);
        if (v && !inQuadro && !v.paused) v.pause();
      }
      if (schermo) {
        schermo.uniforms.uOpacita.value = m.opacity;
        if (inVideo.current[i]) schermo.uniforms.uRett.value.set(0, 0, 1, 1);
        else if (!ridotto) {
          const passo = 0.085 + ((i * 37) % 7) * 0.012;
          giroPagina(stato.clock.elapsedTime + i * 2.7, grafica.rapporti[i], accesa ? passo * 1.6 : passo, schermo.uniforms.uRett.value);
        } else giroPagina(0, grafica.rapporti[i], 1, schermo.uniforms.uRett.value, true);
      }

      // cantiere: il nastro scorre, la lampada lampeggia
      const nastro = grafica.nastri[i];
      if (nastro) {
        const tt = stato.clock.elapsedTime;
        if (!ridotto) nastro.offset.x = (tt * 0.12) % 1;
        const lm = lampade.current[i];
        if (lm) lm.opacity = m.opacity * (ridotto ? 0.8 : Math.sin(tt * 7) > 0 ? 1 : 0.15);
        const nm = nastriMat.current[i];
        if (nm) nm.opacity = m.opacity;
      }

      // luce: il fascio del faro quando passa sotto il lavoro, e il riflesso del puntatore
      const rf = riflessi[i];
      if (rf) {
        const giro = Math.PI * 2;
        const fase = (((faroAl(stato.clock.elapsedTime) - a) % giro) + giro) % giro;
        const inCorso = !ridotto && fase < DURATA_FASCIO;
        rf.uniforms.uFascia.value = inCorso ? -0.65 + (fase / DURATA_FASCIO) * 1.9 : -1;
        rf.uniforms.uForza.value = inCorso ? (tema === "scuro" ? 0.3 : 0.24) * aTempo : 0;
        const alone = c.id === sopra && !selezionato && !ridotto ? 1 : 0;
        rf.uniforms.uAlone.value = THREE.MathUtils.lerp(rf.uniforms.uAlone.value, alone, k);
        rf.uniforms.uPuntatore.value.set((puntatore.current.x + 1) / 2, (puntatore.current.y + 1) / 2);
        rf.uniforms.uOpacita.value = m.opacity;
      }
      const filB = c.id === selezionato ? 0.72 : accesa ? 0.42 : altra ? 0 : p.filigranaRiposo;
      fil.opacity = THREE.MathUtils.lerp(fil.opacity, filB * entrata, k * 0.6);
    });
  });

  if (!grafica) return null;

  const L = PANNELLO.largo, A = PANNELLO.alto;
  return (
    <>
      {carte.map((c, i) => {
        // l'ingresso dell'uliveto non è un lavoro: al suo posto c'è il cancello (IngressoUliveto)
        if (c.dati.uliveto) return null;
        if (c.dati.contatto) {
          // il contatto è il cassetto aperto, nella zona dello sviluppatore
          return (
            <Portale
              key={c.id}
              notte={tema === "scuro"}
              titolo={c.dati.titolo}
              sotto={c.dati.tipo}
              mono={famiglie.mono}
              serif={famiglie.serif}
              opacita={opacitaPortale.current}
              ridotto={ridotto}
              onApri={() => onSeleziona(c.id)}
              onSfiora={() => suono.effetto("sfiora")}
            />
          );
        }
        const { a, r, s } = c.posto;
        const sp = supporti[i];
        const schermo = grafica.schermi[i];
        // sopra la sedia di Bellelli il pannello si alza
        const su = sollevamento(c.posto.supporto);
        return (
          <group
            key={c.id}
            ref={(g) => {
              gruppi.current[i] = g;
            }}
            position={[Math.sin(a) * r, PELO_ACQUA, -Math.cos(a) * r]}
            rotation={[0, -a, 0]}
            scale={s}
          >
            {/* l'oggetto che richiama il lavoro, a terra accanto al pannello, nella sua posa */}
            {sp && <primitive object={sp.gruppo} />}
            {/* di notte il pannello è un totem acceso: un alone dietro e una pozza di luce a terra davanti */}
            {tema === "scuro" && (
              <>
                <mesh position={[0, MEZZO + su, -0.03]} raycast={() => null} renderOrder={1}>
                  <planeGeometry args={[L * 1.9, A * 1.45]} />
                  <meshBasicMaterial map={grafica.alone} color="#8FA6D8" transparent opacity={0.32} depthWrite={false} blending={THREE.AdditiveBlending} toneMapped={false} />
                </mesh>
                <mesh position={[0, 0.01, 0.55]} rotation={[-Math.PI / 2, 0, 0]} raycast={() => null} renderOrder={1}>
                  <planeGeometry args={[L * 2.2, 1.5]} />
                  <meshBasicMaterial map={grafica.alone} color="#E8DCC4" transparent opacity={0.28} depthWrite={false} blending={THREE.AdditiveBlending} toneMapped={false} />
                </mesh>
              </>
            )}
            <mesh
              ref={(l) => {
                lastre.current[i] = l;
              }}
              position={[0, MEZZO + su, 0]}
              userData={{ carta: true }}
              renderOrder={3}
              onPointerOver={(e: ThreeEvent<PointerEvent>) => {
                e.stopPropagation();
                setSopra(c.id);
              }}
              onPointerMove={(e: ThreeEvent<PointerEvent>) => {
                if (e.uv) puntatore.current.set(e.uv.x * 2 - 1, e.uv.y * 2 - 1);
              }}
              onPointerOut={() => setSopra((x) => (x === c.id ? null : x))}
              onClick={(e: ThreeEvent<MouseEvent>) => {
                e.stopPropagation();
                if (e.delta > 6) return; // era un trascinamento
                onSeleziona(c.id);
              }}
            >
              <planeGeometry args={[L, A]} />
              <meshBasicMaterial
                ref={(m) => {
                  materiali.current[i] = m;
                }}
                map={grafica.pannelli[i]}
                transparent
                opacity={0}
                toneMapped={false}
              />
              {schermo && (
                <mesh position={[SCHERMO.x, SCHERMO.y, -0.004]} raycast={() => null} renderOrder={2} material={schermo}>
                  <planeGeometry args={[SCHERMO.largo + 0.02, SCHERMO.alto + 0.02]} />
                </mesh>
              )}
              <mesh position={[0, 0, 0.004]} raycast={() => null} renderOrder={4} material={riflessi[i]}>
                <planeGeometry args={[L, A]} />
              </mesh>
              {/* "Apri": compare sullo schermo quando ci si passa sopra */}
              <mesh position={[SCHERMO.x, SCHERMO.y - SCHERMO.alto / 2 + 0.13, 0.012]} raycast={() => null} renderOrder={6}>
                <planeGeometry args={[0.4, 0.12]} />
                <meshBasicMaterial
                  ref={(m) => {
                    apriMat.current[i] = m;
                  }}
                  map={grafica.apri}
                  transparent
                  opacity={0}
                  depthWrite={false}
                  toneMapped={false}
                />
              </mesh>
              {grafica.nastri[i] && (
                <>
                  <mesh position={[0.03, SCHERMO.y - 0.1, 0.008]} rotation={[0, 0, 0.32]} raycast={() => null} renderOrder={5}>
                    <planeGeometry args={[L * 1.25, 0.1]} />
                    <meshBasicMaterial
                      ref={(n) => {
                        nastriMat.current[i] = n;
                      }}
                      map={grafica.nastri[i]}
                      transparent
                      opacity={0}
                      toneMapped={false}
                    />
                  </mesh>
                  <sprite position={[-L / 2 + 0.06, A / 2 + 0.01, 0.02]} scale={[0.26, 0.26, 1]} raycast={() => null} renderOrder={6}>
                    <spriteMaterial
                      ref={(l) => {
                        lampade.current[i] = l;
                      }}
                      map={grafica.lampada}
                      transparent
                      opacity={0}
                      depthWrite={false}
                      blending={THREE.AdditiveBlending}
                      toneMapped={false}
                    />
                  </sprite>
                </>
              )}
            </mesh>
            {/* filigrana: il testo dietro il lavoro, sopra il pannello e un passo indietro */}
            <mesh position={[-0.1, PANNELLO.daTerra + su + A + 0.55, -0.6]} raycast={() => null} renderOrder={1}>
              <planeGeometry args={[1.9, 1.9 * (440 / 1024)]} />
              <meshBasicMaterial
                ref={(m) => {
                  filigrane.current[i] = m;
                }}
                map={grafica.frammenti[i]}
                color={p.filigrana}
                transparent
                opacity={0}
                depthWrite={false}
                toneMapped={false}
              />
            </mesh>
          </group>
        );
      })}
    </>
  );
}

/* --------------------------------------------------- zona dello sviluppatore */

/**
 * La zona dello sviluppatore: monta la Zona (ospiti/zonaSviluppatore.ts) una volta sola e la tiene viva
 * anche quando cambia il tema. Libri e drum machine si cliccano; il resto non risponde al puntatore.
 */
function ZonaSviluppatore({ notte, ridotto, testi }: { notte: boolean; ridotto: boolean; testi: [string, string] }) {
  const [zona] = useState(() => new Zona(notte));
  useEffect(() => zona.setTesti(testi[0], testi[1]), [zona, testi]);
  useEffect(() => () => zona.libera(), [zona]);
  useEffect(() => zona.setNotte(notte), [zona, notte]);
  const [sopra, setSopra] = useState<Azione | null>(null);
  useEffect(() => {
    document.body.style.cursor = sopra ? "pointer" : "";
    zona.mostraTitolo(sopra?.tipo === "libro" ? sopra.indice : null);
    zona.evidenziaMusica(sopra?.tipo === "drum");
    zona.evidenziaFreccia(sopra?.tipo === "brano" ? sopra.verso : null);
    return () => {
      document.body.style.cursor = "";
    };
  }, [sopra, zona]);
  useFrame(({ clock, camera }, dt) => zona.aggiorna(clock.elapsedTime, Math.min(dt, 0.25), camera, ridotto));
  const azione = (e: ThreeEvent<PointerEvent | MouseEvent>) => (e.object.userData.azione as Azione | undefined) ?? null;
  return (
    <primitive
      object={zona.gruppo}
      onPointerOver={(e: ThreeEvent<PointerEvent>) => {
        const a = azione(e);
        if (!a) return;
        e.stopPropagation();
        setSopra(a);
      }}
      onPointerOut={() => setSopra(null)}
      onClick={(e: ThreeEvent<MouseEvent>) => {
        const a = azione(e);
        if (!a || e.delta > 6) return;
        e.stopPropagation();
        if (a.tipo === "drum") suono.drum();
        else if (a.tipo === "brano") suono.cambiaBrano(a.verso);
        else window.open(LIBRI[a.indice].url, "_blank", "noopener");
      }}
    />
  );
}

/** Il podere dell'ulivo, sullo sfondo dell'ingresso dell'uliveto: si guarda soltanto, non si clicca. */
function Podere({ notte, ridotto }: { notte: boolean; ridotto: boolean }) {
  const [ulivo] = useState(() => new Ulivo(notte));
  useEffect(() => () => ulivo.libera(), [ulivo]);
  useEffect(() => ulivo.setNotte(notte), [ulivo, notte]);
  useFrame(({ clock }) => ulivo.aggiorna(clock.elapsedTime, ridotto));
  return <primitive object={ulivo.gruppo} />;
}

/** L'ingresso dell'uliveto, al suo posto sull'anello: il cancello si apre al passaggio, il clic porta dentro. */
function IngressoUliveto({ notte, testo, onApri }: { notte: boolean; testo: string; onApri: (x: number, y: number) => void }) {
  const [ingresso] = useState(() => new Ingresso(RAGGIO_ULIVETO, notte));
  useEffect(() => () => ingresso.libera(), [ingresso]);
  useEffect(() => ingresso.setNotte(notte), [ingresso, notte]);
  useEffect(() => ingresso.setTesto(testo), [ingresso, testo]);
  const [sopra, setSopra] = useState(false);
  useEffect(() => {
    ingresso.evidenzia(sopra);
    document.body.style.cursor = sopra ? "pointer" : "";
    return () => {
      document.body.style.cursor = "";
    };
  }, [sopra, ingresso]);
  useFrame(({ clock }, dt) => ingresso.aggiorna(clock.elapsedTime, Math.min(dt, 0.1)));
  return (
    <primitive
      object={ingresso.gruppo}
      onPointerOver={(e: ThreeEvent<PointerEvent>) => {
        if (!e.object.userData.olio) return;
        e.stopPropagation();
        setSopra(true);
      }}
      onPointerOut={() => setSopra(false)}
      onClick={(e: ThreeEvent<MouseEvent>) => {
        if (!e.object.userData.olio || e.delta > 6) return;
        e.stopPropagation();
        onApri(e.nativeEvent.clientX, e.nativeEvent.clientY);
      }}
    />
  );
}

/** L'Etna all'orizzonte: lo stesso oggetto di giorno e di notte. */
function Vulcano({ notte, ridotto }: { notte: boolean; ridotto: boolean }) {
  const [etna] = useState(() => new Etna(notte));
  useEffect(() => () => etna.libera(), [etna]);
  useEffect(() => etna.setNotte(notte), [etna, notte]);
  useFrame(({ clock }) => {
    if (!ridotto) etna.aggiorna(clock.elapsedTime);
  });
  return <primitive object={etna.gruppo} />;
}

/** La città sul retro della scena: di notte una metropoli accesa, di giorno un paese bianco. */
function Metropoli({ notte, ridotto }: { notte: boolean; ridotto: boolean }) {
  const [citta] = useState(() => new Citta(notte));
  useEffect(() => () => citta.libera(), [citta]);
  useEffect(() => citta.setNotte(notte), [citta, notte]);
  useFrame(({ clock }) => {
    if (!ridotto) citta.aggiorna(clock.elapsedTime);
  });
  return <primitive object={citta.gruppo} />;
}

/** L'orizzonte fra lo sviluppatore e la città: porto e faro di notte, colline siciliane di giorno. */
function Orizzonte({ notte, ridotto }: { notte: boolean; ridotto: boolean }) {
  const [lontano] = useState(() => new Lontano(notte));
  useEffect(() => () => lontano.libera(), [lontano]);
  useEffect(() => lontano.setNotte(notte), [lontano, notte]);
  useFrame(({ clock }) => {
    if (!ridotto) lontano.aggiorna(clock.elapsedTime);
  });
  return <primitive object={lontano.gruppo} />;
}

/** L'orizzonte fra l'Etna e la città: le Eolie di giorno, il luna park di notte. */
function Riviera({ notte, ridotto }: { notte: boolean; ridotto: boolean }) {
  const [riva] = useState(() => new Riva(notte));
  useEffect(() => () => riva.libera(), [riva]);
  useEffect(() => riva.setNotte(notte), [riva, notte]);
  useFrame(({ clock }) => {
    if (!ridotto) riva.aggiorna(clock.elapsedTime);
  });
  return <primitive object={riva.gruppo} />;
}

/** Di notte, sui colli di Bologna accanto a San Luca, il rave di Montedonato. */
function FestaLibera({ notte, ridotto }: { notte: boolean; ridotto: boolean }) {
  const [rave] = useState(() => new Rave(notte));
  useEffect(() => () => rave.libera(), [rave]);
  useEffect(() => rave.setNotte(notte), [rave, notte]);
  useFrame(({ clock }) => {
    if (!ridotto) rave.aggiorna(clock.elapsedTime);
  });
  return <primitive object={rave.gruppo} />;
}

/** I luoghi di Livio: Sicilia, Argentina, le maschere. Ognuno si spegne in ATTIVI (ospiti/luoghi.ts). */
function Posti({ notte, ridotto, testiEco }: { notte: boolean; ridotto: boolean; testiEco: string[] }) {
  const [luoghi] = useState(() => new Luoghi(notte, testiEco));
  useEffect(() => () => luoghi.libera(), [luoghi]);
  useEffect(() => luoghi.setNotte(notte), [luoghi, notte]);
  useFrame(({ clock, camera }) => {
    if (!ridotto) luoghi.aggiorna(clock.elapsedTime, camera);
  });
  return <primitive object={luoghi.gruppo} />;
}

const ALBA_VERT = `varying vec3 vD; void main(){ vD = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const ALBA_FRAG = `
uniform float uK;
uniform float uSale;
varying vec3 vD;
void main(){
  float y = vD.y;
  // la fascia calda: all'alba sale dall'orizzonte, al tramonto vi scende
  float centro = mix(-0.05, 0.35, uSale > 0.5 ? uK : 1.0 - uK);
  float f = exp(-pow((y - centro) / 0.22, 2.0));
  vec3 basso = vec3(1.0, 0.42, 0.18);
  vec3 medio = vec3(1.0, 0.68, 0.38);
  vec3 alto = vec3(0.42, 0.24, 0.52);
  vec3 c = mix(basso, medio, smoothstep(centro - 0.15, centro + 0.1, y));
  c = mix(c, alto, smoothstep(centro + 0.05, centro + 0.6, y));
  c = mix(c, vec3(0.98, 0.5, 0.42), f * 0.35);
  float a = sin(uK * 3.14159) * (0.55 + 0.45 * f) * smoothstep(-0.25, 0.05, y);
  gl_FragColor = vec4(c, a);
}`;

/**
 * Il passaggio fra notte e giorno: per tre secondi e mezzo il cielo si accende di un'alba (verso il giorno)
 * o di un tramonto (verso la notte), poi si spegne sul cielo nuovo. Con "riduci movimento" non c'è.
 */
function Transizione({ tema, ridotto }: { tema: Tema; ridotto: boolean }) {
  const mat = useRef<THREE.ShaderMaterial>(null);
  const prima = useRef(tema);
  // il progresso si accumula fotogramma per fotogramma (con un tetto): sui computer lenti il primo
  // fotogramma dopo il cambio di tema è lungo, e un orologio assoluto salterebbe tutta l'alba
  const k = useRef(1);
  const verso = useRef(1);
  const [uniformi] = useState(() => ({ uK: { value: 0 }, uSale: { value: 1 } }));
  useFrame((_, dt) => {
    const m = mat.current;
    if (!m) return;
    if (prima.current !== tema) {
      prima.current = tema;
      verso.current = tema === "chiaro" ? 1 : 0;
      k.current = 0;
    } else k.current += Math.min(dt, 1 / 30) / 3.5;
    const attiva = !ridotto && k.current < 1;
    m.visible = attiva;
    m.uniforms.uK.value = attiva ? k.current : 0;
    m.uniforms.uSale.value = verso.current;
  });
  return (
    <mesh renderOrder={-0.9} raycast={() => null}>
      <sphereGeometry args={[48, 32, 16]} />
      <shaderMaterial ref={mat} vertexShader={ALBA_VERT} fragmentShader={ALBA_FRAG} uniforms={uniformi} side={THREE.BackSide} transparent depthWrite={false} fog={false} visible={false} />
    </mesh>
  );
}

/**
 * Compila in anticipo gli shader di tutta la scena. three salta gli oggetti nascosti,
 * che poi si inceppano quando compaiono: per la durata della chiamata (sincrona, nessun
 * fotogramma in mezzo) si rendono visibili e subito dopo si rimettono come erano.
 */
function precompila(gl: THREE.WebGLRenderer, scena: THREE.Scene, camera: THREE.Camera) {
  const nascosti: THREE.Object3D[] = [];
  scena.traverse((o) => {
    if (!o.visible) {
      nascosti.push(o);
      o.visible = true;
    }
  });
  let attesa: Promise<unknown>;
  try {
    attesa = gl.compileAsync(scena, camera);
  } catch {
    attesa = Promise.resolve();
  }
  nascosti.forEach((o) => (o.visible = false));
  return attesa.catch(() => undefined);
}

/* --------------------------------------------------------- tempo e ritmo */

/**
 * Due compiti di regia del disegno.
 * Il battito: a ogni fotogramma legge dal suono la fase del loop e la scrive in mondo.battito.
 * Il ritmo: con il modulo aperto e le carte già affondate, la scena dietro il velo si ridisegna
 * dieci volte al secondo invece di sessanta, così l'energia intorno al modulo non si somma al 3D.
 */
function Ritmo({ moduloAperto, ridotto }: { moduloAperto: boolean; ridotto: boolean }) {
  const { setFrameloop, invalidate } = useThree();
  useEffect(() => {
    mondo.ridotto = ridotto;
  }, [ridotto]);
  useEffect(() => {
    if (!moduloAperto) {
      setFrameloop("always");
      return;
    }
    let giro: ReturnType<typeof setInterval> | undefined;
    // si aspetta che le carte siano affondate (circa tre secondi), poi si rallenta
    const attesa = setTimeout(() => {
      setFrameloop("demand");
      giro = setInterval(() => invalidate(), 100);
    }, 3200);
    return () => {
      clearTimeout(attesa);
      if (giro) clearInterval(giro);
      setFrameloop("always");
    };
  }, [moduloAperto, setFrameloop, invalidate]);
  useFrame(() => {
    const b = suono.battito();
    mondo.battito.attivo = !!b;
    if (b) {
      mondo.battito.fase = b.fase;
      mondo.battito.n = b.n;
    }
  });
  return null;
}

/**
 * Sfondo, nebbia e luce del cielo seguono il tema, sulla stessa scena.
 * La luce del cielo serve alle cose fatte di materia (la zona dello sviluppatore, gli ospiti);
 * le carte non ne usano. Di notte è la luce della luna, fredda ma non avara.
 */
function Ambiente({ tema }: { tema: Tema }) {
  const p = PALETTE[tema];
  const notte = tema === "scuro";
  return (
    <>
      <color attach="background" args={[p.fondo]} />
      <fogExp2 attach="fog" args={[p.fondo, p.nebbia]} />
      <hemisphereLight args={[notte ? "#8497CC" : "#F6F2EA", notte ? "#2A2833" : "#B8AFA0", notte ? 1.2 : 1.05]} />
    </>
  );
}

/* ----------------------------------------------------------------- camera */

function Regia({
  carte, selezionato, focale, onSeleziona, onInteragisci, ridotto, stretto, conIngresso, sguardoRef,
}: Omit<Props, "onPronta" | "tema" | "testiMusica" | "testiEco" | "testoUlivo" | "onOlio">) {
  const { camera, gl } = useThree();
  const s = useRef({
    // si comincia guardando la zona dello sviluppatore, il centro del mondo
    yaw: ANGOLO_ZONA - Math.PI * 2,
    pitch: conIngresso && !ridotto ? -0.22 : SGUARDO,
    vy: 0,
    trascina: false, lx: 0, ly: 0, ultimo: -1e9,
    /** l'ultima volta che il mouse si è mosso sulla scena: mentre si punta, la rotazione automatica aspetta */
    mouse: -1e9,
  });
  const selRif = useRef(selezionato);
  useEffect(() => {
    selRif.current = selezionato;
  }, [selezionato]);

  useEffect(() => {
    const el = gl.domElement;
    const giu = (e: PointerEvent) => {
      s.current.trascina = true;
      s.current.lx = e.clientX;
      s.current.ly = e.clientY;
    };
    const muovi = (e: PointerEvent) => {
      const st = s.current;
      if (!st.trascina) return;
      const dx = e.clientX - st.lx;
      const dy = e.clientY - st.ly;
      st.lx = e.clientX;
      st.ly = e.clientY;
      if (Math.abs(dx) + Math.abs(dy) < 1) return;
      if (selRif.current && Math.abs(dx) > 4) onSeleziona(null);
      const k = e.pointerType === "touch" ? 0.006 : 0.0042;
      st.vy = -dx * k;
      st.yaw += st.vy;
      st.pitch = THREE.MathUtils.clamp(st.pitch + dy * k * 0.6, -0.25, 0.75);
      st.ultimo = performance.now();
      onInteragisci();
    };
    const su = () => {
      s.current.trascina = false;
    };
    const rotella = (e: WheelEvent) => {
      e.preventDefault();
      if (selRif.current) return;
      s.current.vy += (e.deltaY + e.deltaX) * 0.0005;
      s.current.ultimo = performance.now();
      onInteragisci();
    };
    const punta = (e: PointerEvent) => {
      if (e.pointerType === "mouse") s.current.mouse = performance.now();
    };
    el.addEventListener("pointerdown", giu);
    el.addEventListener("pointermove", punta);
    window.addEventListener("pointermove", muovi);
    window.addEventListener("pointerup", su);
    window.addEventListener("pointercancel", su);
    el.addEventListener("wheel", rotella, { passive: false });
    return () => {
      el.removeEventListener("pointerdown", giu);
      el.removeEventListener("pointermove", punta);
      window.removeEventListener("pointermove", muovi);
      window.removeEventListener("pointerup", su);
      window.removeEventListener("pointercancel", su);
      el.removeEventListener("wheel", rotella);
    };
  }, [gl, onSeleziona, onInteragisci]);

  useEffect(() => {
    camera.position.set(0, conIngresso && !ridotto ? 0.9 : 0, 0);
  }, [camera, conIngresso, ridotto]);

  const bersaglio = useRef(new THREE.Vector3());
  const sguardo = useRef(new THREE.Vector3());

  useFrame((_, dt) => {
    const st = s.current;
    const posB = bersaglio.current;
    const guarda = sguardo.current;
    const i = selezionato ? carte.findIndex((c) => c.id === selezionato) : -1;
    const ease = (v: number) => (ridotto ? 1 : 1 - Math.exp(-dt * v));

    if (i >= 0) {
      const c = carte[i];
      const { a, s: g } = c.posto;
      st.yaw = THREE.MathUtils.lerp(st.yaw, piuVicino(st.yaw, a), ease(3));
      st.pitch = THREE.MathUtils.lerp(st.pitch, SGUARDO, ease(3));
      st.vy = 0;
      // davanti all'oggetto, a una distanza che dipende da quanto è grande
      const centro = centroSchermo(c);
      const dist = (stretto ? 4.6 : 3.7) * g;
      posB.copy(direzione(a)).multiplyScalar(c.posto.r - dist);
      // la vignetta copre il lato destro: la camera scivola a destra e il lavoro resta a sinistra, di fronte
      const lato = stretto ? 0 : 0.85 * g;
      posB.x += Math.cos(a) * lato;
      posB.z += Math.sin(a) * lato;
      // all'altezza dello schermo; sul telefono un po' più in basso, per lasciare spazio alla vignetta
      posB.y = centro.y + (stretto ? -0.45 : 0.05) * g;
    } else {
      if (focale !== null && !st.trascina) {
        // da tastiera: la camera si gira verso la carta col fuoco
        st.yaw = THREE.MathUtils.lerp(st.yaw, piuVicino(st.yaw, carte[focale]?.posto.a ?? st.yaw), ease(3.5));
        st.vy = 0;
      } else if (!st.trascina) {
        st.yaw += st.vy;
        st.vy *= Math.pow(0.92, dt * 60);
        const fermo = performance.now() - st.ultimo > 3000;
        // la stanza gira da sola, ma non mentre si punta una carta: altrimenti la carta scivola via sotto il clic
        const puntando = mondo.cartaSotto || performance.now() - st.mouse < 4000;
        if (fermo && !ridotto && !puntando) st.yaw += dt * 0.018;
      }
      if (!st.trascina) st.pitch = THREE.MathUtils.lerp(st.pitch, SGUARDO, ease(1.1));
      posB.set(0, 0, 0);
    }

    if (sguardoRef) sguardoRef.current = st.yaw;
    camera.position.lerp(posB, ease(i >= 0 ? 2.4 : 1.4));
    guarda
      .set(
        Math.sin(st.yaw) * Math.cos(st.pitch),
        Math.sin(st.pitch),
        -Math.cos(st.yaw) * Math.cos(st.pitch)
      )
      .add(camera.position);
    camera.lookAt(guarda);
  });

  return null;
}

/* ------------------------------------------------------------------ scena */

export default function Scena(props: Props) {
  const { stretto, tema, carte } = props;
  const p = PALETTE[tema];
  const attiva = useRef<string | null>(null);
  const [angoli, origini] = useMemo(() => {
    const an: Record<string, number> = {};
    const or: Record<string, THREE.Vector3> = {};
    carte.forEach((c) => {
      an[c.id] = c.posto.a;
      // i fili delle competenze partono da sopra lo schermo
      or[c.id] = centroSchermo(c).add(new THREE.Vector3(0, 0.5 * c.posto.s, 0));
    });
    return [an, or];
  }, [carte]);
  const mono = useMemo(() => leggiFamiglie().mono, []);
  return (
    <Canvas
      className="tela"
      aria-hidden="true"
      // densità massima 1,5 su desktop e 1,25 su schermi stretti
      dpr={stretto ? [1, 1.25] : [1, 1.5]}
      gl={{ antialias: true, powerPreference: "high-performance" }}
      camera={{ fov: stretto ? 72 : 55, near: 0.05, far: 60, position: [0, 0, 0] }}
      onPointerMissed={(e) => {
        if (e.type === "click") props.onSeleziona(null);
      }}
    >
      <Ambiente tema={tema} />
      <Ritmo moduloAperto={props.moduloAperto} ridotto={props.ridotto} />
      <Regia {...props} />
      <Carte
        carte={props.carte}
        selezionato={props.selezionato}
        focale={props.focale}
        onSeleziona={props.onSeleziona}
        ridotto={props.ridotto}
        onPronta={props.onPronta}
        tema={tema}
        conIngresso={props.conIngresso}
        moduloAperto={props.moduloAperto}
        attiva={attiva}
        lingua={props.lingua}
      />
      <ZonaSviluppatore notte={tema === "scuro"} ridotto={props.ridotto} testi={props.testiMusica} />
      <Podere notte={tema === "scuro"} ridotto={props.ridotto} />
      <IngressoUliveto notte={tema === "scuro"} testo={props.testoUlivo} onApri={props.onOlio} />
      <Vulcano notte={tema === "scuro"} ridotto={props.ridotto} />
      <Metropoli notte={tema === "scuro"} ridotto={props.ridotto} />
      <Orizzonte notte={tema === "scuro"} ridotto={props.ridotto} />
      <Riviera notte={tema === "scuro"} ridotto={props.ridotto} />
      <FestaLibera notte={tema === "scuro"} ridotto={props.ridotto} />
      <Posti notte={tema === "scuro"} ridotto={props.ridotto} testiEco={props.testiEco} />
      <Transizione tema={tema} ridotto={props.ridotto} />
      {tema === "chiaro" ? <CieloDiGiorno orizzonte={p.fondo} /> : <CieloDiNotte orizzonte={p.fondo} />}
      <Fauna
        notte={tema === "scuro"}
        ridotto={props.ridotto}
        stretto={stretto}
        pausa={!!props.selezionato || props.moduloAperto}
      />
      <Suolo notte={tema === "scuro"} fondo={p.fondo} stretto={stretto} ridotto={props.ridotto} conIngresso={props.conIngresso} />
      <Cielo
        notte={tema === "scuro"}
        colore={p.costellazione}
        lingua={props.lingua}
        angoli={angoli}
        origini={origini}
        attiva={attiva}
        ridotto={props.ridotto}
        stretto={stretto}
        mono={mono}
      />
    </Canvas>
  );
}
