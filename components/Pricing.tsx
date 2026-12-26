import Link from "next/link";
import { pricing, whatsappUrl } from "@/lib/content";
import { CheckIcon } from "./icons";

export function Pricing() {
  return (
    <section id="pricing" className="scroll-mt-20 bg-deep py-24 md:py-36">
      <div className="mx-auto grid max-w-wide gap-14 px-6 md:grid-cols-12 md:gap-12 md:px-10">
        <div className="md:col-span-7">
          <h2 className="display text-[clamp(2.2rem,5.4vw,4.75rem)]">{pricing.headline.join(" ")}</h2>
          <p className="mt-6 max-w-[44ch] text-lg leading-[1.55] text-muted">{pricing.intro}</p>

          <p className="mt-12 text-lg font-semibold md:mt-20">{pricing.forText}, from</p>
          <p className="display mt-1 text-[clamp(6rem,17vw,15rem)] leading-[0.86] tracking-[-0.055em] text-signal-deep">
            {pricing.startingAt}
          </p>
          <p className="mt-5 text-base text-muted">
            US dollars. {pricing.footnote}{" "}
            <Link href="/website-design-price-nigeria" className="link text-ink">
              Read the full price guide for Nigeria
            </Link>
          </p>
        </div>

        <div className="self-end bg-white p-7 md:col-span-5 md:p-10">
          <h3 className="text-xl font-semibold">Every project includes</h3>
          <ul className="mt-6">
            {pricing.includes.map((item) => (
              <li key={item} className="flex items-start gap-4 border-t border-line py-4 text-[17px] leading-[1.45]">
                <CheckIcon className="mt-0.5 h-5 w-5 shrink-0 text-signal-hi" />
                {item}
              </li>
            ))}
          </ul>
          <a href={whatsappUrl} target="_blank" rel="noopener noreferrer" className="btn btn-red mt-6 w-full">
            {pricing.cta}
          </a>
        </div>
      </div>
    </section>
  );
}
