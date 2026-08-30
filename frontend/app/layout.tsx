import type { Metadata } from "next";
import { NavSidebar } from "@/components/nav-sidebar";
import "./globals.css";

export const metadata: Metadata = {
  title: "Viral Niches Intelligence",
  description: "TikTok viral-niche discovery and monetization intelligence engine.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen font-sans antialiased">
        <NavSidebar />
        <div className="lg:pl-60">
          <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-10 lg:py-8">{children}</main>
        </div>
      </body>
    </html>
  );
}
