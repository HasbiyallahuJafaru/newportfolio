import type { ReactNode } from "react";

// Text that a phone keeps folded, so the town behind it stays in view. On
// anything wide enough to put the card beside the building it is always open.

export function Fold({ open, children }: { open: boolean; children: ReactNode }) {
  return (
    <div className={`grid transition-[grid-template-rows] duration-300 ease-out stage:grid-rows-[1fr] short:grid-rows-[1fr] ${open ? "grid-rows-[1fr]" : "grid-rows-[0fr]"}`}>
      <div className={`min-h-0 overflow-hidden transition-[visibility] duration-300 stage:visible short:visible ${open ? "visible" : "invisible"}`}>{children}</div>
    </div>
  );
}

/** Sits in a `relative` title row; the whole row is the tap target. */
export function FoldButton({ open, label, onClick }: { open: boolean; label: string; onClick(): void }) {
  return (
    <button
      type="button"
      aria-expanded={open}
      aria-label={label}
      onClick={onClick}
      className="flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-ink/[0.07] transition-colors after:absolute after:inset-0 active:bg-ink/15 stage:hidden short:hidden"
    >
      <svg viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden className={`h-5 w-5 transition-transform duration-300 ${open ? "rotate-180" : ""}`}>
        <path d="m4.5 12.5 5.5-5.5 5.5 5.5" />
      </svg>
    </button>
  );
}
