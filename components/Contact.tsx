"use client";

import Image from "next/image";
import { useEffect, useState } from "react";
import { contact, profile, whatsappUrl } from "@/lib/content";
import { WhatsAppIcon, MailIcon, PhoneIcon, CopyIcon, CheckIcon } from "./icons";

// Clients are in Nigeria and in North America, so "when will he see this" is
// a real question. The local time answers it. Rendered after mount only, so
// the server and client never disagree about the minute.
function useKadunaTime() {
  const [time, setTime] = useState<string | null>(null);
  useEffect(() => {
    const fmt = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Africa/Lagos",
      hour: "2-digit",
      minute: "2-digit",
    });
    const tick = () => setTime(fmt.format(new Date()));
    tick();
    const id = window.setInterval(tick, 30_000);
    return () => clearInterval(id);
  }, []);
  return time;
}

function CopyEmail() {
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    if (!copied) return;
    const t = window.setTimeout(() => setCopied(false), 2000);
    return () => clearTimeout(t);
  }, [copied]);

  return (
    <button
      type="button"
      onClick={() => {
        navigator.clipboard?.writeText(profile.email).then(() => setCopied(true), () => {});
      }}
      className="relative z-10 flex h-11 shrink-0 items-center gap-2 rounded-full bg-white px-4 text-[15px] font-semibold transition-colors duration-200 hover:bg-ink hover:text-white"
      aria-label={copied ? "Email address copied" : "Copy email address"}
    >
      {copied ? <CheckIcon className="h-3.5 w-3.5" /> : <CopyIcon className="h-3.5 w-3.5" />}
      <span aria-live="polite">{copied ? "Copied" : "Copy"}</span>
    </button>
  );
}

const routes = [
  { icon: WhatsAppIcon, label: "WhatsApp", value: profile.phoneDisplay, href: whatsappUrl, external: true },
  { icon: MailIcon, label: "Email", value: profile.email, href: `mailto:${profile.email}`, external: false, copy: true },
  { icon: PhoneIcon, label: "Phone", value: profile.phoneDisplay, href: `tel:+${profile.whatsapp}`, external: false },
];

// The closing picture is the plot from the top of the page, still empty. The
// render's sky is the page's own colour, so the section has no visible edge.
export function Contact() {
  const time = useKadunaTime();

  return (
    <section id="contact" className="scroll-mt-20 overflow-hidden bg-deep pt-24 md:pt-36">
      <div className="relative z-10 mx-auto grid max-w-wide gap-12 px-6 md:grid-cols-12 md:px-10">
        <div className="md:col-span-7">
          <h2 className="display max-w-[13ch] text-[clamp(2.5rem,6.3vw,6rem)]">{contact.headline.join(" ")}</h2>
          <p className="mt-7 max-w-[46ch] text-lg leading-[1.55] text-muted">{contact.body}</p>
          <a href={whatsappUrl} target="_blank" rel="noopener noreferrer" className="btn btn-red mt-9">
            <WhatsAppIcon className="h-5 w-5" />
            Start a project
          </a>
        </div>

        <div className="self-end md:col-span-5">
          <ul>
            {routes.map(({ icon: Icon, label, value, href, external, copy }) => (
              <li key={label} className="group relative flex items-center gap-4 border-t border-line-hi py-5">
                <Icon className="h-5 w-5 shrink-0 text-signal-hi" />
                <a
                  href={href}
                  {...(external ? { target: "_blank", rel: "noopener noreferrer" } : {})}
                  className="min-w-0 flex-1 after:absolute after:inset-0"
                >
                  <span className="block text-[15px] text-muted">{label}</span>
                  <span className="block truncate text-lg font-semibold">{value}</span>
                </a>
                {copy && <CopyEmail />}
              </li>
            ))}
          </ul>
          <p className="border-t border-line-hi pt-5 text-base text-muted">
            {time ? (
              <>
                It&rsquo;s <span className="font-semibold tabular-nums text-ink">{time}</span> in Kaduna.{" "}
              </>
            ) : null}
            {contact.reply}
          </p>
        </div>
      </div>

      <Image
        src="/town/contact.webp"
        alt="Model of the town with one empty plot. Its sign reads: This plot is free. Your business goes here."
        width={2000}
        height={1440}
        sizes="100vw"
        className="h-[58svh] w-full object-cover object-bottom md:-mt-[5vw] md:h-auto"
      />
    </section>
  );
}
