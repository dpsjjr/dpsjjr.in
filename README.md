# Dhilson Public School, Jhajjar — website

The website for [dpsjjr.in](https://www.dpsjjr.in), rebuilt as a fast, modern,
static-first single-page site with **[Astro](https://astro.build) + [Tailwind
CSS](https://tailwindcss.com)**, deployed on **Cloudflare Workers**. The contact
form is handled by a Worker that emails the school.

It replaces the previous Wix/Thunderbolt site (a faithful offline mirror of which
is kept under [`legacy/`](./legacy) for reference). Same look, ~1/10th the weight,
hand-maintainable.

## Project layout

```
src/
  data/site.ts          # ALL content (copy, contact, nav) — edit here
  assets/               # source photos + logo (served as-is)
  styles/global.css     # Tailwind theme tokens (palette/fonts) + base styles
  layouts/Base.astro    # <head>: SEO, OG/Twitter, JSON-LD, fonts
  components/           # Header, Hero, About, Contact, MapSection, Footer
  pages/
    index.astro         # the page
    api/contact.ts       # POST handler → Turnstile + Resend email (Worker)
public/                 # favicon, og-image, robots.txt, self-hosted display font
astro.config.mjs        # Astro + Cloudflare adapter + Tailwind + sitemap
wrangler.jsonc          # Cloudflare Workers config (static assets + routes)
legacy/                 # the old Wix-mirror (reference only)
```

## Local development

```bash
npm install
npm run dev        # http://localhost:4321  (live reload)
```

To exercise the contact form locally, copy the example secrets:

```bash
cp .dev.vars.example .dev.vars   # contains Cloudflare Turnstile test keys
npm run build && npm run preview # runs the real Worker via `wrangler dev` (:8787)
```

The included Turnstile keys are Cloudflare's public **test** keys (always pass).
Without a `RESEND_API_KEY` the form validates + passes the captcha, then reports
"Email is not configured yet" — wire up Resend (below) to actually send.

## Editing content

Everything lives in [`src/data/site.ts`](./src/data/site.ts) — headings, body
copy, address, email, phone, nav and the contact-form field list. No HTML edits
needed for routine copy changes.

## Contact form — one-time setup

The form posts to the Worker (`/api/contact`), which verifies a Cloudflare
Turnstile token (spam protection) and sends the message via Resend.

1. **Resend** — create an account at [resend.com](https://resend.com), then
   **verify the `dpsjjr.in` domain** (add the SPF/DKIM DNS records it gives you;
   the domain is already on Cloudflare). Create an API key.
2. **Turnstile** — in the Cloudflare dashboard create a Turnstile widget for
   `dpsjjr.in`; note the **site key** (public) and **secret key**.
3. **Set the secrets** (persist across deploys):
   ```bash
   npx wrangler secret put RESEND_API_KEY
   npx wrangler secret put TURNSTILE_SECRET_KEY
   npx wrangler secret put MAIL_FROM          # e.g. "Dhilson Public School <noreply@dpsjjr.in>"
   ```
4. **Public site key** — set `PUBLIC_TURNSTILE_SITE_KEY` (build-time env var) to
   your real Turnstile site key in CI / your deploy environment.

Mail is sent **to** `admissions@dpsjjr.in` with the submitter's address as
`reply-to`. Until the Resend domain is verified you can test by leaving
`MAIL_FROM` unset (falls back to Resend's onboarding sender).

## Deploy

Manual:

```bash
npm run deploy        # astro build && wrangler deploy  (needs `wrangler login`)
```

Automatic (recommended): pushing to `main` runs
[`.github/workflows/deploy.yml`](./.github/workflows/deploy.yml), which builds and
deploys. Add these GitHub **repo secrets**: `CLOUDFLARE_API_TOKEN`,
`CLOUDFLARE_ACCOUNT_ID`.

The custom domains `dpsjjr.in` and `www.dpsjjr.in` are bound via the `routes` in
`wrangler.jsonc` (DNS + TLS auto-provisioned, since the zone is on Cloudflare).
For a first throwaway preview, comment those out to get a `*.workers.dev` URL.

## Notes

- **Images** are served as-is (already CDN-optimized JPEGs). To get edge AVIF/WebP
  + responsive resizing, enable **Image Transformations** for the zone and switch
  `imageService` to `'cloudflare'` in `astro.config.mjs` (see the comment there).
- **Fonts**: Raleway + Open Sans are self-hosted via Fontsource (Latin subset);
  the display face uses the system *Comic Sans MS* with a self-hosted fallback in
  `public/fonts/`.
- The `legacy/` mirror can be deleted once the rebuild is confirmed faithful.
