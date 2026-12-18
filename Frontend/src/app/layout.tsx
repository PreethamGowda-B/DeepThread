import type { Metadata } from 'next';
import './globals.css';
import { ResearchProvider } from '@/context/ResearchContext';
import { SidebarNavigation } from '@/components/layout/Navigation';
import { AppHeader } from '@/components/layout/Header';
import { ToastContainer } from '@/components/common/Toast';
import { PageMotion } from '@/components/layout/PageMotion';
import { GlobalRouteLoader } from '@/components/layout/GlobalRouteLoader';

export const metadata: Metadata = {
  title: 'DeepThread — Multi-Agent Research System',
  description: 'Evidence-backed multi-agent research with three parallel specialists, one critic, Tavily search, Gemini, and persistent Qdrant retrieval.',
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-900 flex flex-col antialiased">
        <ResearchProvider>
          <div className="flex min-h-screen">
            {/* Desktop Sidebar (permanently stationary on scroll) */}
            <aside className="hidden md:block w-64 shrink-0 sticky top-0 h-screen z-30 bg-white">
              <SidebarNavigation />
            </aside>

            {/* Main Application Area */}
            <div className="flex-1 flex flex-col min-w-0 min-h-screen">
              <AppHeader />
              <main className="flex-1 p-4 md:p-6 lg:p-8 max-w-[1440px] w-full mx-auto">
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
