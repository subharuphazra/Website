# Dove Infotech — PRD

## Problem statement
Build a website for **Dove Infotech Private Limited** — a software solutions company
active since 2005, offering web development, mobile apps, UX design, video editing,
and cloud-based apps. Portfolio highlights: Gym Management Software, Personal AI
Assistant, Flexible Dashboard for Analysis. Contact via `subharuphazra76@gmail.com`.
Site must be Awwwards Site-of-the-Day worthy — bold, kinetic, motion-rich.

## User personas
- Prospective enterprise / startup client evaluating a boutique software studio.
- Recruiter / partner reviewing capabilities and past work.
- Referral visitors clicking through from case studies or portfolio links.

## Core requirements
- Distinctive futuristic "blorb" art direction with emerald green accent color.
- Kinetic hero with masked line-by-line reveal on load.
- Editorial slow-marquee ribbon.
- Numbered manifesto chapters (01 / 02 / 03).
- Portfolio with real product photography, spotlight cards, clipped frames.
- Services showcase (bento grid).
- Process section.
- Contact form that emails to `subharuphazra76@gmail.com` (via Resend when API key set).
- Smooth momentum scroll (Lenis) + Framer Motion scroll reveals + micro-interactions.

## Architecture
- **Frontend**: React 19, Tailwind CSS, Framer Motion, Lenis (vanilla), react-fast-marquee,
  shadcn primitives (`sonner`), lucide-react icons. Google Fonts: Unbounded + Outfit.
- **Backend**: FastAPI + Motor (MongoDB) + Resend SDK (optional).
- **DB collections**: `status_checks`, `contact_submissions`.
- **Env** (`/app/backend/.env`): `RESEND_API_KEY`, `SENDER_EMAIL`, `CONTACT_RECIPIENT_EMAIL`.

## Implemented (2025-12)
- Hero, Nav, Marquee, Manifesto, Services (bento), Portfolio (spotlight),
  Process, Contact (form + sonner toasts), Footer with mega-wordmark.
- Backend: `/api/health`, `/api/contact` (persists + optionally emails via Resend).
- Lenis smooth-scroll, Framer Motion scroll reveals, animated CSS blobs, grain overlay.

## Backlog / Next
- P1: Provide `RESEND_API_KEY` to enable real email delivery to `subharuphazra76@gmail.com`.
- P2: Admin page to view stored `contact_submissions`.
- P2: Add case-study detail pages per portfolio project.
- P2: Blog / Insights section.
- P3: Add client testimonials carousel.
- P3: Dark/light theme toggle (currently dark-only, intentional).
