import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = { title: "OBSIDIAN — Intelligence Terminal", description: "Cryptographic intelligence for digital assets" };
export default function RootLayout({children}:{children:React.ReactNode}) { return <html lang="en"><body>{children}</body></html>; }