import type { NextConfig } from "next";

const djangoOrigin =
  process.env.DJANGO_ORIGIN?.replace(/\/$/, "") || "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  output: "standalone",
  // Django URLs use trailing slashes; Next's default slash redirects
  // fight APPEND_SLASH and loop on /download/* proxies.
  // Never add /chess/play → /chess/play/ redirects: Next matches both and 308-loops.
  skipTrailingSlashRedirect: true,
  async rewrites() {
    return [
      {
        // Next strips the trailing slash from :path*; Django needs it.
        source: "/api/:path*",
        destination: `${djangoOrigin}/api/:path*/`,
      },
      {
        source: "/media/:path*",
        destination: `${djangoOrigin}/media/:path*`,
      },
      {
        source: "/admin",
        destination: `${djangoOrigin}/admin/`,
      },
      {
        source: "/admin/:path*",
        destination: `${djangoOrigin}/admin/:path*`,
      },
      {
        source: "/account/:path*",
        destination: `${djangoOrigin}/account/:path*/`,
      },
      {
        source: "/static/:path*",
        destination: `${djangoOrigin}/static/:path*`,
      },
      {
        source: "/download/:path*",
        destination: `${djangoOrigin}/download/:path*/`,
      },
    ];
  },
};

export default nextConfig;
