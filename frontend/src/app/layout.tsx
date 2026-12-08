import type { Metadata, Viewport } from "next";
import { headers } from "next/headers";
import { SITE_ORIGIN } from "@/lib/site";

import "./globals.css";

export const dynamic = "force-dynamic";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_ORIGIN),
  title: "Serge Evdokimov",
  description: "Портфолио: разработка и информационная безопасность",
};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: "#ffffff",
};

export default async function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  // Opt the tree into a request so Next can attach the middleware nonce.
  await headers();

  return (
    <html lang="ru">
      <body>{children}</body>
    </html>
  );
}
