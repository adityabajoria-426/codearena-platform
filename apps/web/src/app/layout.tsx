import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Code Arena — Build your next breakthrough",
  description:
    "A coding practice, competition, and campus assessment platform by Aditya Bajoria.",
};

export default function Layout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
