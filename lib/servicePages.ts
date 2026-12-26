// ─────────────────────────────────────────────────────────────
// Standalone service pages. One page per search intent, because a
// single-page site can only realistically compete for one cluster of
// terms and these three sit in front of open SERPs (see the 30 Aug 2026
// landscape review).
//
// PRICES BELOW NEED YOUR SIGN-OFF. They are deliberately market-split:
// competitors ranking on the US booking-system SERP quote $15,000-$30,000
// and Canadian Telegram work is quoted at $1,200-$5,000, so the site's
// old flat "from $500" was anchoring far under the international market
// while reading as normal in Nigeria. Change any of these freely — they
// are referenced only from here.
// ─────────────────────────────────────────────────────────────

export type ServicePage = {
  slug: string;
  /** <title> — keep under ~60 chars so Google doesn't truncate it */
  metaTitle: string;
  metaDescription: string;
  /** Anchor text for internal links. Carries the keyword; never 'learn more'. */
  linkLabel: string;
  eyebrow: string;
  h1: { lineOne: string; lineTwo: string };
  intro: string;
  priceFrom: string;
  priceNote: string;
  /** What's actually built. Technical specificity is what ranks here. */
  capabilities: { title: string; body: string }[];
  proof: {
    project: string;
    image: string;
    imageAlt: string;
    body: string;
    href: string | null;
  };
  /** Named so a visitor recognises their own situation in one of them. */
  useCases: string[];
  faq: { q: string; a: string }[];
  /** schema.org Service.serviceType */
  serviceType: string;
  areaServed: string[];
};

