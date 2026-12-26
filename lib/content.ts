// ─────────────────────────────────────────────────────────────
// Single source of truth for all portfolio copy.
// Recovered from the original bundled site; edit here to update.
// ─────────────────────────────────────────────────────────────

export const profile = {
  name: "Hasbiyallahu Jafaru",
  shortName: "Jafaru",
  role: "Web Designer & Developer",
  email: "jhasbiyallahu@gmail.com",
  phoneDisplay: "+234 815 719 3900",
  whatsapp: "2348157193900",
  availability: "Available for projects · 2026",
};

export const whatsappUrl = `https://wa.me/${profile.whatsapp}?text=${encodeURIComponent(
  "Hi Hasbiyallahu, I'd like to discuss a project",
)}`;

export const nav = [
  { label: "Work", href: "#work" },
  { label: "How it's built", href: "#process" },
  { label: "Services", href: "#services" },
  { label: "Clients", href: "#clients" },
  { label: "Pricing", href: "#pricing" },
  { label: "About", href: "#about" },
  { label: "Contact", href: "#contact" },
];

export const hero = {
  eyebrow: profile.availability,
  lineOne: "Be easy to find,",
  lineTwo: "easy to buy from.",
  subtitle:
    "Websites, web apps and Telegram bots for businesses in Kaduna and abroad, built to be found on Google and take the busywork off your team.",
};

export const about = {
  label: "About",
  headline: ["Work that pays", "for itself", "after launch."],
  paragraphs: [
    "I build the parts of a business your customers actually touch. The site they find when they search for what you sell, and the bot or booking page that takes the order and the payment while you are busy elsewhere.",
    "Every project starts with the job you need done rather than what looks good in a portfolio. You get something fast, code any developer can pick up later, and a walkthrough so you are never locked out of your own site.",
    "I am a website designer in Kaduna, Nigeria, working with businesses here in the north and with clients in the United States and Canada.",
  ],
  stats: [
    { value: "3+", label: "Years active" },
    { value: "20+", label: "Projects delivered" },
    { value: "100%", label: "Client satisfaction" },
  ],
};

export const services = {
  label: "What you get",
  intro: "Three ways to get found online and take the manual work off your team.",
  items: [
    {
      no: "01",
      title: "Website Design",
      href: "/web-design-kaduna",
      cta: "Website design in Kaduna",
      body: "A site that loads fast on a phone, says what you do within one screen, and gives a stranger a reason to contact you. Built to be found on Google from the day it goes live.",
      tags: ["UI / UX", "Responsive", "SEO"],
    },
    {
      no: "02",
      title: "Web App Development",
      href: "/booking-system-development",
      cta: "Booking system development",
      body: "Bookings, dashboards and online stores. The jobs your team does by hand become a form the customer fills in, with the payment collected on the spot.",
      tags: ["Full-Stack", "APIs", "Payments"],
    },
    {
      no: "03",
      title: "Telegram Bot Development",
      href: "/telegram-bot-development",
      cta: "Telegram bot development",
      body: "A bot that shows your catalogue, takes the order and collects payment through Stripe or Paystack inside the chat. Receipts go out on their own, whether or not you are online.",
      tags: ["Paystack", "Automation"],
    },
  ],
};

