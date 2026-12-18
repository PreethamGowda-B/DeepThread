'use client';

import React, { useState, useEffect } from 'react';
import { usePathname } from 'next/navigation';
import { Layers } from 'lucide-react';

export const GlobalRouteLoader: React.FC = () => {
  const pathname = usePathname();
  const [isNavigating, setIsNavigating] = useState(false);

  // When pathname changes to the new route, turn off loading
  useEffect(() => {
    setIsNavigating(false);
  }, [pathname]);

  // Click interceptor for any link navigation
  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      const target = (e.target as HTMLElement)?.closest('a');
      if (!target) return;

      const href = target.getAttribute('href');
      const targetAttr = target.getAttribute('target');

      // Ignore external, hash links, or new tab links
      if (!href || href.startsWith('#') || href.startsWith('http') || targetAttr === '_blank') {
        return;
      }

      const cleanHref = href.split('?')[0].split('#')[0];
      const currentClean = window.location.pathname;

      if (cleanHref !== currentClean) {
        setIsNavigating(true);
      }
    };

    document.addEventListener('click', handleClick, { capture: true });
    return () => {
      document.removeEventListener('click', handleClick, { capture: true });
    };
  }, []);

  // Safety timeout so loader never gets stuck indefinitely
  useEffect(() => {
    if (isNavigating) {
      const timer = setTimeout(() => {
        setIsNavigating(false);
      }, 7000);
      return () => clearTimeout(timer);
    }
  }, [isNavigating]);

  if (!isNavigating) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed inset-0 z-[9999] bg-slate-900/20 backdrop-blur-[2px] flex items-center justify-center p-4 select-none"
    >
      {/* Top micro progress bar */}
      <div className="fixed top-0 left-0 right-0 z-[10000] h-1 bg-slate-100 overflow-hidden pointer-events-none">
        <div className="h-full bg-gradient-to-r from-blue-600 via-indigo-600 to-teal-500 w-full animate-[progress_1s_ease-in-out_infinite]" />
      </div>

      {/* Floating Center Loading Modal Card */}
      <div className="p-8 rounded-2xl bg-white border border-slate-200 shadow-floating flex flex-col items-center gap-4 text-center max-w-sm w-full mx-auto animate-in zoom-in-95 duration-150">
        <div className="relative flex items-center justify-center">
          {/* Outer glowing pulsing ring */}
          <div className="w-16 h-16 rounded-full border-2 border-blue-500/20 border-t-blue-600 animate-spin" />
          {/* Inner counter-rotating ring */}
          <div className="absolute w-10 h-10 rounded-full border-2 border-indigo-500/20 border-b-indigo-600 animate-spin [animation-direction:reverse] [animation-duration:1s]" />
          {/* Center brand emblem */}
          <div className="absolute w-7 h-7 rounded-lg bg-blue-600 text-white flex items-center justify-center shadow-xs">
            <Layers className="w-4 h-4" />
          </div>
        </div>

        <div className="space-y-1">
          <h4 className="text-sm font-bold text-slate-900 tracking-tight">
            Loading Research Workspace
          </h4>
          <p className="text-xs font-mono text-slate-500">
            Calibrating Multi-Agent Research Topology...
          </p>
        </div>
      </div>
    </div>
  );
};
