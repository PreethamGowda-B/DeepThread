import type { Metadata } from 'next';
import { Inter, JetBrains_Mono, Newsreader } from 'next/font/google';
import './globals.css';
import { ResearchProvider } from '@/context/ResearchContext';
import { SidebarNavigation } from '@/components/layout/Navigation';
import { AppHeader } from '@/components/layout/Header';
import { ToastContainer } from '@/components/common/Toast';
import { PageMotion } from '@/components/layout/PageMotion';
import { GlobalRouteLoader } from '@/components/layout/GlobalRouteLoader';

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-inter',
  display: 'swap',
});

const newsreader = Newsreader({
  subsets: ['latin'],
  variable: '--font-newsreader',
  display: 'swap',
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ['latin'],
  variable: '--font-jetbrains-mono',
  display: 'swap',
});

export const metadata: Metadata = {
  title: 'DeepThread — Multi-Agent Research Platform',
  description:
    'Evidence-backed multi-agent research with parallel specialists, hybrid Qdrant + BM25 RAG, adversarial debate, and real-time SSE streaming.',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${newsreader.variable} ${jetbrainsMono.variable}`}>
      <body className="min-h-screen bg-[#f6f8fc] text-slate-900 flex flex-col antialiased selection:bg-indigo-100 selection:text-indigo-900">
        <ResearchProvider>
          <div className="flex min-h-screen">
            {/* Desktop Obsidian Sidebar (permanently stationary on scroll) */}
            <aside className="hidden md:block w-[272px] shrink-0 sticky top-0 h-screen z-30 bg-slate-950">
              <SidebarNavigation />
            </aside>

            {/* Main Application Area */}
            <div className="flex-1 flex flex-col min-w-0 min-h-screen workstation-canvas-bg">
              <AppHeader />
              <main className="relative z-10 flex-1 p-4 md:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
                <PageMotion>{children}</PageMotion>
              </main>
            </div>
          </div>

          {/* Root-Level Viewport-Centered Loading Modal for All Tab Transitions */}
          <GlobalRouteLoader />
          <ToastContainer />
        </ResearchProvider>
      </body>
    </html>
  );
}
