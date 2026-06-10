// @ts-check
import { defineConfig } from 'astro/config';
import cloudflare from '@astrojs/cloudflare';
import sitemap from '@astrojs/sitemap';
import tailwindcss from '@tailwindcss/vite';

// https://astro.build/config
export default defineConfig({
  // Canonical production origin — used for sitemap, canonical URLs and og:url.
  site: 'https://www.dpsjjr.in',

  // Static by default; the single contact endpoint opts into on-demand
  // rendering via `export const prerender = false`, which the Cloudflare
  // adapter compiles into the Worker. Static pages are served by Workers
  // Static Assets.
  output: 'static',
  adapter: cloudflare({
    platformProxy: { enabled: true }, // gives `astro dev` the CF runtime + bindings
    // Serve the imported (already CDN-optimized, q85) images as-is. This works
    // identically in dev, `wrangler dev`, and production with no build-time
    // sharp dependency and no Cloudflare feature toggle.
    //
    // OPTIONAL upgrade — edge AVIF/WebP + responsive resizing: enable "Image
    // Transformations" for the zone in the Cloudflare dashboard, then change
    // this to `imageService: 'cloudflare'` and add `widths`/`sizes` back on the
    // <Image> tags. Falls back to the originals via `onerror=redirect`.
    imageService: 'passthrough',
  }),

  integrations: [sitemap()],

  vite: {
    // Cast: Tailwind's Vite plugin ships slightly different Vite types than the
    // copy Astro bundles. Harmless at runtime (the build uses it fine).
    plugins: [/** @type {any} */ (tailwindcss())],
  },
});
