/// <reference types="astro/client" />

// Environment available on the Cloudflare Worker at runtime (secrets + bindings).
interface ENV {
  RESEND_API_KEY: string;
  TURNSTILE_SECRET_KEY: string;
  // Optional: verified Resend sender, e.g. "Dhilson Public School <noreply@dpsjjr.in>".
  // Falls back to Resend's onboarding sender until the domain is verified.
  MAIL_FROM?: string;
  ASSETS: Fetcher;
}

type Runtime = import('@astrojs/cloudflare').Runtime<ENV>;

declare namespace App {
  interface Locals extends Runtime {}
}
