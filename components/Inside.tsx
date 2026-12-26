"use client";

import { useEffect, useRef, useState, type RefObject } from "react";
import { type Note } from "@/lib/content";
import type { Town } from "./gl/townScene";
import { ArrowIcon, ArrowRightIcon } from "./icons";

const SCROLLS = new Set([0, 1, 3, 8, 9]); // rooms whose website is long enough to scroll

type Props = {
  room: number;
  open: boolean;
  title: string;
  href: string | null;
  place: string;
  notes: Note[];
  town: RefObject<Town | null>;
  onLeave(): void;
};

/** What sits over the 3D room: the way out, three markers, and one panel. */
export function Inside({ room, open, title, href, place, notes, town, onLeave }: Props) {
  const box = useRef<HTMLDivElement>(null);
  const out = useRef<HTMLButtonElement>(null);
  const pins = useRef<(HTMLDivElement | null)[]>([]);
  const [on, setOn] = useState(-1);
  const choose = (i: number) => {
    if (i === on) return setOn(-1);
    setOn(i);
    town.current?.face(notes[i].at);
  };

  useEffect(() => {
    if (!open) return;
    town.current?.pin(notes.map((n) => n.at), pins.current);
    out.current?.focus({ preventScroll: true });
  }, [open, notes, town]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onLeave();
      if (e.key !== "Tab" || !box.current) return;
      // Keep the focus in the room: the page behind is out of sight.
      const f = [...box.current.querySelectorAll<HTMLElement>("button, a[href]")].filter((n) => n.tabIndex >= 0);
      const i = f.indexOf(document.activeElement as HTMLElement);
      const next = e.shiftKey ? (i <= 0 ? f.length - 1 : i - 1) : i === f.length - 1 ? 0 : i + 1;
      e.preventDefault();
      f[next]?.focus();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onLeave]);

  return (
    <div
      ref={box}
      role="dialog"
      aria-modal="true"
      aria-label={`Inside ${title}`}
      className={`pointer-events-none fixed inset-0 z-40 transition-opacity duration-500 ${open ? "opacity-100" : "invisible opacity-0"}`}
    >
      {notes.map((n, i) => (
        <div key={n.title} ref={(el) => { pins.current[i] = el; }} className="invisible absolute left-0 top-0">
          {/* The panel lists the same three, so keyboards go there instead. */}
          <button
            type="button"
            tabIndex={-1}
            aria-hidden
            title={n.title}
            onClick={() => choose(i)}
            className="group pointer-events-auto absolute -left-6 -top-6 flex h-12 w-12 items-center justify-center"
          >
            <span className={`absolute h-7 w-7 rounded-full bg-white/60 ${on === i ? "" : "marker"}`} />
            <span
              className={`relative flex items-center justify-center rounded-full border-[3px] border-white text-[13px] font-bold tabular-nums text-white shadow-[0_4px_14px_rgba(20,36,46,0.4)] transition-[width,height,background-color] duration-300 ${
                on === i ? "h-9 w-9 bg-signal-deep" : "h-7 w-7 bg-ink group-hover:bg-signal-deep"
              }`}
            >
              {i + 1}
            </span>
          </button>
        </div>
      ))}

      <button ref={out} type="button" onClick={onLeave} className="btn btn-white pointer-events-auto absolute left-4 top-4 md:left-10 md:top-6">
        <ArrowRightIcon className="hidden h-4 w-4 rotate-180 sm:block" />
        Back outside
      </button>
      {href && (
        <a href={href} target="_blank" rel="noopener noreferrer" className="btn btn-red group pointer-events-auto absolute right-4 top-4 md:right-10 md:top-6">
          {room === 10 ? "Start a project" : "Visit the live site"}
          <ArrowIcon className="hidden h-4 w-4 sm:block" />
        </a>
      )}

      <div className="pointer-events-auto absolute bottom-0 left-0 w-full bg-cream px-6 pb-[max(1.25rem,env(safe-area-inset-bottom))] pt-5 text-ink md:px-10 md:pb-8 md:pt-7 stage:w-auto stage:max-w-[42vw] short:py-3">
        <div className="stage:w-[24rem] stage:max-w-full">
          <p className="font-soft text-base text-muted short:hidden">{place}</p>
          <h2 className="mt-1 font-soft text-[1.6rem] leading-[1.1] tracking-[-0.02em] md:text-[2.1rem] short:mt-0 short:text-[1.35rem]">{title}</h2>
          <ol className="mt-3 md:mt-5 short:mt-1">
            {notes.map((n, i) => (
              <li key={n.title} className="border-t border-ink/10">
                <button
                  type="button"
                  aria-expanded={on === i}
                  onClick={() => choose(i)}
                  className="flex min-h-[44px] w-full items-center gap-3 text-left font-soft text-[17px] short:min-h-[36px] short:text-[15px]"
                >
                  <span className={`w-4 text-sm font-semibold tabular-nums ${on === i ? "text-signal-hi" : "text-muted"}`}>{i + 1}</span>
                  {n.title}
                </button>
                <div className={`grid transition-[grid-template-rows] duration-300 ease-out ${on === i ? "grid-rows-[1fr]" : "grid-rows-[0fr]"}`}>
                  <p className={`overflow-hidden pl-7 font-soft text-base leading-[1.5] text-muted short:text-sm ${on === i ? "" : "invisible"}`}>
                    <span className="block pb-3">{n.body}</span>
                  </p>
                </div>
              </li>
            ))}
          </ol>
          <p className="border-t border-ink/10 pt-3 text-sm text-muted short:hidden">
            Drag to look round.
            {SCROLLS.has(room) && (
              <>
                <span className="sm:hidden"> Swipe up to scroll the site.</span>
                <span className="hidden sm:inline"> Scroll to move the website on the wall.</span>
              </>
            )}
          </p>
        </div>
      </div>
    </div>
  );
}
