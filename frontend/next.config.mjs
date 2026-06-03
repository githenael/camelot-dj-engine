/** @type {import('next').NextConfig} */

// Desktop packaging: when NEXT_OUTPUT_EXPORT=true, emit a fully static bundle
// (./out) that the Tauri shell serves from disk. Opt-in so the normal `next dev`
// and `next build`/`next start` (Docker) flows are unchanged. Static export is
// viable because every page is a client component that fetches the backend at
// runtime (see lib/api.ts) — there is no SSR data fetching.
const exportMode = process.env.NEXT_OUTPUT_EXPORT === "true";

const nextConfig = {
  reactStrictMode: true,
  ...(exportMode
    ? {
        output: "export",
        images: { unoptimized: true },
      }
    : {}),
};

export default nextConfig;
