"use client";

import Image from "next/image";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { hero, process, rooms, whatsappUrl, work } from "@/lib/content";
import type { Town as TownHandle } from "./gl/townScene";
import { ArrowIcon, ArrowRightIcon } from "./icons";
import { Fold, FoldButton } from "./Fold";
import { Inside } from "./Inside";
import { lockScroll, scrollToY } from "./SmoothScroll";

// The page's one big idea: the work is a town. One canvas stays pinned while
// ordinary HTML scrolls over it, and the scroll position decides which plot
// is facing the reader. All the copy is real, selectable, crawlable text;
// the canvas is scenery and the page reads the same without it.

const PROJECTS = work.items.length;
const FIRST_STEP = PROJECTS + 1;
const names = [...work.items.map((w) => w.title), "This plot is free"];

type Mode = "loading" | "live" | "flat";

function hasWebGL() {
  try {
    return !!document.createElement("canvas").getContext("webgl2");
  } catch {
    return false;
  }
}

/**
 * Copy for one stop, flush in the lower left corner of the screen. While the
 * town is live it holds the corner for as long as its building is in front,
 * then gives way to the next one. Without WebGL it just sits in the page.
 */
function Corner({ on, live, from, to, children }: {
  on: boolean;
  live: boolean;
  /** Keep holding the corner across the gap before / after this stop. */
  from: boolean;
  to: boolean;
  children: ReactNode;
}) {
  return (
    <div
      className={`absolute inset-x-0 flex flex-col justify-end ${live && from ? "-top-[40svh]" : "top-0"} ${live && to ? "-bottom-[55svh]" : "bottom-0"}`}
    >
      <div
        className={`sticky bottom-0 w-full bg-cream px-5 pb-[max(1rem,env(safe-area-inset-bottom))] pt-3.5 text-ink transition-opacity duration-300 focus-within:opacity-100 md:px-10 md:pb-7 md:pt-6 stage:w-auto stage:pb-10 stage:pt-9 stage:max-w-[42vw] stage:self-start stage:pl-[max(2.5rem,calc((100vw-1440px)/2+2.5rem))] short:max-w-[46vw] short:py-5 short:pr-6 ${
          live && !on ? "pointer-events-none opacity-0" : "pointer-events-auto opacity-100"
        }`}
      >
        <div className="stage:w-[30rem] stage:max-w-full">{children}</div>
      </div>
    </div>
  );
}

const title = "mt-2 font-soft text-[min(8.6vw,2.1rem)] leading-[1.1] tracking-[-0.02em] md:text-[clamp(2.5rem,3.9vw,3.75rem)] short:mt-1 short:text-[1.6rem]";
// On a phone the card is a slim strip, so the street stays in view.
const name = "font-soft text-[min(6.2vw,1.65rem)] leading-[1.15] tracking-[-0.02em] md:text-[2.1rem] stage:mt-2 stage:text-[clamp(2.5rem,3.9vw,3.75rem)] stage:leading-[1.1] short:mt-1 short:text-[1.6rem]";
const label = "font-soft text-sm text-muted md:text-base short:text-base";
const copy = "mt-4 font-soft text-[clamp(15px,4.35vw,17px)] leading-[1.6] md:mt-5 md:text-[19px] short:mt-2 short:text-[15px] short:leading-[1.45]";

