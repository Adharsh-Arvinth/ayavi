import { mkdir, writeFile } from 'node:fs/promises';

await mkdir('dist/vercel', { recursive: true });
await writeFile('dist/vercel/404.html', '<!doctype html><html lang="en"><meta charset="utf-8"><title>AYAVI unavailable</title><h1>AYAVI is temporarily unavailable</h1><p>Please try again shortly.</p></html>');
