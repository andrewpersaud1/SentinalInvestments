import type { NextConfig } from "next";

// The browser only ever talks to THIS origin. Requests to /api/* are
// transparently forwarded to FastAPI server-side — the browser never sees
// the backend's actual host, so the session cookie set by FastAPI is a
// same-origin cookie from the browser's point of view. This is what lets
// auth.md's cookie design (HttpOnly + SameSite=Lax, no CORS gymnastics) work.
const BACKEND_URL = process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: "/api/:path*",
        destination: `${BACKEND_URL}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
