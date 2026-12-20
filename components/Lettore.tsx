"use client";

import { useEffect, useState } from "react";
import { suono } from "./audio";

type Testi = { volume: string; posizione: string; prima: string; dopo: string; pausa: string; riprendi: string; live: string; liveNota: string; album: string; espandi: string; riduci: string };

const minuti = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

/**
 * Il lettore del pezzo: compare in basso a sinistra quando suona la musica di Juan Lee.
 * Il titolo, il pezzo prima, fermo e riprendi, il pezzo dopo, il cursore per spostarsi nel brano, il volume;
 * in fondo i link all'album, o per il live set la nota sulla serata (dentro il riquadro: fuori, sul telefono, si sovrapponevano).
 * Sul telefono parte ridotto a una riga, titolo e pausa: il tasto + mostra il resto.
 */
export default function Lettore({ testi, link }: { testi: Testi; link: readonly { nome: string; href: string }[] }) {
  const leggi = () => {
    const p = suono.pezzo();
    const pos = suono.posizione();
    return p && pos ? { titolo: p.titolo, artista: p.artista, live: p.live, t: pos.t, durata: pos.durata, fermo: suono.fermo() } : null;
  };
  const [stato, setStato] = useState(leggi);
  const [volume, setVolume] = useState(() => suono.volume());
  // mentre si trascina il cursore del brano, il tempo segue la mano e non il pezzo
  const [tiene, setTiene] = useState<number | null>(null);
  const [aperto, setAperto] = useState(false);

  useEffect(() => {
    const giro = setInterval(() => setStato(leggi()), 250);
    return () => clearInterval(giro);
  }, []);

  if (!stato) return null;
  const t = tiene ?? stato.t;
  return (
    <div className={`lettore${aperto ? "" : " lettore--ridotto"}`} role="group" aria-label={`${stato.artista} — ${stato.titolo}`}>
      <div className="lettore-riga">
        <p className="lettore-titolo">
          <span>{stato.artista}</span> {stato.titolo}
          {stato.live && <span className="lettore-live">{testi.live}</span>}
        </p>
        <button className="lettore-tasto lettore-prima" onClick={() => suono.cambiaBrano(-1)} aria-label={testi.prima} title={testi.prima}>
          ‹
        </button>
        <button
          className="lettore-tasto lettore-tasto--grande"
          onClick={() => {
            suono.pausa();
            setStato(leggi());
          }}
          aria-label={stato.fermo ? testi.riprendi : testi.pausa}
          title={stato.fermo ? testi.riprendi : testi.pausa}
        >
          <span className={stato.fermo ? "lettore-segno-play" : "lettore-segno-pausa"} aria-hidden="true" />
        </button>
        <button className="lettore-tasto lettore-dopo" onClick={() => suono.cambiaBrano(1)} aria-label={testi.dopo} title={testi.dopo}>
          ›
        </button>
        <button
          className="lettore-tasto lettore-apri"
          onClick={() => setAperto((v) => !v)}
          aria-expanded={aperto}
          aria-label={aperto ? testi.riduci : testi.espandi}
          title={aperto ? testi.riduci : testi.espandi}
        >
          <span aria-hidden="true">{aperto ? "−" : "+"}</span>
        </button>
      </div>
      <div className="lettore-riga">
        <span className="lettore-tempo">{minuti(t)}</span>
        <input
          className="lettore-cursore"
          type="range"
          min={0}
          max={Math.floor(stato.durata)}
          step={1}
          value={Math.floor(t)}
          aria-label={testi.posizione}
          aria-valuetext={`${minuti(t)} / ${minuti(stato.durata)}`}
          onChange={(e) => setTiene(Number(e.target.value))}
          onPointerUp={(e) => {
            suono.cerca(Number((e.target as HTMLInputElement).value));
            setTiene(null);
          }}
          onKeyUp={(e) => {
            suono.cerca(Number((e.target as HTMLInputElement).value));
            setTiene(null);
          }}
        />
        <span className="lettore-tempo">{minuti(stato.durata)}</span>
      </div>
      <div className="lettore-riga">
        <span className="lettore-etichetta" aria-hidden="true">
          {testi.volume}
        </span>
        <input
          className="lettore-cursore"
          type="range"
          min={0}
          max={1}
          step={0.01}
          value={volume}
          aria-label={testi.volume}
          onChange={(e) => {
            const v = Number(e.target.value);
            setVolume(v);
            suono.setVolume(v);
          }}
        />
      </div>
      {stato.live ? (
        <p className="lettore-nota">{testi.liveNota}</p>
      ) : (
        <nav className="lettore-nota lettore-album" aria-label={testi.album}>
          {testi.album}{" "}
          {link.map((m, i) => (
            <span key={m.nome}>
              {i > 0 && " · "}
              <a href={m.href} target="_blank" rel="noopener noreferrer">
                {m.nome}
              </a>
            </span>
          ))}
        </nav>
      )}
    </div>
  );
}
