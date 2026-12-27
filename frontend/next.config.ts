import path from "node:path";
import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  turbopack: {
    // Keep Turbopack scoped to this app even though npm resolves a
    // package-lock.json in the user's home directory (OneDrive workspace path).
    root: path.resolve(),
  },
};

export default nextConfig;