export const work = {
  label: "Selected work",
  intro: "Ten projects, ten buildings. The screen on each front is the client's real site.",
  items: [
    {
      no: "01",
      title: "Credible Hope Foundation",
      category: "Website for a non-profit",
      body: "A donor-facing site for a non-profit. Mission, programmes and impact in plain language, so a first-time visitor understands who they are giving to.",
      image: "/images/work-crediblehope.jpg",
      imageAlt:
        "Credible Hope Foundation nonprofit website designed by Hasbiyallahu Jafaru, with warm, mission-driven web design",
      action: { label: "Visit Site", href: "https://crediblehopefoundation.org" },
    },
    {
      no: "02",
      title: "InBookings Online",
      category: "Booking web app",
      body: "An online booking platform. Customers reserve and pay for themselves, and the operator watches capacity fill without answering a single call.",
      image: "/images/work-inbookings.jpg",
      imageAlt:
        "InBookings Online booking platform web app built by Hasbiyallahu Jafaru, full-stack developer",
      action: { label: "Visit Site", href: "https://inbookingsonline.com" },
    },
    {
      no: "03",
      title: "Sales Bot",
      category: "Telegram bot for a shop",
      body: "A Telegram sales bot. Customers browse the catalogue, order and pay with Paystack inside the chat, and the seller never has to confirm a transfer by hand.",
      image: "/images/work-salesbot.jpg",
      imageAlt:
        "Telegram sales bot with Paystack payment integration built by Hasbiyallahu Jafaru, e-commerce automation",
      action: { label: "Private Project", href: null },
    },
    {
      no: "04",
      title: "ZoomGuru",
      category: "Website for AI software",
      body: "An AI interview copilot with real-time coaching, mock interviews and answer scoring, sold through a marketing site written to turn visitors into downloads.",
      image: "/images/work-zoomguru.jpg",
      imageAlt:
        "ZoomGuru AI interview copilot SaaS website designed by Hasbiyallahu Jafaru, web application developer",
      action: { label: "Visit Site", href: "https://zoomguru.xyz" },
    },
    {
      no: "05",
      title: "YT Clipper",
      category: "Video web app",
      body: "A browser tool that turns long YouTube videos into clips ready to post. Paste a link, mark the moments that matter on the timeline, then export the cuts without a download or a desktop editor.",
      image: "/images/work-ytclipper.jpg",
      imageAlt:
        "YT Clipper web app for turning long YouTube videos into short clips, built by Hasbiyallahu Jafaru",
      action: { label: "Visit Site", href: "https://ytclipper.xyz" },
    },
    {
      no: "06",
      title: "Iklima Babangida",
      category: "Photographer's portfolio",
      body: "A gallery-first portfolio for a fine art and documentary photographer. Full-bleed imagery, curated collections, and a CMS so she publishes a new series herself without calling a developer.",
      image: "/images/work-iklimababangida.jpg",
      imageAlt:
        "Iklima Babangida fine art photography portfolio website designed by Hasbiyallahu Jafaru, full-bleed gallery web design",
      // Domain stopped resolving (checked 2026-12-26). Restore the link when it is back.
      action: { label: "Not online right now", href: null },
    },
    {
      no: "07",
      title: "In Loving Memory",
      category: "Memorial web app",
      body: "A memorial page built for a grieving family. Friends submit tributes and photos from a phone, and every message is kept for the family as a permanent record.",
      image: "/images/work-arctersoo.jpg",
      imageAlt:
        "In Loving Memory online memorial and tribute web app built by Hasbiyallahu Jafaru, web application developer",
      action: { label: "Visit Site", href: "https://arc-tersoo.netlify.app" },
    },
    {
      no: "08",
      title: "PDFGee",
      category: "Document web app",
      body: "An offline-first PDF suite for editing, compressing, merging and signing documents. It installs as an app and runs locally, so sensitive files never leave the user's machine.",
      image: "/images/work-pdfgee.jpg",
      imageAlt:
        "PDFGee offline PDF software and document tools web app built by Hasbiyallahu Jafaru, full-stack developer",
      // Domain stopped resolving (checked 2026-12-26). Restore the link when it is back.
      action: { label: "Not online right now", href: null },
    },
    {
      no: "09",
      title: "Bliss Urban Hotels",
      category: "Hotel website",
      body: "A hotel site for a business address in Kaduna. Rooms, rates and what each one includes are laid out up front, alongside the restaurant, laundry and car hire, so a guest reserves without ringing the front desk to ask.",
      image: "/images/work-blissurbanhotels.jpg",
      imageAlt:
        "Bliss Urban Hotels and Suites Kaduna hotel website with room booking designed by Hasbiyallahu Jafaru",
      action: { label: "Visit Site", href: "https://blissurbanhotels.com" },
    },
    {
      no: "10",
      title: "Hulul Media",
      category: "Media studio website",
      body: "An editorial site for a storytelling studio that turns research into human stories. Films, features and campaigns sit in one portfolio a funder can read through before deciding to commission the next one.",
      image: "/images/work-hululmedia.jpg",
      imageAlt:
        "Hulul Media storytelling and documentary studio website designed by Hasbiyallahu Jafaru, editorial web design",
      action: { label: "Visit Site", href: "https://hululmedia.netlify.app" },
    },
  ],
};

