const apiOrigin = process.env.API_INTERNAL_URL || `http://127.0.0.1:${process.env.CODEARENA_API_PORT || 8000}`;
export default {
  output: "standalone",
  poweredByHeader: false,
  webpack(config) {
    // Monaco's ESM sources also carry a vendored sanitizer, independent of npm overrides.
    config.resolve.alias["./dompurify/dompurify.js$"] = "dompurify";
    return config;
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${apiOrigin}/api/:path*` }];
  },
  async headers() {
    return [
      { source: "/monaco/:path*", headers: [{ key: "Cache-Control", value: "public, max-age=3600, must-revalidate" }] },
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Content-Security-Policy", value: "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          {
            key: "Permissions-Policy",
            value: "camera=(), microphone=(), geolocation=()",
          },
        ],
      },
    ];
  },
};