export function Town() {
  const stage = useRef<HTMLDivElement>(null);
  const tag = useRef<HTMLDivElement>(null);
  const veil = useRef<HTMLDivElement>(null);
  const stops = useRef<(HTMLElement | null)[]>([]);
  const town = useRef<TownHandle | null>(null);
  const [mode, setMode] = useState<Mode>("loading");
  const [at, setAt] = useState(0);
  const [dusk, setDusk] = useState(false);
  // Which building the reader has gone into, and whether they are through the
  // door yet. The ref is what the guards read: state lags by a render.
  const [room, setRoom] = useState<number | null>(null);
  const [arrived, setArrived] = useState(false);
  const [stuck, setStuck] = useState(false);
  // Phones only: whether the description is unfolded. It folds away again at the next stop.
  const [more, setMore] = useState(false);
  const busy = useRef(false);
  const inside = useRef<number | null>(null);
  const cameFrom = useRef<HTMLElement | null>(null);

  const goTo = useCallback((stop: number) => {
    const el = stops.current[stop];
    if (!el) return;
    const r = el.getBoundingClientRect();
    scrollToY(window.scrollY + r.top + r.height / 2 - window.innerHeight / 2);
  }, []);

  const enter = useCallback(async (i: number) => {
    const t = town.current;
    if (!t || busy.current || inside.current !== null) return;
    busy.current = true;
    inside.current = i;
    cameFrom.current = document.activeElement as HTMLElement | null;
    setStuck(false);
    setRoom(i);
    lockScroll(true);
    document.documentElement.dataset.inside = "";
    // The back button, and the back gesture on a phone, should lead outside.
    window.history.pushState({ ...window.history.state, room: i }, "");
    try {
      await t.enter(i);
      setArrived(true);
    } catch {
      setStuck(true);
      inside.current = null;
      setRoom(null);
      lockScroll(false);
      delete document.documentElement.dataset.inside;
      window.history.back();
    }
    busy.current = false;
  }, []);

  const step = useCallback(async () => {
    const t = town.current;
    if (!t || busy.current || inside.current === null) return;
    busy.current = true;
    setArrived(false);
    await t.leave();
    inside.current = null;
    setRoom(null);
    lockScroll(false);
    delete document.documentElement.dataset.inside;
    busy.current = false;
    requestAnimationFrame(() => cameFrom.current?.focus({ preventScroll: true }));
  }, []);
  // Leaving always goes through history, so the entry we pushed is used up.
  const leave = useCallback(() => {
    if (!busy.current && inside.current !== null) window.history.back();
  }, []);
  useEffect(() => {
    const onPop = () => void step();
    window.addEventListener("popstate", onPop);
    return () => {
      window.removeEventListener("popstate", onPop);
      lockScroll(false);
      delete document.documentElement.dataset.inside;
    };
  }, [step]);

  // Have the room ready by the time someone reaches for the door.
  useEffect(() => {
    if (mode !== "live") return;
    const i = at >= 1 && at <= PROJECTS ? at - 1 : at === FIRST_STEP + process.steps.length - 1 ? PROJECTS : -1;
    if (i < 0) return;
    const id = setTimeout(() => town.current?.warm(i), 500);
    return () => clearTimeout(id);
  }, [at, mode]);

  // Scroll position → which stop, and how far through it.
  useEffect(() => {
    let mids: number[] = [];
    let vh = window.innerHeight;
    const measure = () => {
      vh = window.innerHeight;
      mids = stops.current.map((el) => {
        const r = el!.getBoundingClientRect();
        return r.top + window.scrollY + r.height / 2;
      });
      read();
    };
    const read = () => {
      const y = window.scrollY + vh / 2;
      let i = 0;
      while (i < mids.length - 1 && mids[i + 1] <= y) i++;
      const next = mids[i + 1] ?? mids[i] + vh;
      const f = Math.max(0, Math.min(1, (y - mids[i]) / (next - mids[i])));
      // Rest on each stop, travel in between.
      const travel = Math.max(0, Math.min(1, (f - 0.28) / 0.44));
      const last = i >= mids.length - 1;
      const stop = last ? i : i + travel;
      const nearest = Math.round(stop);
      const local = 0.5 + (nearest === i ? f : f - 1) * 0.9;
      town.current?.set({ stop, local });
      setAt(nearest);
    };
    measure();
    window.addEventListener("scroll", read, { passive: true });
    const ro = new ResizeObserver(measure);
    ro.observe(document.body);
    return () => {
      window.removeEventListener("scroll", read);
      ro.disconnect();
    };
  }, [mode]);

  useEffect(() => {
    const el = stage.current;
    if (!el) return;
    if (!hasWebGL()) {
      setMode("flat");
      return;
    }
    let gone = false;
    // Let the headline paint before three.js arrives.
    const id = window.setTimeout(() => {
      import("./gl/townScene")
        .then(({ createTown }) =>
          createTown({
            container: el,
            tag: tag.current,
            veil: veil.current,
            names,
            reduceMotion: window.matchMedia("(prefers-reduced-motion: reduce)").matches,
            onPick: (plot) => goTo(plot + 1),
            onDoor: (i) => void enter(i),
          }),
        )
        .then((t) => {
          if (gone) return t.dispose();
          town.current = t;
          setMode("live");
        })
        .catch(() => !gone && setMode("flat"));
    }, 60);
    return () => {
      gone = true;
      clearTimeout(id);
      town.current?.dispose();
      town.current = null;
    };
  }, [goTo, enter]);

  useEffect(() => town.current?.set({ dusk }), [dusk, mode]);
  useEffect(() => setMore(false), [at]);
  useEffect(() => town.current?.set({ lift: more }), [more, mode]);

  const touring = at >= 1;
  const light = dusk && mode === "live";

  return (
    <section
      id="top"
      data-dusk={light || undefined}
      className={`relative ${mode === "flat" ? "bg-deep" : "bg-[linear-gradient(#c9e2f0,#dcebf4_55%,#eaf3f8)]"}`}
      aria-label="Introduction and selected work"
    >
      {/* Pinned stage */}
      <div className="sticky top-0 z-0 -mb-[100svh] h-[100svh] overflow-hidden">
        <div
          aria-hidden
          className={`absolute inset-0 bg-[linear-gradient(#2b3763,#7a5a80_52%,#e39a76)] transition-opacity duration-1000 ${light ? "opacity-100" : "opacity-0"}`}
        />
        {mode === "flat" ? (
          <div className="absolute inset-x-0 bottom-0 top-[38svh] [mask-image:linear-gradient(transparent,#000_14%)] stage:top-[26svh]">
            <Image src="/town/hero.webp" alt="" fill priority sizes="100vw" className="object-contain object-bottom" />
          </div>
        ) : (
          <div
            ref={stage}
            aria-hidden
            className={`absolute inset-0 transition-opacity duration-500 ${mode === "live" ? "opacity-100" : "opacity-0"}`}
          />
        )}
        <div
          ref={tag}
          aria-hidden
          className="pointer-events-none absolute left-0 top-0 whitespace-nowrap bg-ink px-3 py-1.5 text-sm font-semibold text-white opacity-0 transition-opacity duration-150"
        />
        <div ref={veil} aria-hidden className="pointer-events-none invisible absolute inset-0 bg-cream opacity-0" />
      </div>

      {/* What scrolls over it */}
      <div className={`pointer-events-none relative z-10 transition-opacity duration-500 ${room !== null ? "invisible opacity-0" : ""}`}>
        {/* Hero */}
        <header
          ref={(el) => { stops.current[0] = el; }}
          className={`mx-auto h-[100svh] min-h-[600px] max-w-wide px-6 pt-24 transition-colors duration-1000 md:px-10 md:pt-[clamp(6rem,14svh,9rem)] short:min-h-0 short:pt-[4.75rem] ${light ? "text-white" : "text-ink"}`}
        >
          <div className="flex flex-col gap-6 stage:flex-row stage:items-start stage:justify-between stage:gap-8 lg:gap-12 short:flex-col short:justify-start short:gap-3">
            <h1 className="display shrink-0 stage:whitespace-nowrap text-[min(9.6vw,2.9rem)] sm:text-[clamp(3rem,min(6.3vw,11svh),6rem)] stage:text-[clamp(2.4rem,min(6.3vw,11svh),6rem)] short:text-[5.1vw]">
              <span className="block">{hero.lineOne}</span>
              <span className="block">{hero.lineTwo}</span>
            </h1>
            <div className="pointer-events-auto max-w-[25rem] stage:pt-2 short:max-w-[42vw] short:pt-0">
              <p className="text-[clamp(15px,4.35vw,17px)] leading-[1.55] md:text-lg short:text-[15px] short:leading-[1.45]">{hero.subtitle}</p>
              <div className="mt-6 flex flex-wrap items-center gap-3 short:mt-4">
                <a href={whatsappUrl} target="_blank" rel="noopener noreferrer" className="btn btn-red">
                  Start a project
                </a>
                <a href="#work" className="btn btn-white">
                  Walk the town
                </a>
              </div>
            </div>
          </div>
        </header>

        {/* Work */}
        <div id="work">
          <div className="flex min-h-[64svh] items-end">
            <div className="pointer-events-auto w-full bg-signal-deep px-6 py-7 text-white md:px-10 md:py-9 stage:w-auto stage:max-w-[42vw] stage:pl-[max(2.5rem,calc((100vw-1440px)/2+2.5rem))] short:max-w-[46vw] short:py-5">
              <h2 className={title}>{work.label}</h2>
              <p className={`${copy} stage:w-[30rem] stage:max-w-full`}>{work.intro}</p>
              <button
                type="button"
                onClick={() => {
                  const el = document.getElementById("services");
                  if (el) scrollToY(el.getBoundingClientRect().top + window.scrollY);
                }}
                className="mt-5 py-2 text-[15px] font-semibold underline decoration-white/50 underline-offset-[6px] transition-colors hover:decoration-white"
              >
                Skip the tour
              </button>
            </div>
          </div>

          {work.items.map((item, i) => (
            <article
              key={item.title}
              ref={(el) => { stops.current[i + 1] = el; }}
              className="relative h-[110svh] stage:h-[124svh]"
            >
              <Corner on={at === i + 1} live={mode === "live"} from={i > 0} to={i < PROJECTS - 1}>
                {mode === "flat" && (
                  <Image src={item.image} alt={item.imageAlt} width={720} height={450} className="mb-6 w-full" />
                )}
                <div className="relative flex items-center justify-between gap-3">
                  <div>
                    <p className={label}>{item.category}</p>
                    <h3 className={name}>{item.title}</h3>
                  </div>
                  {mode === "live" && <FoldButton open={more} label={`About ${item.title}`} onClick={() => setMore(!more)} />}
                </div>
                <Fold open={more || mode !== "live"}>
                  <p className={`${copy} pb-1`}>{item.body}</p>
                </Fold>
                <div className="mt-3 flex flex-wrap items-center gap-x-6 gap-y-2 stage:mt-8 short:mt-3">
                  {mode === "live" && (
                    <button type="button" onClick={() => void enter(i)} className="btn btn-red">
                      Step inside
                    </button>
                  )}
                  {item.action.href ? (
                    <a
                      href={item.action.href}
                      target="_blank"
                      rel="noopener noreferrer"
                      className={mode === "live" ? "group inline-flex min-h-[48px] items-center gap-2 text-base font-semibold underline decoration-ink/25 underline-offset-[6px] transition-colors hover:decoration-ink" : "btn btn-ink group"}
                    >
                      Visit the live site
                      <ArrowIcon className="h-4 w-4 transition-transform duration-300 group-hover:-translate-y-0.5 group-hover:translate-x-0.5" />
                    </a>
                  ) : (
                    <p className="text-[15px] font-semibold text-muted">{item.action.label}</p>
                  )}
                </div>
                {stuck && at === i + 1 && (
                  <p role="status" className="mt-3 text-[15px] text-signal-hi">The door is stuck. Check your connection and try again.</p>
                )}
              </Corner>
            </article>
          ))}
        </div>

        {/* Process: the eleventh plot */}
        <div id="process">
          <div className="flex min-h-[64svh] items-end">
            <div className="pointer-events-auto w-full bg-signal-deep px-6 py-7 text-white md:px-10 md:py-9 stage:w-auto stage:max-w-[42vw] stage:pl-[max(2.5rem,calc((100vw-1440px)/2+2.5rem))] short:max-w-[46vw] short:py-5">
              <h2 className={title}>{process.label}</h2>
              <p className={`${copy} stage:w-[30rem] stage:max-w-full`}>{process.intro}</p>
            </div>
          </div>
          <ol>
            {process.steps.map((step, i) => (
              <li
                key={step.title}
                ref={(el) => { stops.current[FIRST_STEP + i] = el; }}
                className="relative h-[110svh] stage:h-[112svh]"
              >
                <Corner on={at === FIRST_STEP + i} live={mode === "live"} from={i > 0} to={i < process.steps.length - 1}>
                  <div className="relative flex items-center justify-between gap-3">
                    <div>
                      <p className={label}>
                        Step {i + 1} of {process.steps.length}
                      </p>
                      <h3 className={name}>{step.title}</h3>
                    </div>
                    {mode === "live" && <FoldButton open={more} label={`About this step: ${step.title}`} onClick={() => setMore(!more)} />}
                  </div>
                  <Fold open={more || mode !== "live"}>
                    <p className={`${copy} pb-1`}>{step.body}</p>
                  </Fold>
                  <p className="mt-2 text-[15px] font-semibold md:text-base stage:mt-5 short:mt-3 short:text-[15px]">
                    You get: <span className="font-normal">{step.gets}</span>
                  </p>
                  {i === process.steps.length - 1 && (
                    <div className="mt-3 flex flex-wrap items-center gap-x-6 gap-y-2 stage:mt-6 short:mt-3">
                      <a href={whatsappUrl} target="_blank" rel="noopener noreferrer" className="btn btn-red group">
                        Build on this plot
                        <ArrowRightIcon className="h-4 w-4 transition-transform duration-300 group-hover:translate-x-0.5" />
                      </a>
                      {mode === "live" && (
                        <button
                          type="button"
                          onClick={() => void enter(PROJECTS)}
                          className="min-h-[48px] text-base font-semibold underline decoration-ink/25 underline-offset-[6px] transition-colors hover:decoration-ink"
                        >
                          Step inside
                        </button>
                      )}
                    </div>
                  )}
                </Corner>
              </li>
            ))}
          </ol>
        </div>
      </div>

      {/* Controls. Pinned above the copy, out of its way. */}
      {mode === "live" && room === null && (
        <div className="pointer-events-none absolute inset-0 z-20">
          <div className="sticky top-0 h-[100svh]">
            <button
              type="button"
              onClick={() => setDusk((d) => !d)}
              aria-pressed={dusk}
              className={`btn btn-white !hidden stage:!inline-flex short:!hidden pointer-events-auto absolute bottom-8 ${touring ? "right-[13rem]" : "right-10"}`}
            >
              {dusk ? "Back to daylight" : "See it at dusk"}
            </button>
            <Plan at={at} goTo={goTo} show={touring} />
          </div>
        </div>
      )}
      {room !== null && (
        <Inside
          key={room}
          room={room}
          open={arrived}
          title={room < PROJECTS ? work.items[room].title : "Your business"}
          href={room < PROJECTS ? work.items[room].action.href : whatsappUrl}
          place={rooms[room].place}
          notes={rooms[room].notes}
          town={town}
          onLeave={leave}
        />
      )}
    </section>
  );
}