// Inside each building: one room, three things worth walking over to. Same
// order as work.items, then the visitor's own shop. "at" is metres in the room:
// right of centre, up from the floor, out from the back wall.
export type Note = { title: string; body: string; at: [number, number, number] };
export const rooms: { place: string; notes: Note[] }[] = [
  {
    place: "The community room",
    notes: [
      { title: "The mission comes first", body: "The first screen says what the foundation does, before anyone is asked for anything.", at: [-2.45, 1.32, 0.62] },
      { title: "Programmes in plain language", body: "Someone who has never heard of the foundation can follow what it runs and who it helps.", at: [1.0, 0.95, 2.4] },
      { title: "Made for the person giving", body: "Donors see who they are giving to, and what it does, before they decide.", at: [2.95, 1.5, 0.7] },
    ],
  },
  {
    place: "The front desk",
    notes: [
      { title: "Customers book themselves", body: "They find a space, pick a time and reserve it without calling anyone.", at: [2.75, 2.45, 0.2] },
      { title: "Paid at the same moment", body: "Reserving and paying are one step, so a booking is a booking.", at: [1.7, 1.28, 1.5] },
      { title: "Capacity you can watch", body: "The operator sees the days fill up without answering a single call.", at: [3.4, 1.95, 2.3] },
    ],
  },
  {
    place: "The stock room",
    notes: [
      { title: "The catalogue is in the chat", body: "Customers browse products inside Telegram, in an app they already use.", at: [2.75, 2.05, 0.5] },
      { title: "Ordering takes a message", body: "Pick an item, confirm, pay with Paystack. Nobody leaves the conversation.", at: [0.72, 1.36, 2.3] },
      { title: "No transfers to check", body: "Payment is confirmed by the bot, so the seller packs the order and gets on with the day.", at: [-2.75, 1.05, 1.0] },
    ],
  },
  {
    place: "The interview studio",
    notes: [
      { title: "Coaching in real time", body: "The software listens and helps while the interview is happening. The site shows that in one screen.", at: [1.35, 1.95, 2.75] },
      { title: "Mock interviews", body: "Practise first, with nobody watching.", at: [0.95, 0.72, 2.45] },
      { title: "Every answer gets a score", body: "So you can see which ones need work before the day itself.", at: [2.8, 1.95, 0.2] },
    ],
  },
  {
    place: "The edit suite",
    notes: [
      { title: "Paste a link", body: "A long YouTube video goes in. There is nothing to download first.", at: [1.95, 1.5, 1.1] },
      { title: "Mark the moments", body: "Pick the parts that matter on a timeline, right in the browser.", at: [3.4, 2.2, 1.7] },
      { title: "Export the cuts", body: "Clips come out ready to post, without a desktop editor.", at: [-2.75, 0.8, 0.45] },
    ],
  },
  {
    place: "The gallery",
    notes: [
      { title: "Pictures at full size", body: "The photographs fill the screen. The site stays out of their way.", at: [-2.72, 2.62, 0.1] },
      { title: "Hung as collections", body: "Work is grouped into curated series, the way a gallery would hang it.", at: [2.75, 2.62, 0.1] },
      { title: "Published by the photographer", body: "A new series goes up through the CMS, without calling a developer.", at: [-2.35, 1.62, 2.75] },
    ],
  },
  {
    place: "The quiet room",
    notes: [
      { title: "Tributes from a phone", body: "Friends add words and photos from wherever they are.", at: [3.4, 2.2, 1.8] },
      { title: "Kept for the family", body: "Every message stays, as a permanent record.", at: [0, 1.0, 0.45] },
      { title: "Made to be gentle", body: "One page, one story, and nothing competing with it.", at: [-2.75, 1.75, 0.5] },
    ],
  },
  {
    place: "The records office",
    notes: [
      { title: "Files stay on your machine", body: "It runs locally, so sensitive documents are never uploaded.", at: [3.35, 1.95, 3.0] },
      { title: "Edit, compress, merge, sign", body: "The jobs people open four different sites for, in one place.", at: [1.85, 1.12, 2.6] },
      { title: "Works offline", body: "It installs like an app and keeps going when the network doesn't.", at: [-2.52, 1.55, 0.5] },
    ],
  },
  {
    place: "The lobby",
    notes: [
      { title: "Reserve without ringing", body: "A guest books a room without calling the front desk to ask.", at: [1.7, 1.3, 1.6] },
      { title: "Rooms and rates up front", body: "Each room says what it costs and what it includes.", at: [-2.72, 1.75, 0.2] },
      { title: "The rest of the hotel", body: "The restaurant, laundry and car hire are laid out alongside the rooms.", at: [3.0, 1.85, 3.2] },
    ],
  },
  {
    place: "The screening room",
    notes: [
      { title: "Research, turned into stories", body: "The studio's own subject leads: people first, findings behind them.", at: [-2.72, 2.15, 0.4] },
      { title: "Films, features and campaigns", body: "Different kinds of work sit side by side in one portfolio.", at: [0.85, 1.2, 2.3] },
      { title: "Built for a funder to read", body: "Someone deciding on the next commission can read it through in one sitting.", at: [2.78, 1.55, 0.3] },
    ],
  },
  {
    place: "Your shop",
    notes: [
      { title: "Your name goes here", body: "Your brand on this wall, designed for a phone first and then the big screen.", at: [0, 3.15, 0.1] },
      { title: "The till works", body: "Paystack or Stripe, bookings, forms or a Telegram bot, tested with a real transaction.", at: [2.1, 1.25, 2.0] },
      { title: "You can restock it yourself", body: "Change a price or a photo without calling me. I show you how before I hand over.", at: [-2.75, 1.75, 0.4] },
    ],
  },
];

