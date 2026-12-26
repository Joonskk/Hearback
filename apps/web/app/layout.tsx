import type { Metadata } from "next";
import { Geist, Newsreader } from "next/font/google";
import { Suspense } from "react";

import { AccountMenu } from "@/components/account-menu";
import { NavBar } from "@/components/nav-bar";
import { THEME_SCRIPT } from "@/lib/theme";

import "./globals.css";

const geist = Geist({
  variable: "--font-geist",
  subsets: ["latin"],
});

const newsreader = Newsreader({
  variable: "--font-newsreader",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: { default: "Hearback", template: "%s · Hearback" },
  description:
    "Keep your job applications, notes and resumes in one place, and ask questions about them.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      // THEME_SCRIPT adds data-theme before React starts, so the server's HTML differs.
      suppressHydrationWarning
      // Smooth scrolling is for links within a page. A new page still opens at the top right away.
      data-scroll-behavior="smooth"
      className={`${geist.variable} ${newsreader.variable} h-full antialiased`}
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body className="flex min-h-full flex-col">
        <Suspense>
          <NavBar>
            <Suspense
              fallback={<div className="size-9 rounded-full bg-soft" />}
            >
              <AccountMenu />
            </Suspense>
          </NavBar>
        </Suspense>
        {children}
      </body>
    </html>
  );
}