/** The town in plan: where you are on the ring, and a way to jump. */
function Plan({ at, goTo, show }: { at: number; goTo(stop: number): void; show: boolean }) {
  const plot = Math.min(at, FIRST_STEP);
  return (
    <nav
      aria-label="Projects"
      className={`absolute bottom-8 right-10 h-[148px] w-[148px] rounded-full bg-white shadow-[0_18px_40px_-20px_rgba(20,50,70,0.5)] transition-[opacity,visibility] duration-300 hidden stage:block short:hidden ${
        show ? "pointer-events-auto visible opacity-100" : "invisible opacity-0"
      }`}
    >
      <p aria-hidden className="absolute inset-0 m-auto flex h-14 w-[4.75rem] items-center justify-center text-center text-[13px] font-semibold leading-tight">
        {plot > PROJECTS ? "Your plot" : `${Math.max(1, plot)} of ${PROJECTS}`}
      </p>
      {names.map((name, i) => {
        const a = (i / names.length) * Math.PI * 2;
        const on = i === plot - 1;
        return (
          <button
            key={name}
            type="button"
            title={i < PROJECTS ? name : "How it's built"}
            aria-label={i < PROJECTS ? `Go to ${name}` : "Go to how it's built"}
            aria-current={on ? "true" : undefined}
            onClick={() => goTo(i + 1)}
            className="group absolute left-1/2 top-1/2 flex h-7 w-7 items-center justify-center"
            style={{ transform: `translate(-50%, -50%) translate(${Math.sin(a) * 57}px, ${Math.cos(a) * 57}px)` }}
          >
            <span
              className={`block transition-[background-color,transform] duration-300 ${
                on ? "h-4 w-4 bg-signal" : "h-2.5 w-2.5 bg-line-hi group-hover:scale-125 group-hover:bg-ink"
              } ${i === PROJECTS && !on ? "border-2 border-signal bg-transparent" : ""}`}
            />
          </button>
        );
      })}
    </nav>
  );
}
