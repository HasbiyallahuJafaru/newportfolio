"use client";

import { useEffect } from "react";
import Lenis from "lenis";
import { subscribe } from "@/lib/ticker";

/** Glide to a page offset from code. Falls back to the browser's own scroll
 *  when Lenis isn't running (reduced motion). */
export function scrollToY(y: number) {
  const e = new CustomEvent("site:scroll", { detail: y, cancelable: true });
  if (window.dispatchEvent(e)) window.scrollTo({ top: y });
}

/** Hold the page still while something full-screen is open. */
export function lockScroll(on: boolean) {
  window.dispatchEvent(new CustomEvent("site:lock", { detail: on }));
  document.documentElement.style.overflow = on ? "hidden" : "";
}

// Inertial scrolling for wheel and trackpad. Touch keeps native scrolling:
// phones already have momentum, and hijacking it makes the page feel wrong.
// Under prefers-reduced-motion nothing is installed at all.
export function SmoothScroll() {
  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) return;

    const lenis = new Lenis({
      duration: 1.15,
      easing: (t) => 1 - Math.pow(1 - t, 4),
      smoothWheel: true,
      autoRaf: false,
    });

    const off = subscribe((time) => {
      lenis.raf(time);
    }, 0);

    // Same-page anchors go through Lenis so they glide instead of jump. This
    // runs in the capture phase, ahead of Next's <Link> handler, which then
    // sees defaultPrevented and leaves the navigation alone.
    const onClick = (e: MouseEvent) => {
      if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey) return;
      const a = (e.target as HTMLElement | null)?.closest?.("a");
      if (!a) return;
      const href = a.getAttribute("href") ?? "";
      const hash = href.startsWith("#") ? href : href.startsWith("/#") && location.pathname === "/" ? href.slice(1) : null;
      if (!hash) return;
      const target = hash === "#top" ? 0 : document.querySelector<HTMLElement>(hash);
      if (target === null) return;
      e.preventDefault();
      lenis.scrollTo(target, { offset: target === 0 ? 0 : 0, duration: 1.4 });
      history.replaceState(null, "", hash);
    };
    document.addEventListener("click", onClick, true);
    const onScrollTo = (e: Event) => {
      e.preventDefault();
      lenis.scrollTo((e as CustomEvent<number>).detail, { duration: 1.6 });
    };
    window.addEventListener("site:scroll", onScrollTo);
    const onLock = (e: Event) => ((e as CustomEvent<boolean>).detail ? lenis.stop() : lenis.start());
    window.addEventListener("site:lock", onLock);

    return () => {
      document.removeEventListener("click", onClick, true);
      window.removeEventListener("site:scroll", onScrollTo);
      window.removeEventListener("site:lock", onLock);
      off();
      lenis.destroy();
    };
  }, []);

  return null;
}
