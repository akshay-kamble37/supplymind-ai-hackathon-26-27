import type { Metadata } from "next";
import { cookies } from "next/headers";
import { locales } from "./locales";
import "./globals.css";

export const metadata: Metadata = {
  title: "SupplyMind AI | Control Tower",
  description:
    "Evidence-based supply chain planning and governed internal execution",
};

export default async function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const cookieStore = await cookies();
  const requestedLocale = cookieStore.get("supplymind-locale")?.value ?? "en";
  const locale = locales.some(([key]) => key === requestedLocale)
    ? requestedLocale
    : "en";
  const direction = ["ur", "ks", "sd"].includes(locale) ? "rtl" : "ltr";

  return (
    <html lang={locale} dir={direction}>
      <head>
        <link rel="preconnect" href="https://fonts.googleapis.com" />
        <link
          rel="preconnect"
          href="https://fonts.gstatic.com"
          crossOrigin="anonymous"
        />
        <link
          href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap"
          rel="stylesheet"
        />
      </head>
      <body>{children}</body>
    </html>
  );
}
