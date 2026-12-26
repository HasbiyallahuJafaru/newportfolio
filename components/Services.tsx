import Image from "next/image";
import Link from "next/link";
import { services } from "@/lib/content";
import { ArrowRightIcon } from "./icons";

// Three shopfronts from the same town, rendered in Cycles. Each service is a
// full panel in its own colour that pins and lets the next slide over it.
const looks = [
  { image: "/town/service-web.webp", alt: "Model of a red and white shop with a website on its front", cls: "bg-signal-deep text-white", btn: "btn-white" },
  { image: "/town/service-booking.webp", alt: "Model of a hotel with its booking website over the entrance", cls: "bg-keke text-ink", btn: "btn-ink" },
  { image: "/town/service-bot.webp", alt: "Model of a blue kiosk with a Telegram sales chat on its front", cls: "bg-telegram text-white", btn: "btn-white" },
];

export function Services() {
  return (
    <section id="services" className="scroll-mt-20 bg-page pt-24 md:pt-36">
      <div className="mx-auto max-w-wide px-6 md:px-10">
        <h2 className="display max-w-[17ch] text-[clamp(2.2rem,5.4vw,4.75rem)]">{services.intro}</h2>
      </div>

      <div className="mt-14 md:mt-20">
        {services.items.map((item, i) => (
          <article
            key={item.title}
            className={`grid overflow-hidden stage:sticky stage:top-0 stage:min-h-[min(100svh,860px)] stage:grid-cols-2 short:static ${looks[i].cls}`}
          >
            <div className={`relative aspect-[4/3] stage:aspect-auto ${i === 1 ? "stage:order-2" : ""}`}>
              <Image src={looks[i].image} alt={looks[i].alt} fill sizes="(min-width: 640px) and (min-aspect-ratio: 1/1) 50vw, 100vw" className="object-cover" />
            </div>
            <div className="flex flex-col justify-center px-6 py-12 md:px-[clamp(2.5rem,5vw,5.5rem)] md:py-20">
              <h3 className="display text-[clamp(2.1rem,4.2vw,3.9rem)]">{item.title}</h3>
              <p className="mt-6 max-w-[46ch] text-lg leading-[1.55]">{item.body}</p>
              <p className="mt-6 text-base font-semibold">{item.tags.join(", ")}</p>
              <Link href={item.href} className={`btn ${looks[i].btn} group mt-9 self-start`}>
                {item.cta}
                <ArrowRightIcon className="h-4 w-4 transition-transform duration-300 group-hover:translate-x-0.5" />
              </Link>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
