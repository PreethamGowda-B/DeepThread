'use client';

import React, { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useResearch } from '@/context/ResearchContext';
import { NAV_ITEMS } from './Navigation';
import { Menu, X, PlusCircle, Layers } from 'lucide-react';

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
      <header className="h-15 bg-white/80 backdrop-blur-xl border-b border-slate-200/80 px-4 md:px-8 py-3 flex items-center justify-between sticky top-0 z-30">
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
            <span className="font-semibold text-slate-900 font-sans text-sm tracking-tight">
              {currentNav.label}
            </span>
          </div>
        </div>

        {/* Right Action Bar */}
        <div className="flex items-center gap-3">
          {activeRun && (
            <div className="hidden lg:flex items-center gap-2.5 px-3 py-1.5 rounded-full bg-slate-100/80 border border-slate-200/80 text-xs font-mono">
              <span className="text-slate-400">SESSION</span>
              <span className="font-semibold text-slate-800">{activeRun.id}</span>
              <span className="w-1 h-1 rounded-full bg-slate-300" />
              <span className="capitalize text-indigo-700 font-semibold bg-indigo-50 px-2 py-0.5 rounded-full border border-indigo-200/70">
                {activeRun.currentStage.replace(/_/g, ' ')}
              </span>
            </div>
          )}

          <Link
            href="/new"
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white text-xs font-semibold transition-all shadow-sm shadow-indigo-600/20"
          >
            <PlusCircle className="w-3.5 h-3.5" />
            <span>New Research</span>
          </Link>
        </div>
      </header>

      {/* Mobile Drawer Overlay */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-950/50 backdrop-blur-sm md:hidden"
          onClick={() => setMobileMenuOpen(false)}
        >
          <div
            className="w-72 bg-slate-950 text-slate-100 h-full shadow-2xl flex flex-col p-5 border-r border-white/10"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between pb-4 border-b border-white/10">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-xl bg-gradient-to-br from-blue-500 to-indigo-600 text-white flex items-center justify-center font-bold text-xs">
                  <Layers className="w-4 h-4" />
                </div>
                <span className="font-bold text-sm text-white">DeepThread</span>
              </div>
              <button
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close menu"
                className="p-1 rounded text-slate-400 hover:text-white"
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
                    className={`flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-xs font-medium transition-colors ${
                      isActive
                        ? 'bg-indigo-600/20 text-white font-semibold border border-indigo-400/30'
                        : 'text-slate-400 hover:bg-white/5 hover:text-white'
                    }`}
                  >
                    <Icon className={`w-4 h-4 ${isActive ? 'text-indigo-400' : 'text-slate-500'}`} />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </nav>

            <div className="pt-4 border-t border-white/10 text-[11px] text-slate-500 font-mono">
              Multi-Agent Research Studio
            </div>
          </div>
        </div>
      )}
    </>
  );
};
