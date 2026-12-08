"use client";

import React from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/AuthContext";
import { UserRole } from "@/lib/types";
import { UserCheck, Shield, LogOut, Menu } from "lucide-react";

interface AppHeaderProps {
  onToggleNav?: () => void;
}

export const AppHeader: React.FC<AppHeaderProps> = ({ onToggleNav }) => {
  const { user, role, logout } = useAuth();
  const router = useRouter();

  const roleLabels: Record<UserRole, string> = {
    STATE_ADMIN: "State Health Administrator",
    STATE_HEALTH_OFFICER: "State Health Officer",
    DHO: "District Health Officer (DHO)",
    THO: "Taluk Health Officer (THO)",
    PHC_MO: "PHC Medical Officer",
    MMU_COORDINATOR: "MMU Fleet Coordinator",
    SYS_ADMIN: "System Administrator",
  };

  return (
    <header className="bg-dark-bg text-white border-b border-dark-cardBorder sticky top-0 z-40 px-3 sm:px-6 py-3 shadow-md w-full">
      <div className="w-full flex items-center justify-between gap-2 min-w-0">
        <div className="flex items-center space-x-2 sm:space-x-3 min-w-0">
          {onToggleNav && (
            <button
              type="button"
              aria-label="Toggle navigation menu"
              onClick={onToggleNav}
              className="md:hidden p-2 rounded-lg bg-dark-card border border-dark-cardBorder text-slate-300 hover:text-white shrink-0"
            >
              <Menu className="w-4 h-4" />
            </button>
          )}
          <div className="w-8 h-8 sm:w-9 sm:h-9 rounded-full bg-brand-emerald text-dark-bg font-extrabold flex items-center justify-center text-xs sm:text-sm shadow shrink-0">
            KA
          </div>

          <div className="min-w-0">
            <div className="flex items-center space-x-2">
              <h1 className="font-black text-lg sm:text-xl text-white tracking-tight flex items-center">
                <span className="text-brand-emerald">Rural</span>
                <span>Pulse</span>
              </h1>
              <span className="text-xs text-slate-400 font-medium pl-1 hidden md:inline">
                | Karnataka Spatial Health Decision Support
              </span>
            </div>
            <p className="text-[11px] text-slate-400 font-medium hidden sm:block">
              Rural Healthcare Intelligence Platform (Human-in-the-Loop Decision Support)
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-2 sm:space-x-3 shrink-0">
          {user && (
            <div className="hidden lg:flex items-center space-x-2 bg-dark-card px-3.5 py-1.5 rounded-full border border-dark-cardBorder text-xs">
              <UserCheck className="w-3.5 h-3.5 text-brand-emerald" />
              <span className="font-bold text-white">
                {user.full_name}
              </span>
              <span className="text-slate-400 font-mono text-[10px]">
                ({role ? roleLabels[role] : ""})
              </span>
            </div>
          )}

          {user?.is_demo && (
            <div className="hidden sm:flex items-center space-x-1 bg-amber-950/70 px-2.5 py-1 rounded-full border border-amber-800 text-[10px] text-amber-300 font-mono font-bold">
              <Shield className="w-3 h-3" />
              <span>DEMO MODE</span>
            </div>
          )}

          <button
            onClick={async () => {
              await logout();
              router.push("/");
            }}
            className="flex items-center space-x-1.5 bg-rose-950/80 hover:bg-rose-900 text-rose-300 px-2.5 sm:px-3 py-1.5 rounded-full border border-rose-800 text-xs font-bold transition cursor-pointer whitespace-nowrap"
          >
            <LogOut className="w-3.5 h-3.5 text-rose-400 shrink-0" />
            <span>Log Out</span>
          </button>
        </div>
      </div>
    </header>
  );
};
