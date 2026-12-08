const path = require("path");

/** @type {import('next').NextConfig} */
const backendTarget = process.env.BACKEND_INTERNAL_URL || "http://127.0.0.1:8008";

const nextConfig = {
  reactStrictMode: true,
  webpack: (config) => {
    config.resolve.alias["@"] = path.resolve(__dirname, "src");
    return config;
  },
  async rewrites() {
    return [
      {
        source: "/api/v1/:path*",
        destination: `${backendTarget}/api/v1/:path*`,
      },
    ];
  },
};

module.exports = nextConfig;
