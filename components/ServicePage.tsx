"use client";

import Image from "next/image";
import Link from "next/link";
import { whatsappUrl, profile } from "@/lib/content";
import type { ServicePage as ServicePageData } from "@/lib/servicePages";
import { Nav } from "./Nav";
import { Footer } from "./Footer";
import { Reveal, RevealGroup, RevealItem } from "./Reveal";
import { ArrowIcon } from "./icons";

// The same Cycles renders the homepage uses for each service.
const renders: Record<string, string> = {
  "web-design-kaduna": "/town/service-web.webp",
  "booking-system-development": "/town/service-booking.webp",
  "telegram-bot-development": "/town/service-bot.webp",
};

export function ServicePage({ page }: { page: ServicePageData }) {
  return (
    <>
      
      <Nav />

      <main id="top" className="relative z-[2]">
        {/* ── Hero ───────────────────────────────────────────── */}
        <section className="mx-auto grid max-w-wide items-center gap-12 px-6 pb-20 pt-28 md:grid-cols-12 md:px-10 md:pb-28 md:pt-36">
          <div className="md:col-span-7">
            <h1 className="display text-[clamp(2.4rem,5.2vw,4.9rem)]">
              <span className="block">{page.h1.lineOne}</span>
              <span className="block">{page.h1.lineTwo}</span>
            </h1>

            <p className="mt-8 max-w-2xl text-lg font-normal leading-relaxed text-muted md:text-xl">
              {page.intro}
            </p>

            <div className="mt-11 flex flex-col items-start gap-5 sm:flex-row sm:items-center">
              <a
                href={whatsappUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="group inline-flex items-center gap-2.5 rounded-full bg-signal-deep px-8 py-4 text-base font-semibold text-white transition-colors duration-300 hover:bg-signal active:translate-y-px focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal-hi focus-visible:ring-offset-2 focus-visible:ring-offset-page"
              >
                Start a project
                <ArrowIcon className="h-4 w-4 transition-transform duration-300 group-hover:translate-x-1 group-hover:-translate-y-1" />
              </a>
              <p className="text-sm font-normal text-faint">
                From{" "}
                <span className="font-semibold text-ink">{page.priceFrom}</span>. Reply within a few hours
              </p>
            </div>
          </div>
          {renders[page.slug] && (
            <div className="relative aspect-[7/6] md:col-span-5">
              <Image src={renders[page.slug]} alt="" fill priority sizes="(max-width: 768px) 100vw, 40vw" className="object-cover" />
            </div>
          )}
        </section>

        {/* ── What gets built ────────────────────────────────── */}
        <section className="relative overflow-hidden border-y border-line bg-deep py-24 md:py-32">
          <div className="relative mx-auto max-w-wide px-6 md:px-10">
            <Reveal>
              <h2 className="display max-w-3xl text-[clamp(1.9rem,4.8vw,3.4rem)] text-ink">
                Everything below is part of the build, not an upsell.
              </h2>
            </Reveal>

            <RevealGroup className="mt-14 grid gap-5 md:grid-cols-2 lg:grid-cols-3">
              {page.capabilities.map((c) => (
                <RevealItem key={c.title} className="h-full">
                  <article className="group flex h-full flex-col border border-line bg-surface p-7 transition-colors duration-500 hover:border-signal">
                    <h3 className="text-lg font-medium tracking-tight text-ink">
                      {c.title}
                    </h3>
                    <p className="mt-3 text-base font-normal leading-relaxed text-muted">
                      {c.body}
                    </p>
                  </article>
                </RevealItem>
              ))}
            </RevealGroup>
          </div>
        </section>

        {/* ── Proof ──────────────────────────────────────────── */}
        <section className="mx-auto max-w-wide px-6 py-24 md:px-10 md:py-32">
          <Reveal>
            <h2 className="display text-[clamp(1.9rem,4vw,3.2rem)]">Built and live</h2>
          </Reveal>

          <Reveal delay={0.05} className="mt-10">
            <div className="overflow-hidden  border border-line bg-surface md:grid md:grid-cols-2">
              <div className="relative aspect-[16/11] md:aspect-auto">
                <Image
                  src={page.proof.image}
                  alt={page.proof.imageAlt}
                  fill
                  sizes="(max-width: 768px) 100vw, 50vw"
                  className="object-cover"
                />
              </div>
              <div className="flex flex-col justify-center gap-5 p-8 md:p-12">
                <h3 className="text-2xl font-medium tracking-tight text-ink md:text-3xl">
                  {page.proof.project}
                </h3>
                <p className="text-base font-normal leading-relaxed text-muted">
                  {page.proof.body}
                </p>
                {page.proof.href && (
                  <a
                    href={page.proof.href}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="group inline-flex items-center gap-2 self-start text-sm font-medium text-ink"
                  >
                    Visit the live site
                    <ArrowIcon className="h-4 w-4 text-signal transition-transform duration-300 group-hover:translate-x-1 group-hover:-translate-y-1" />
                  </a>
                )}
              </div>
            </div>
          </Reveal>
        </section>

        {/* ── Who it's for ───────────────────────────────────── */}
        <section className="border-y border-line bg-deep py-24 md:py-32">
          <div className="mx-auto max-w-wide px-6 md:px-10">
            <Reveal>
              <h2 className="display max-w-3xl text-[clamp(1.9rem,4.8vw,3.4rem)] text-ink">
                If one of these is you, we should talk.
              </h2>
            </Reveal>

            <RevealGroup className="mt-12 grid gap-px overflow-hidden  border border-line bg-line sm:grid-cols-2">
              {page.useCases.map((u) => (
                <RevealItem key={u} y={0}>
                  <div className="flex h-full items-start gap-4 bg-page px-7 py-6">
                    <span
                      aria-hidden
                      className="mt-[0.65em] h-0.5 w-3 shrink-0 bg-signal"
                    />
                    <p className="text-base font-normal leading-relaxed text-muted">
                      {u}
                    </p>
                  </div>
                </RevealItem>
              ))}
            </RevealGroup>
          </div>
        </section>

        {/* ── Questions ──────────────────────────────────────── */}
        <section className="mx-auto max-w-wide px-6 py-24 md:px-10 md:py-32">
          <Reveal>
            <h2 className="display text-[clamp(1.9rem,4vw,3.2rem)]">Questions</h2>
          </Reveal>

          <RevealGroup className="mt-12 flex flex-col gap-px overflow-hidden  border border-line bg-line">
            {page.faq.map((f) => (
              <RevealItem key={f.q} y={0}>
                <div className="bg-page px-7 py-8 md:px-10">
                  <h3 className="text-lg font-medium tracking-tight text-ink md:text-xl">
                    {f.q}
                  </h3>
                  <p className="mt-4 max-w-3xl text-base font-normal leading-relaxed text-muted">
                    {f.a}
                  </p>
                </div>
              </RevealItem>
            ))}
          </RevealGroup>

          <Reveal delay={0.05}>
            <p className="mt-10 text-sm font-normal text-faint">
              {page.priceNote}
            </p>
          </Reveal>
        </section>

        {/* ── Close ──────────────────────────────────────────── */}
        <section className="relative overflow-hidden border-t border-line bg-deep px-6 py-24 md:px-10 md:py-32">
          <div className="relative mx-auto max-w-wide">
            <Reveal>
              <h2 className="display max-w-3xl text-[clamp(2.2rem,6vw,4.6rem)] text-ink">
                Tell me what you&rsquo;re trying to build.
              </h2>
              <p className="mt-6 max-w-xl text-lg font-normal leading-relaxed text-muted">
                A message with roughly what you need is enough to start. You get
                a straight answer on scope, price and timeline, including when
                the honest answer is that you don&rsquo;t need me.
              </p>
              <div className="mt-10 flex flex-wrap items-center gap-4">
                <a
                  href={whatsappUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="group inline-flex items-center gap-2.5 rounded-full bg-signal-deep px-8 py-4 text-base font-semibold text-white transition-colors duration-300 hover:bg-signal active:translate-y-px focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-signal-hi focus-visible:ring-offset-2 focus-visible:ring-offset-page"
                >
                  Start a project
                  <ArrowIcon className="h-4 w-4 transition-transform duration-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
                </a>
                <a
                  href={`mailto:${profile.email}`}
                  className="rounded-full border border-line-hi px-7 py-4 text-[13px] font-medium text-muted transition-colors hover:border-ink hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ink/60"
                >
                  {profile.email}
                </a>
              </div>

              <p className="mt-14 text-sm font-normal text-faint">
                <Link
                  href="/"
                  className="text-muted underline decoration-line underline-offset-4 transition-colors hover:text-ink hover:decoration-signal"
                >
                  See the rest of the work
                </Link>
              </p>
            </Reveal>
          </div>
        </section>
      </main>

      <Footer />
    </>
  );
}
