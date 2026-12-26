"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { nav, profile, whatsappUrl } from "@/lib/content";
import { servicePages } from "@/lib/servicePages";

// The ground under the town: grass, topsoil, laterite.
export function Footer() {
  const year = new Date().getFullYear();

  // Same rule as the Nav: section anchors are homepage-only.
  const isHome = usePathname() === "/";
  const sectionHref = (hash: string) => (isHome ? hash : `/${hash}`);
  const link = "inline-block py-1.5 text-base text-white/90 underline-offset-4 hover:text-white hover:underline";

  return (
    <footer className="relative bg-earth text-white">
      <div aria-hidden className="h-3 bg-[#a3c46f]" />
      <div aria-hidden className="h-6 bg-earth-hi" />
      <div className="mx-auto max-w-wide px-6 pb-10 pt-14 md:px-10 md:pt-20">
        <div className="grid gap-12 md:grid-cols-12">
          <div className="md:col-span-5">
            <Link href={isHome ? "#top" : "/"} className="display inline-flex items-center gap-3 text-2xl md:text-3xl">
              <span className="inline-block h-4 w-4 bg-signal" />
              {profile.name}
            </Link>
            <p className="mt-4 max-w-[34ch] text-base leading-[1.6] text-white/90">
              Website designer and developer in Kaduna, Nigeria.
            </p>
          </div>

          <nav aria-label="Services" className="md:col-span-3">
            <p className="mb-2 text-base font-semibold">Services</p>
            {servicePages.map((page) => (
              <Link key={page.slug} href={`/${page.slug}`} className={`${link} !block`}>
                {page.linkLabel}
              </Link>
            ))}
            <Link href="/website-design-price-nigeria" className={`${link} !block`}>
              Website design prices in Nigeria
            </Link>
          </nav>

          <nav aria-label="Sections" className="md:col-span-2">
            <p className="mb-2 text-base font-semibold">This site</p>
            {nav.map((item) => (
              <Link key={item.href} href={sectionHref(item.href)} className={`${link} !block`}>
                {item.label}
              </Link>
            ))}
          </nav>

          <div className="md:col-span-2">
            <p className="mb-2 text-base font-semibold">Contact</p>
            <a href={whatsappUrl} target="_blank" rel="noopener noreferrer" className={link}>
              WhatsApp
            </a>
            <br />
            <a href={`mailto:${profile.email}`} className={link}>
              Email
            </a>
          </div>
        </div>
        <p className="mt-14 text-[15px] text-white/80">
          © {year} {profile.name}. All rights reserved.
        </p>
      </div>
    </footer>
  );
}
