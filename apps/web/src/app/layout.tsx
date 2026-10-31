import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "Enterprise AI WorkOS",
  description: "企业级 AI Agent 智能提效与业务自动化中台",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    // Browser extensions (e.g. Immersive Translate) inject attributes onto <html>/<body>
    // before hydration; suppress warnings so they do not surface as app errors.
    <html lang="zh-CN" suppressHydrationWarning>
      <body className="antialiased" suppressHydrationWarning>
        {children}
      </body>
    </html>
  );
}
