import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    return {
      // le home sono la versione manifesto (statica, in public/manifesto); la stanza 3D sta su /lingua/stanza
      beforeFiles: ["it", "en", "es"].map((l) => ({ source: `/${l}`, destination: `/manifesto/${l}.html` })),
    };
  },
};

export default nextConfig;
