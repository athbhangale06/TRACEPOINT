import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "TRACEPOINT | Application Intelligence",
  description: "Application monitoring, incident detection, and root-cause analysis.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
