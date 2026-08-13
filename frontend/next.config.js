/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // The frontend talks to the backend gateway only. In dev we proxy /api to the
  // FastAPI service so the browser never needs a separate origin or CORS.
  async rewrites() {
    const backend = process.env.AMBR_API_URL || "http://localhost:8000";
    return [{ source: "/api/:path*", destination: `${backend}/api/:path*` }];
  },
};

module.exports = nextConfig;
