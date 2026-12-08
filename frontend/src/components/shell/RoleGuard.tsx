"use client";

import React from "react";
import { useAuth } from "@/lib/AuthContext";
import { UserRole } from "@/lib/types";
import { ShieldAlert, ArrowLeft, LogIn } from "lucide-react";
import Link from "next/link";

interface RoleGuardProps {
  allowedRoles: UserRole[];
  children: React.ReactNode;
}

const defaultRoutes: Record<UserRole, string> = {
  STATE_ADMIN: "/dashboard",
  STATE_HEALTH_OFFICER: "/dashboard",
  DHO: "/dashboard",
  THO: "/dashboard",
  PHC_MO: "/villages",
  MMU_COORDINATOR: "/mmu",
  SYS_ADMIN: "/admin",
};

const roleLabels: Record<UserRole, string> = {
  STATE_ADMIN: "State Health Administrator",
  STATE_HEALTH_OFFICER: "State Health Officer",
  DHO: "District Health Officer (DHO)",
  THO: "Taluk Health Officer (THO)",
  PHC_MO: "PHC Medical Officer",
  MMU_COORDINATOR: "MMU Fleet Coordinator",
  SYS_ADMIN: "System Administrator",
};

export const RoleGuard: React.FC<RoleGuardProps> = ({ allowedRoles, children }) => {
  const { role, token, authLoading } = useAuth();

  if (authLoading) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center p-6 text-slate-400 text-xs font-mono">
        Verifying authenticated session & RBAC permissions...
      </div>
    );
  }

  if (!token || !role) {
    return (
      <div className="min-h-[60vh] flex items-center justify-center p-6">
        <div className="bg-dark-card border border-dark-cardBorder rounded-2xl p-8 max-w-md w-full text-center space-y-4 shadow-2xl">
          <ShieldAlert className="w-10 h-10 text-amber-400 mx-auto" />
          <h2 className="text-lg font-bold text-white">Authentication Required</h2>
          <p className="text-xs text-slate-300">Please sign in with an authorized account to access RuralPulse.</p>
          <Link
            href="/"
            className="inline-flex items-center space-x-2 px-5 py-2.5 bg-brand-emerald hover:bg-emerald-400 text-dark-bg font-extrabold text-xs rounded-xl shadow transition"
          >
            <LogIn className="w-4 h-4" />
            <span>Go to Login Portal</span>
          </Link>
        </div>
      </div>
    );
  }

  if (!allowedRoles.includes(role)) {
    const homeRoute = defaultRoutes[role] || "/dashboard";
    return (
      <div className="min-h-[60vh] flex items-center justify-center p-6">
        <div className="bg-dark-card border border-rose-950/80 rounded-2xl p-8 max-w-lg w-full text-center space-y-4 shadow-2xl">
          <div className="w-12 h-12 rounded-full bg-rose-950/80 border border-rose-800 text-rose-400 flex items-center justify-center mx-auto">
            <ShieldAlert className="w-6 h-6" />
          </div>
          <h2 className="text-xl font-bold text-white">Access Restricted by RBAC Policy</h2>
          <p className="text-xs text-slate-300">
            Your authenticated role <strong className="text-rose-400 font-mono">[{roleLabels[role] || role}]</strong> is scoped to specific operational workflows. System Administrators cannot approve clinical interventions.
          </p>
          <div className="pt-2">
            <Link
              href={homeRoute}
              className="inline-flex items-center space-x-2 px-5 py-2.5 bg-brand-emerald hover:bg-emerald-400 text-dark-bg font-extrabold text-xs rounded-xl shadow transition cursor-pointer"
            >
              <ArrowLeft className="w-4 h-4" />
              <span>Return to Authorized Home</span>
            </Link>
          </div>
        </div>
      </div>
    );
  }

  return <>{children}</>;
};
