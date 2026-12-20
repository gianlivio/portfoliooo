import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    return {
      // la home italiana è la versione manifesto (statica, in public/manifesto); la stanza 3D sta su /it/stanza
      beforeFiles: [{ source: "/it", destination: "/manifesto/index.html" }],
    };
  },
};

export default nextConfig;
