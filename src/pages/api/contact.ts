import type { APIRoute } from 'astro';
import { site, formFields } from '../../data/site';

// Run on the Cloudflare Worker (not prerendered).
export const prerender = false;

const json = (data: unknown, status = 200) =>
  new Response(JSON.stringify(data), {
    status,
    headers: { 'content-type': 'application/json' },
  });

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[^@\s]{2,}$/;
const esc = (s: string) =>
  s.replace(/[&<>"']/g, (c) =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]!,
  );

async function verifyTurnstile(secret: string, token: string, ip?: string | null) {
  const body = new FormData();
  body.append('secret', secret);
  body.append('response', token);
  if (ip) body.append('remoteip', ip);
  const res = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
    method: 'POST',
    body,
  });
  const data = (await res.json()) as { success: boolean };
  return data.success === true;
}

export const POST: APIRoute = async ({ request, locals, clientAddress }) => {
  const env = locals.runtime?.env;
  if (!env) return json({ error: 'Server not configured.' }, 500);

  let form: FormData;
  try {
    form = await request.formData();
  } catch {
    return json({ error: 'Invalid request.' }, 400);
  }

  // Collect + validate fields against the shared definition.
  const values: Record<string, string> = {};
  for (const field of formFields) {
    const raw = (form.get(field.name) ?? '').toString().trim();
    if (field.required && !raw) {
      return json({ error: `${field.label} is required.` }, 400);
    }
    if (raw.length > field.maxLength) {
      return json({ error: `${field.label} is too long.` }, 400);
    }
    values[field.name] = raw;
  }
  if (values.email && !EMAIL_RE.test(values.email)) {
    return json({ error: 'Please enter a valid email address.' }, 400);
  }

  // Spam protection.
  const token = (form.get('cf-turnstile-response') ?? '').toString();
  if (!token) return json({ error: 'Please complete the verification.' }, 400);
  if (env.TURNSTILE_SECRET_KEY) {
    const ok = await verifyTurnstile(env.TURNSTILE_SECRET_KEY, token, clientAddress);
    if (!ok) return json({ error: 'Verification failed. Please try again.' }, 400);
  }

  if (!env.RESEND_API_KEY) return json({ error: 'Email is not configured yet.' }, 500);

  // Compose + send via Resend.
  const from = env.MAIL_FROM ?? `${site.name} <onboarding@resend.dev>`;
  const subject = `Website enquiry: ${values.subject || 'New message'}`;
  const html = `
    <h2>New enquiry from ${esc(site.fullName)} website</h2>
    <p><strong>Name:</strong> ${esc(values.name)}</p>
    <p><strong>Address:</strong> ${esc(values.address)}</p>
    <p><strong>Email:</strong> ${esc(values.email || '—')}</p>
    <p><strong>Phone:</strong> ${esc(values.phone)}</p>
    <p><strong>Subject:</strong> ${esc(values.subject)}</p>
    <p><strong>Message:</strong></p>
    <p style="white-space:pre-wrap">${esc(values.message)}</p>
  `;

  const res = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${env.RESEND_API_KEY}`,
      'content-type': 'application/json',
    },
    body: JSON.stringify({
      from,
      to: [site.contact.email],
      subject,
      html,
      ...(values.email ? { reply_to: values.email } : {}),
    }),
  });

  if (!res.ok) {
    return json({ error: 'Could not send your message. Please try again later.' }, 502);
  }

  return json({ ok: true, message: site.contactSection.successMessage });
};

// Anything other than POST.
export const ALL: APIRoute = () => json({ error: 'Method not allowed.' }, 405);
