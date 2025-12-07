import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'Expert Matcher - Grok-Powered Talent Sourcing',
  description: 'AI-powered expert matching system for internal pipeline optimization',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  )
}
