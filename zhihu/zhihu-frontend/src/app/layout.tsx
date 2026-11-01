import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "职护",
  description: "求职、Offer、合同、工资与成长记录的个人工作台。",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN" className="h-full antialiased" suppressHydrationWarning>
      <body className="min-h-full flex flex-col" suppressHydrationWarning>{children}</body>
    </html>
  );
}
