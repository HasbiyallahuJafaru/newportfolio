import Image from "next/image";
import { testimonials } from "@/lib/content";

// Each quote stands beside the building it is about.
const shots = ["/town/client-0.webp", "/town/client-1.webp", "/town/client-2.webp"];

export function Testimonials() {
  const [lead, ...rest] = testimonials.items;
  return (
    <section id="clients" className="scroll-mt-20 bg-white py-24 md:py-36">
      <div className="mx-auto max-w-wide px-6 md:px-10">
        <h2 className="display text-[clamp(2.2rem,5.4vw,4.75rem)]">{testimonials.label}</h2>

        <figure className="mt-14 grid items-center gap-8 md:mt-20 md:grid-cols-12 md:gap-14">
          <div className="relative aspect-[5/4] md:col-span-5">
            <Image src={shots[0]} alt="" fill sizes="(max-width: 768px) 100vw, 40vw" className="object-cover" />
          </div>
          <div className="md:col-span-7">
            <blockquote className="text-[clamp(1.45rem,2.6vw,2.35rem)] font-medium leading-[1.28] tracking-[-0.015em]">
              &ldquo;{lead.quote}&rdquo;
            </blockquote>
            <figcaption className="mt-7 text-base text-muted">
              <span className="font-semibold text-ink">{lead.author}</span>, {lead.org}
            </figcaption>
          </div>
        </figure>

        <div className="mt-16 grid gap-12 md:mt-24 md:grid-cols-2 md:gap-14">
          {rest.map((t, i) => (
            <figure key={t.org} className="grid grid-cols-[104px_1fr] items-start gap-5 md:grid-cols-[190px_1fr] md:gap-8">
              <div className="relative aspect-square md:aspect-[4/5]">
                <Image src={shots[i + 1]} alt="" fill sizes="190px" className="object-cover" />
              </div>
              <div>
                <blockquote className="text-lg leading-[1.5] md:text-xl">&ldquo;{t.quote}&rdquo;</blockquote>
                <figcaption className="mt-5 text-base text-muted">
                  <span className="font-semibold text-ink">{t.author}</span>, {t.org}
                </figcaption>
              </div>
            </figure>
          ))}
        </div>
      </div>
    </section>
  );
}
