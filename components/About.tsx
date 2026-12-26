import Image from "next/image";
import { about, profile } from "@/lib/content";
import { CountUp } from "./motion";

export function About() {
  return (
    <section id="about" className="scroll-mt-20 bg-white py-24 md:py-36">
      <div className="mx-auto grid max-w-wide gap-12 px-6 md:grid-cols-12 md:gap-14 md:px-10">
        <figure className="md:col-span-4">
          <Image
            src="/Hasbiyallahu.png"
            alt={`${profile.name}, ${profile.role} in Kaduna, Nigeria`}
            width={398}
            height={512}
            sizes="(max-width: 768px) 90vw, 398px"
            className="aspect-[4/4.6] w-full max-w-[398px] object-cover object-top"
          />
          <figcaption className="mt-4 text-base text-muted">
            <span className="font-semibold text-ink">{profile.name}</span>, {profile.role}
          </figcaption>
        </figure>

        <div className="md:col-span-8">
          <h2 className="display max-w-[14ch] text-[clamp(2.2rem,5.4vw,4.75rem)]">{about.headline.join(" ")}</h2>
          <div className="mt-8 flex max-w-[62ch] flex-col gap-5 text-lg leading-[1.6] text-muted">
            {about.paragraphs.map((p) => (
              <p key={p}>{p}</p>
            ))}
          </div>
          <dl className="mt-12 flex flex-wrap gap-x-14 gap-y-6">
            {about.stats.map((stat) => (
              <div key={stat.label} className="flex flex-col-reverse">
                <dt className="mt-1 text-base text-muted">{stat.label}</dt>
                <dd className="display text-4xl">
                  <CountUp value={stat.value} />
                </dd>
              </div>
            ))}
          </dl>
        </div>
      </div>
    </section>
  );
}