export const servicePages: ServicePage[] = [
  {
    slug: "telegram-bot-development",
    metaTitle: "Telegram Bot Development for Business",
    linkLabel: "Telegram Bot Development",
    metaDescription:
      "Custom Telegram bots that show your catalogue, take the order and collect payment in chat. Paystack and Stripe, receipts automatic. From $1,200.",
    eyebrow: "Telegram Bot Development",
    h1: { lineOne: "Bots that take the order", lineTwo: "and collect the payment." },
    intro:
      "Most Telegram bots answer questions. The useful ones close sales. I build bots that show your catalogue, take an order, collect the money and send the receipt without you touching your phone, then keep running while you sleep.",
    priceFrom: "$1,200",
    priceNote: "Most bots land between $1,200 and $5,000 depending on how much they have to do.",
    capabilities: [
      {
        title: "Catalogue and ordering",
        body: "Products, variants, stock and pricing inside the chat. Customers browse, choose and confirm without leaving Telegram or being sent to a website.",
      },
      {
        title: "Payments and receipts",
        body: "Stripe for international customers, Paystack for Nigerian ones. The bot confirms the payment against the provider's webhook, not the customer's word for it, then issues the receipt itself.",
      },
      {
        title: "Built on webhooks, not polling",
        body: "Bots run on the Telegram Bot API over webhooks, so they respond immediately and cost nothing while idle. Inline queries, keyboards and deep links where they earn their place.",
      },
      {
        title: "An admin side that works",
        body: "Orders, customers and revenue in one place, with alerts when something needs you. A bot nobody can administer is a bot you will abandon in a month.",
      },
      {
        title: "Deployed and monitored",
        body: "Hosting, environment secrets, error alerting and restarts set up for you. Handed over running, not as a folder of code you have to figure out.",
      },
      {
        title: "Yours to keep",
        body: "Clean, commented source in your own repository. No per-message platform fee, no lock-in to a bot builder that raises its prices next year.",
      },
    ],
    proof: {
      project: "Sales Bot",
      image: "/images/work-salesbot.jpg",
      imageAlt:
        "Telegram sales bot with Paystack payment integration built by Hasbiyallahu Jafaru, where customers browse a catalogue, order and pay inside the chat",
      body: "A Telegram sales bot for a retailer who was losing evenings to confirming bank transfers by hand. Customers browse the catalogue, order and pay with Paystack inside the chat, and the bot verifies each payment and issues the receipt on its own. The seller stopped confirming transfers manually the day it went live.",
      href: null,
    },
    useCases: [
      "Selling a catalogue without building a full online shop",
      "Taking bookings or appointments in chat",
      "Collecting payment for a service before the work starts",
      "Subscription or paid-community access control",
      "Order status and delivery updates that customers ask for themselves",
      "Internal tools: approvals, alerts and reports to your team",
    ],
    faq: [
      {
        q: "How long does a Telegram bot take to build?",
        a: "A straightforward ordering bot takes two to three weeks. Anything with custom logic, several payment routes or an admin dashboard runs to six weeks. You get a firm timeline with the quote, not after work starts.",
      },
      {
        q: "Can the bot take payments from outside Nigeria?",
        a: "Yes. Stripe handles international cards and Paystack handles Nigerian ones. A bot can run both and pick whichever fits the customer, so you are not turning away either side.",
      },
      {
        q: "Do I need my own server?",
        a: "No. Hosting, deployment and monitoring are set up as part of the build. Running costs are usually a few dollars a month, and they are yours rather than a platform fee paid to me.",
      },
      {
        q: "What happens if the bot breaks?",
        a: "Errors alert me before your customers notice. Every build includes a period of support after handover, and the source is yours, so you are never stuck with only one person who can touch it.",
      },
    ],
    serviceType: "Telegram Bot Development",
    areaServed: ["Nigeria", "United States", "Canada", "Worldwide"],
  },

  {
    slug: "booking-system-development",
    metaTitle: "Custom Booking System Development",
    linkLabel: "Booking System Development",
    metaDescription:
      "Custom booking systems with live availability, online payment and automatic reminders, built to fit your business. From $3,500, not agency prices.",
    eyebrow: "Booking System Development",
    h1: { lineOne: "Booking systems that fill", lineTwo: "the calendar for you." },
    intro:
      "Off-the-shelf schedulers break the moment your business does something slightly unusual. Custom ones from an agency start around fifteen thousand dollars. I build the same thing, properly, for a fraction of that, because it is one developer who has already shipped it rather than a team billing through a project manager.",
    priceFrom: "$3,500",
    priceNote:
      "Agencies ranking for this work quote $15,000 to $30,000 for a basic build. Most of mine land between $3,500 and $9,000.",
    capabilities: [
      {
        title: "Real availability, not a form",
        body: "Live capacity that accounts for staff, resources, buffers, opening hours and the days you are closed. Double-bookings are prevented at the database, not with a warning message.",
      },
      {
        title: "Customers serve themselves",
        body: "Reserve, pay, reschedule and cancel without calling you. Every reschedule they handle themselves is a phone call you never take.",
      },
      {
        title: "Payment on booking",
        body: "Stripe or Paystack, taking full payment or a deposit at the point of reservation, with refunds and cancellation rules applied automatically to your policy.",
      },
      {
        title: "Reminders that cut no-shows",
        body: "Automatic email and WhatsApp reminders on your schedule. No-shows are the most expensive part of a booking business and the easiest to reduce.",
      },
      {
        title: "An operator's dashboard",
        body: "Today at a glance, upcoming load, manual overrides for the phone booking that will always happen, and exports for your accountant.",
      },
      {
        title: "Built to be handed over",
        body: "Next.js and Postgres, deployed on infrastructure you own, source in your repository. If you replace me later, any competent developer can pick it up.",
      },
    ],
    proof: {
      project: "InBookings Online",
      image: "/images/work-inbookings.jpg",
      imageAlt:
        "InBookings Online booking platform built by Hasbiyallahu Jafaru, where customers reserve and pay online while the operator watches capacity fill",
      body: "A full booking platform where customers reserve and pay for themselves. The operator watches capacity fill through a dashboard instead of answering the phone, and the reservations that used to be taken by hand now arrive already paid for.",
      href: "https://inbookingsonline.com",
    },
    useCases: [
      "Hotels, guesthouses and short-let apartments",
      "Clinics, salons and studios booking by appointment",
      "Tours, classes and events with limited seats",
      "Equipment, vehicle and venue hire",
      "Consultants selling time in blocks",
      "Anything currently run out of a WhatsApp thread and a notebook",
    ],
    faq: [
      {
        q: "Why not just use Calendly or Square?",
        a: "If they fit, use them, and I will tell you so. They stop working once you need resource-level availability, unusual pricing rules, deposits with your own cancellation policy, or the booking flow to sit inside your own brand and domain. That is when a custom build pays for itself.",
      },
      {
        q: "How is this so much cheaper than an agency?",
        a: "No project manager, no account manager, no sales team taking a cut, and I have built this before rather than discovering it on your budget. You deal directly with the person writing the code.",
      },
      {
        q: "How long does it take?",
        a: "Six to ten weeks for a system with payments, reminders and an operator dashboard. You see working software from the second week, not a slide deck.",
      },
      {
        q: "Do you work with businesses outside Nigeria?",
        a: "Yes, most booking work is for clients in the United States and Canada. Timezones, currencies and card processing are handled as normal parts of the build, and I keep hours that overlap the North American working day.",
      },
    ],
    serviceType: "Booking System Development",
    areaServed: ["United States", "Canada", "United Kingdom", "Nigeria", "Worldwide"],
  },

  {
    slug: "web-design-kaduna",
    metaTitle: "Website Designer in Kaduna",
    linkLabel: "Website Design in Kaduna",
    metaDescription:
      "Hire a Kaduna-based website designer. Business sites built to rank on Google, load fast on mobile and bring in calls. Fixed quotes from $500.",
    eyebrow: "Website Design · Kaduna",
    h1: { lineOne: "Website designer in Kaduna,", lineTwo: "for businesses that sell." },
    intro:
      "Most web design in Kaduna is a template, a logo dropped in, and an invoice. What you want is a site a stranger can land on from Google, understand in one screen and contact you from. I am based here, I have built for businesses on this side of the country, and you can go and look at them.",
    priceFrom: "$500",
    priceNote: "Most Kaduna business sites land between $500 and $1,500.",
    capabilities: [
      {
        title: "Found on Google from day one",
        body: "Proper titles, descriptions, structured data, a sitemap and a Google Business Profile set up alongside the site. Being findable is the point of having one.",
      },
      {
        title: "Fast on a Nigerian phone",
        body: "Compressed images, no bloated page builder, and pages that load on a patchy connection. Most of your visitors are on mobile data, and a slow site loses them before it renders.",
      },
      {
        title: "Written to convert, not to fill space",
        body: "What you do, who it is for and what to do next, said in the first screen. Copy is part of the build, not something you are left to write yourself.",
      },
      {
        title: "Payments and bookings where they help",
        body: "Paystack for local customers, Stripe if you sell abroad, and self-service booking if your business runs on appointments.",
      },
      {
        title: "You can update it",
        body: "A simple content setup so you change prices, photos and text yourself. No calling a developer to fix a typo.",
      },
      {
        title: "Hosting sorted",
        body: "Domain, hosting, SSL and email set up and explained. Handed over live and working, with the accounts in your name.",
      },
    ],
    proof: {
      project: "Bliss Urban Hotels",
      image: "/images/work-blissurbanhotels.jpg",
      imageAlt:
        "Bliss Urban Hotels and Suites Kaduna hotel website with rooms, rates and booking designed by Hasbiyallahu Jafaru",
      body: "A hotel site for a business address in Kaduna. Rooms, rates and what each one includes are laid out up front, alongside the restaurant, laundry and car hire, so a guest reserves without ringing the front desk to ask. Built for a Kaduna business, running for a Kaduna business.",
      href: "https://blissurbanhotels.com",
    },
    useCases: [
      "Hotels, guesthouses and event centres",
      "Clinics, schools and professional practices",
      "Shops and traders moving online",
      "Non-profits and foundations that need donors to trust them",
      "Contractors and services quoting for work",
      "Anyone currently sending customers to an Instagram page",
    ],
    faq: [
      {
        q: "Are you actually based in Kaduna?",
        a: "Yes. I am in Kaduna and I meet clients here. Bliss Urban Hotels is a Kaduna business and the site is live, so you can look at real work rather than a portfolio of stock templates.",
      },
      {
        q: "What does a website cost in Kaduna?",
        a: "Most business sites here land between $500 and $1,500 depending on how many pages and whether you need payments or bookings. You get a fixed quote before anything starts, not an hourly rate that drifts.",
      },
      {
        q: "How long will it take?",
        a: "Two to four weeks for a standard business site, assuming you can get me your content and photos. Sites wait on content far more often than they wait on code.",
      },
      {
        q: "Will it show up on Google?",
        a: "The site is built to be indexed properly and I set up your Google Business Profile with it, which is what actually puts a Kaduna business on the map results. Ranking takes weeks rather than days, and anyone promising page one immediately is selling you something.",
      },
    ],
    serviceType: "Web Design",
    areaServed: ["Kaduna", "Kaduna State", "Zaria", "Kafanchan", "Abuja", "Northern Nigeria", "Nigeria"],
  },

  {
    slug: "hotel-website-design-nigeria",
    metaTitle: "Hotel Website Design in Nigeria",
    linkLabel: "Hotel Website Design in Nigeria",
    metaDescription:
      "Hotel websites for Nigerian hotels and guesthouses. Guests see your rooms and rates, send a request, and your staff get it on Telegram. From $500.",
    eyebrow: "Hotel Website Design · Nigeria",
    h1: { lineOne: "Hotel websites that bring", lineTwo: "guests straight to you." },
    intro:
      "A guest looking for a room tonight wants to know the price, whether there is light, and how to book. If your hotel's website answers that, they can ask you for the room directly. I built the website for Bliss Urban Hotels in Kaduna, and I can build one for yours.",
    priceFrom: "$500",
    priceNote:
      "Most hotel websites that take requests land between $500 and $1,500. A full booking system with live availability and online payment starts from $3,500.",
    capabilities: [
      {
        title: "Rooms and rates up front",
        body: "Each room type gets its photos, its price and a list of what comes with it. Guests can compare rooms without calling the front desk to ask.",
      },
      {
        title: "Requests sent to your staff",
        body: "A guest fills in a short form and the request lands in your staff Telegram group. Your front desk checks the room is free and replies to confirm.",
      },
      {
        title: "Room for the rest of the hotel",
        body: "If you have a restaurant, a lounge, laundry or car hire, they go on the site too. Each kind of request can go to its own Telegram thread, so the kitchen sees only the kitchen's orders.",
      },
      {
        title: "The answers guests call for",
        body: "Power, parking, Wi-Fi, kitchen hours and how to find you, all easy to spot. These are the things people check before they choose a hotel here.",
      },
      {
        title: "Made for phones on mobile data",
        body: "Guests often book on a phone, sometimes from the road. I keep the pages light and the buttons easy to tap, so the site still works on a weak connection.",
      },
      {
        title: "Prices you change yourself",
        body: "Update a room rate, a dish or a photo from your browser and it shows on the site. You don't have to call me when the price of diesel moves your rates.",
      },
    ],
    proof: {
      project: "Bliss Urban Hotels",
      image: "/images/work-blissurbanhotels.jpg",
      imageAlt:
        "Bliss Urban Hotels and Suites website in Barnawa, Kaduna, showing rooms and rates, designed by Hasbiyallahu Jafaru",
      body: "Bliss Urban is a business hotel in Barnawa, Kaduna. Guests can request a room, order from the restaurant or lounge, send out laundry and book a car, all from the same site. Each request goes to the right thread in the staff Telegram group, and a person confirms it. The hotel can change its own rooms, menus and prices.",
      href: "https://blissurbanhotels.com",
    },
    useCases: [
      "Hotels that only take bookings by phone or WhatsApp",
      "Guesthouses and lodges with no website yet",
      "Short-let apartments that want direct bookings",
      "Hotels with a restaurant, lounge or event hall to fill",
      "Hotels paying commission on every online booking",
      "Hotels whose website still shows last year's prices",
    ],
    faq: [
      {
        q: "How much does a hotel website cost in Nigeria?",
        a: "Mine start from $500, and most that take requests land between $500 and $1,500. The price depends on how many pages you need and how many services you want guests to order from. If you want live availability and online payment, that is a booking system and it starts from $3,500. You get a fixed quote before work starts.",
      },
      {
        q: "Can guests book and pay online?",
        a: "Yes, if you want that. Some hotels do better with requests, where the front desk checks the room and confirms. That works well when room availability is still kept in a book. If you want guests to pay on the site, I can build it with Paystack, but your staff will need to keep the room calendar up to date.",
      },
      {
        q: "Do my staff need training?",
        a: "Very little. Requests arrive as Telegram messages, so if your staff can read a chat they can handle them. I show whoever manages the hotel how to change prices, rooms and photos.",
      },
      {
        q: "Can I keep my listing on Booking.com or Hotels.ng?",
        a: "Yes, and you should if it brings you guests. Your own website gives people who already know your name a way to come to you directly.",
      },
      {
        q: "Do you only work with hotels in Kaduna?",
        a: "No. I am based in Kaduna and can meet you here, but I can build for a hotel anywhere in Nigeria. You send me the photos, room list and prices, and we talk on WhatsApp.",
      },
    ],
    serviceType: "Hotel Website Design",
    areaServed: ["Nigeria", "Kaduna", "Abuja", "Kano", "Lagos"],
  },
];

export function getServicePage(slug: string) {
  return servicePages.find((p) => p.slug === slug);
}
