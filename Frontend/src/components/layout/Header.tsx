'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useResearch } from '@/context/ResearchContext';
import { NAV_ITEMS } from './Navigation';
import { Menu, X, PlusCircle, Layers, ShieldCheck, Activity } from 'lucide-react';

export const AppHeader: React.FC = () => {
  const pathname = usePathname();
  const { activeRun } = useResearch();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const currentNav = NAV_ITEMS.find((item) => item.href === pathname) || {
    label: 'DeepThread',
    href: '/',
  };

  return (
    <>
      <header className="h-14 bg-white/95 backdrop-blur-md border-b border-slate-200/90 px-4 md:px-6 flex items-center justify-between sticky top-0 z-30">
        <div className="flex items-center gap-3">
          {/* Mobile menu toggle */}
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            aria-label={mobileMenuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            className="md:hidden p-1.5 rounded-lg text-slate-600 hover:text-slate-900 hover:bg-slate-100 transition-colors"
          >
            {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>

          {/* Breadcrumb Hierarchy */}
          <div className="flex items-center gap-2 font-mono text-xs">
            <span className="hidden sm:inline-block text-slate-400">DeepThread</span>
            <span className="hidden sm:inline-block text-slate-300">/</span>
            <span className="font-bold text-slate-900 font-sans text-sm tracking-tight">{currentNav.label}</span>
          </div>
        </div>

        {/* Right Action Bar */}
        <div className="flex items-center gap-3">
          {activeRun && (
            <div className="hidden lg:flex items-center gap-2 px-3 py-1 rounded-full bg-slate-50 border border-slate-200 text-xs font-mono">
              <span className="text-slate-400">SESSION:</span>
              <span className="font-bold text-slate-900">{activeRun.id}</span>
              <span className="w-1.5 h-1.5 rounded-full bg-slate-300 mx-0.5" />
              <span className="capitalize text-blue-700 font-bold bg-blue-50 px-1.5 py-0.2 rounded border border-blue-200/60">
                {activeRun.currentStage.replace('_', ' ')}
              </span>
            </div>
          )}

          <Link
            href="/new"
            className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-bold transition-all shadow-xs"
          >
            <PlusCircle className="w-3.5 h-3.5" />
            <span>New Research</span>
          </Link>
        </div>
      </header>

      {/* Mobile Drawer Overlay */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-950/30 backdrop-blur-sm md:hidden"
          onClick={() => setMobileMenuOpen(false)}
        >
          <div
            className="w-64 bg-white h-full shadow-2xl flex flex-col p-5 animate-in slide-in-from-left duration-200"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between pb-4 border-b border-slate-100">
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded-lg bg-blue-600 text-white flex items-center justify-center font-bold text-xs">
                  <Layers className="w-3.5 h-3.5" />
                </div>
                <span className="font-bold text-sm text-slate-900">DeepThread</span>
              </div>
              <button
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close menu"
                className="p-1 rounded text-slate-400 hover:text-slate-800"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <nav className="mt-4 space-y-1 flex-1 overflow-y-auto">
              {NAV_ITEMS.map((item) => {
                const isActive = pathname === item.href;
                const Icon = item.icon;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileMenuOpen(false)}
                    className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-xs font-medium transition-colors ${
                      isActive
                        ? 'bg-blue-50 text-blue-700 font-bold border border-blue-200/60'
                        : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                    }`}
                  >
                    <Icon className="w-4 h-4 text-slate-500" />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </nav>

            <div className="pt-4 border-t border-slate-100 text-[11px] text-slate-400 font-mono">
              Multi-Agent Research System
            </div>
          </div>
        </div>
      )}
    </>
  );
};
