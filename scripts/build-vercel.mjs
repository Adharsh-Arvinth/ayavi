import { mkdir, writeFile } from 'node:fs/promises';

if (process.argv.includes('--require-origin')) {
  const origin = process.env.AYAVI_ORIGIN;
  const parsed = URL.canParse(origin) ? new URL(origin) : null;
  if (parsed?.protocol !== 'https:' || parsed.origin !== origin) {
    throw new Error('Set AYAVI_ORIGIN in Vercel to the HTTPS URL of the persistent Flask backend, without a path or trailing slash.');
  }
}

await mkdir('dist/vercel', { recursive: true });
await writeFile('dist/vercel/404.html', '<!doctype html><html lang="en"><meta charset="utf-8"><title>AYAVI unavailable</title><h1>AYAVI is temporarily unavailable</h1><p>Please try again shortly.</p></html>');