export const process = {
  label: "How it's built",
  intro: "The eleventh plot is empty. Keep scrolling and a shop goes up on it, in the order I'd build yours.",
  steps: [
    {
      title: "Mark out the plot",
      body: "We agree on the job the site has to do, who it is for and what it costs. You get a fixed quote before anything is built.",
      gets: "Scope, price and dates in writing",
    },
    {
      title: "Put up the frame",
      body: "Pages, wording and the route from a Google search to an order, drawn as plain wireframes. Changing your mind is cheap here.",
      gets: "Wireframes of every page",
    },
    {
      title: "Design the front",
      body: "Your brand on the real layout, designed for a phone first and then the big screen. You see it in the browser, not in a slideshow.",
      gets: "A design you can click through",
    },
    {
      title: "Fit the till",
      body: "The working parts: Paystack or Stripe, bookings, forms, a Telegram bot. Each one is tested with a real transaction before you see it.",
      gets: "Payments that arrive and receipts that send",
    },
    {
      title: "Switch on the sign",
      body: "Launch, Google set-up and a walkthrough, so you can change a price or a photo yourself. The domain and the keys stay in your name.",
      gets: "A live site, and full access to it",
    },
  ],
};

export const testimonials = {
  label: "What clients say",
  items: [
    {
      quote:
        "Hasbiyallahu delivered our website faster than expected and it looked better than we imagined. He genuinely understood what we needed and translated it perfectly.",
      author: "Foundation Director",
      org: "Credible Hope Foundation",
      project: "Non-profit website",
      image: "/images/work-crediblehope.jpg",
    },
    {
      quote:
        "The booking platform transformed our workflow completely. Clean, reliable, and our customers love how easy it is to use.",
      author: "Operations Manager",
      org: "InBookings Online",
      project: "Booking platform",
      image: "/images/work-inbookings.jpg",
    },
    {
      quote:
        "Our Telegram bot doubled our sales processing speed. The Paystack integration was seamless. Customers pay and receive receipts without any manual effort.",
      author: "Business Owner",
      org: "E-Commerce Client",
      project: "Telegram sales bot",
      image: "/images/work-salesbot.jpg",
    },
  ],
};

export const pricing = {
  label: "Pricing",
  headline: ["Simple, honest", "pricing."],
  intro:
    "One flat starting price, and a quote that only moves with scope. No hourly billing and no surprise invoice at handover.",
  startingAt: "$500",
  currencyNote: "USD · starting from",
  forText: "Websites & Telegram bots",
  includes: [
    "Custom design that holds up on every screen",
    "Paystack payments set up and tested",
    "Clean code any developer can pick up later",
    "Revisions until you are happy with it",
    "Launch, handover and a walkthrough so you can run it",
  ],
  footnote: "Final quote depends on scope, features, and timeline.",
  cta: "Start a project",
};

export const contact = {
  label: "Get in touch",
  headline: ["Tell me what's", "slowing you", "down."],
  body: "A site nobody finds, or orders you are still logging by hand. Send me the details and I'll tell you what it takes to fix it and what it costs.",
  reply: "I usually reply within a few hours.",
};
