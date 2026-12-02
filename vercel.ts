const origin = (process.env.AYAVI_ORIGIN || '').replace(/\/$/, '');

if (!/^https:\/\/[a-zA-Z0-9.-]+(?::[0-9]+)?$/.test(origin)) {
  throw new Error('Set AYAVI_ORIGIN to the HTTPS origin of the persistent AYAVI Flask backend.');
}

export default {
  framework: null,
  installCommand: 'true',
  buildCommand: 'node scripts/build-vercel.mjs',
  outputDirectory: 'dist/vercel',
  rewrites: [{ source: '/:path*', destination: `${origin}/:path*` }],
};
