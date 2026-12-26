"use client";

import { useEffect, useRef } from "react";
import { animate, useInView, useReducedMotion } from "framer-motion";

/** Height-independent in-view trigger. A percentage threshold never fires for
 *  blocks taller than the viewport, which would leave them stuck invisible on
 *  a phone. */
export const VIEWPORT = {
  once: true,
  amount: "some",
  margin: "0px 0px -80px 0px",
} as const;

// CountUp: a stat counts up from zero the first time it is seen. The server
// renders the final value, so crawlers and no-JS readers get the real number.
export function CountUp({ value, className }: { value: string; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const reduce = useReducedMotion();
  const inView = useInView(ref, { once: true, margin: "0px 0px -60px 0px" });
  const match = value.match(/^(\d+)(.*)$/);

  useEffect(() => {
    if (!inView || reduce || !match || !ref.current) return;
    const el = ref.current;
    const controls = animate(0, Number(match[1]), {
      duration: 1.4,
      ease: [0.22, 1, 0.36, 1],
      onUpdate: (v) => {
        el.textContent = `${Math.round(v)}${match[2]}`;
      },
    });
    return () => controls.stop();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [inView, reduce]);

  return (
    <span ref={ref} className={`tabular-nums ${className ?? ""}`}>
      {value}
    </span>
  );
}
