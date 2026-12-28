import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async headers() {
    // i caratteri non cambiano mai nome né contenuto: il telefono li tiene per un anno senza richiederli
    return [{ source: "/manifesto/font/:file*", headers: [{ key: "Cache-Control", value: "public, max-age=31536000, immutable" }] }];
  },
  async redirects() {
    // i CV avevano un altro nome (GianlivioIemolo_CV_IT.pdf): i link già mandati portano ai nuovi
    return ["IT", "EN", "ES"].map((l) => ({ source: `/cv/GianlivioIemolo_CV_${l}.pdf`, destination: `/cv/Gianlivio-Iemolo-CV-${l}.pdf`, permanent: true }));
  },
  async rewrites() {
    return {
      // le home sono la versione manifesto (statica, in public/manifesto); la stanza 3D sta su /lingua/stanza
      beforeFiles: ["it", "en", "es"].map((l) => ({ source: `/${l}`, destination: `/manifesto/${l}.html` })),
    };
  },
};

export default nextConfig;
