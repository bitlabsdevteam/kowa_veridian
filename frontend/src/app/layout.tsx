import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "VERIDIAN",
  description: "AI Document Processing Pipeline for Kowa Tsusho",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ja">
      <body>{children}</body>
    </html>
  );
}
