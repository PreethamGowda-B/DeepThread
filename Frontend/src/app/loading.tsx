'use client';

import React from 'react';
import { Layers } from 'lucide-react';

export default function Loading() {
  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed inset-0 z-[9999] bg-slate-900/20 backdrop-blur-[2px] flex items-center justify-center p-4 select-none"
    >
      <div className="p-8 rounded-2xl bg-white border border-slate-200 shadow-floating flex flex-col items-center gap-4 text-center max-w-sm w-full mx-auto animate-in zoom-in-95 duration-150">
        <div className="relative flex items-center justify-center">
          <div className="w-16 h-16 rounded-full border-2 border-blue-500/20 border-t-blue-600 animate-spin" />
          <div className="absolute w-10 h-10 rounded-full border-2 border-indigo-500/20 border-b-indigo-600 animate-spin [animation-direction:reverse] [animation-duration:1s]" />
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
}
