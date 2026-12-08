"use client";

import React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  Map,
  Building2,
  Truck,
  AlertTriangle,
  BarChart3,
  Database,
  Shield,
  Cpu,
  Home,
  Utensils,
  Package,
  X,
} from "lucide-react";
import { useAuth } from "@/lib/AuthContext";
import { UserRole } from "@/lib/types";

interface SidebarProps {
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ mobileOpen = false, onCloseMobile }) => {
  const pathname = usePathname();
  const { role, user } = useAuth();

  const roleNavItems: Record<UserRole, Array<{ name: string; href: string; icon: any }>> = {
    STATE_ADMIN: [
      { name: "Executive Dashboard", href: "/dashboard", icon: LayoutDashboard },
      { name: "Map Intelligence", href: "/map", icon: Map },
      { name: "LGD Village Directory", href: "/villages", icon: Home },
      { name: "Health Facilities", href: "/facilities", icon: Building2 },
      { name: "Decision Support Plans", href: "/recommendations", icon: Cpu },
      { name: "MMU Fleet Oversight", href: "/mmu", icon: Truck },
      { name: "Alert Manager", href: "/alerts", icon: AlertTriangle },
      { name: "Poshan Nutrition", href: "/nutrition", icon: Utensils },
      { name: "Analytics & Reports", href: "/reports", icon: BarChart3 },
      { name: "External Integrations", href: "/resources", icon: Package },
      { name: "Data Management", href: "/data-sources", icon: Database },
      { name: "User Admin & Audit Ledger", href: "/admin", icon: Shield },
    ],
    STATE_HEALTH_OFFICER: [
      { name: "Executive Dashboard", href: "/dashboard", icon: LayoutDashboard },
      { name: "Map Intelligence", href: "/map", icon: Map },
      { name: "LGD Village Directory", href: "/villages", icon: Home },
      { name: "Health Facilities", href: "/facilities", icon: Building2 },
      { name: "Decision Support Plans", href: "/recommendations", icon: Cpu },
      { name: "MMU Fleet Oversight", href: "/mmu", icon: Truck },
      { name: "Alert Manager", href: "/alerts", icon: AlertTriangle },
      { name: "Poshan Nutrition", href: "/nutrition", icon: Utensils },
      { name: "External Integrations", href: "/resources", icon: Package },
      { name: "Reports", href: "/reports", icon: BarChart3 },
    ],
    DHO: [
      { name: "District Dashboard", href: "/dashboard", icon: LayoutDashboard },
      { name: "Map Intelligence", href: "/map", icon: Map },
      { name: "Village Directory", href: "/villages", icon: Home },
      { name: "Health Facilities", href: "/facilities", icon: Building2 },
      { name: "Decision Support Plans", href: "/recommendations", icon: Cpu },
      { name: "MMU Dispatch", href: "/mmu", icon: Truck },
      { name: "Alert Manager", href: "/alerts", icon: AlertTriangle },
      { name: "Poshan Nutrition", href: "/nutrition", icon: Utensils },
      { name: "External Integrations", href: "/resources", icon: Package },
      { name: "DHO Reports", href: "/reports", icon: BarChart3 },
    ],
    THO: [
      { name: "Taluk Dashboard", href: "/dashboard", icon: LayoutDashboard },
      { name: "Map Intelligence", href: "/map", icon: Map },
      { name: "Taluk Villages", href: "/villages", icon: Home },
      { name: "Taluk Facilities", href: "/facilities", icon: Building2 },
      { name: "Action Plan Review", href: "/recommendations", icon: Cpu },
      { name: "MMU Coordination", href: "/mmu", icon: Truck },
      { name: "Alert Manager", href: "/alerts", icon: AlertTriangle },
      { name: "Poshan Nutrition", href: "/nutrition", icon: Utensils },
      { name: "External Integrations", href: "/resources", icon: Package },
      { name: "Taluk Reports", href: "/reports", icon: BarChart3 },
    ],
    PHC_MO: [
      { name: "Catchment Villages", href: "/villages", icon: Home },
      { name: "Catchment Map", href: "/map", icon: Map },
      { name: "PHC Facility Profile", href: "/facilities", icon: Building2 },
      { name: "Anganwadi Nutrition", href: "/nutrition", icon: Utensils },
      { name: "Local Alerts", href: "/alerts", icon: AlertTriangle },
    ],
    MMU_COORDINATOR: [
      { name: "MMU Fleet Operations", href: "/mmu", icon: Truck },
      { name: "Map Intelligence", href: "/map", icon: Map },
      { name: "Village Directory", href: "/villages", icon: Home },
      { name: "Action Plans (Read-Only)", href: "/recommendations", icon: Cpu },
      { name: "Alert Manager", href: "/alerts", icon: AlertTriangle },
      { name: "Logistics & External APIs", href: "/resources", icon: Package },
    ],
    SYS_ADMIN: [
      { name: "User Admin & Audit Ledger", href: "/admin", icon: Shield },
      { name: "Data Governance & Import", href: "/data-sources", icon: Database },
      { name: "External Integrations", href: "/resources", icon: Package },
      { name: "Audit Reports", href: "/reports", icon: BarChart3 },
    ],
  };

  const navItems = role ? roleNavItems[role] || [] : [];

  const scopeLabel =
    user?.district_code && user?.taluk_code
      ? `District ${user.district_code} / Taluk ${user.taluk_code}`
      : user?.district_code
      ? `District Code: ${user.district_code}`
      : "Statewide (All 31 Districts)";

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 md:hidden"
          onClick={onCloseMobile}
        />
      )}
      <aside
        className={`${
          mobileOpen ? "fixed inset-y-0 left-0 z-50 flex" : "hidden"
        } md:static md:flex w-64 bg-dark-sidebar text-slate-300 min-h-[calc(100vh-4rem)] border-r border-dark-cardBorder flex-col justify-between p-4 shrink-0 overflow-y-auto`}
      >
        <div className="space-y-1">
          <div className="px-3 py-2 flex items-center justify-between text-[10px] font-bold text-slate-500 uppercase tracking-widest">
            <span>{role ? role.replace(/_/g, " ") : "NAVIGATION"}</span>
            {mobileOpen && onCloseMobile && (
              <button
                type="button"
                aria-label="Close navigation menu"
                onClick={onCloseMobile}
                className="md:hidden p-1 text-slate-400 hover:text-white"
              >
                <X className="w-4 h-4" />
              </button>
            )}
          </div>

          {navItems.map((item) => {
            const isActive = pathname === item.href || pathname?.startsWith(item.href + "/");
            const Icon = item.icon;

            return (
              <Link
                key={item.name}
                href={item.href}
                onClick={onCloseMobile}
                className={`flex items-center space-x-3 px-3.5 py-2.5 rounded-xl text-xs font-medium transition ${
                  isActive
                    ? "bg-emerald-950/70 text-brand-emerald border border-emerald-800/80 font-bold shadow-sm"
                    : "text-slate-400 hover:bg-dark-card hover:text-white"
                }`}
              >
                <Icon className={`w-4 h-4 ${isActive ? "text-brand-emerald" : "text-slate-400"}`} />
                <span>{item.name}</span>
              </Link>
            );
          })}
        </div>

        <div className="space-y-3 pt-4">
          <div className="bg-dark-card border border-dark-cardBorder rounded-xl p-4 space-y-2 relative">
            <span className="text-[10px] text-slate-500 font-semibold block uppercase tracking-wider">
              Jurisdiction Context
            </span>
            <h4 className="text-xs font-bold text-white">{role?.replace(/_/g, " ") || "Unauthenticated"}</h4>

            <div className="pt-1">
              <span className="bg-emerald-950/80 text-brand-emerald text-[10px] font-bold px-2 py-0.5 rounded-full border border-emerald-800 font-mono">
                {scopeLabel}
              </span>
            </div>

            {user?.is_demo && (
              <p className="text-[10px] text-amber-400 font-mono pt-1">DEMO ACCOUNT (NON-PRODUCTION)</p>
            )}
          </div>
        </div>
      </aside>
    </>
  );
};
