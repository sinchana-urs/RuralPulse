"use client";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { apiService } from "@/lib/api";
import { useAuth } from "@/lib/AuthContext";
import { Utensils } from "lucide-react";
import { RoleGuard } from "@/components/shell/RoleGuard";

export default function NutritionPage() {
  const { selectedDistrict, selectedTaluk } = useAuth();

  const { data, isLoading } = useQuery({
    queryKey: ["nutritionSummary", selectedDistrict, selectedTaluk],
    queryFn: () => apiService.getNutritionSummary(selectedDistrict, selectedTaluk),
  });

  return (
    <RoleGuard allowedRoles={["STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO", "PHC_MO"]}>
      <div className="space-y-6">
        <div className="bg-dark-card p-6 rounded-2xl border border-dark-cardBorder shadow-md">
          <div className="flex items-center space-x-2 text-amber-400 text-xs font-bold uppercase tracking-wider mb-1">
            <Utensils className="w-4 h-4" />
            <span>ANGANWADI NUTRITION SURVEILLANCE (DATABASE-DRIVEN)</span>
          </div>
          <h1 className="text-2xl font-bold text-white">Malnutrition & Poshan Baseline Surveillance</h1>
          <p className="text-xs text-slate-400 mt-1">
            {data?.data_source || "Querying anganwadi_nutrition table for authorized jurisdiction..."}
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div className="bg-dark-card p-5 rounded-2xl border border-dark-cardBorder space-y-1">
            <span className="text-xs font-bold text-slate-400 uppercase">Anganwadi Centres</span>
            <div className="text-2xl font-black font-mono text-white">
              {isLoading ? "..." : data?.total_centers?.toLocaleString() ?? 0}
            </div>
          </div>

          <div className="bg-dark-card p-5 rounded-2xl border border-dark-cardBorder space-y-1">
            <span className="text-xs font-bold text-slate-400 uppercase">Screened Children</span>
            <div className="text-2xl font-black font-mono text-white">
              {isLoading ? "..." : data?.children_screened?.toLocaleString() ?? 0}
            </div>
          </div>

          <div className="bg-dark-card p-5 rounded-2xl border border-rose-950/80 space-y-1">
            <span className="text-xs font-bold text-rose-400 uppercase">Severe Malnutrition (SAM)</span>
            <div className="text-2xl font-black font-mono text-rose-400">
              {isLoading ? "..." : `${data?.sam_cases?.toLocaleString() ?? 0} Cases`}
            </div>
          </div>

          <div className="bg-dark-card p-5 rounded-2xl border border-amber-950/80 space-y-1">
            <span className="text-xs font-bold text-amber-400 uppercase">Moderate Malnutrition (MAM)</span>
            <div className="text-2xl font-black font-mono text-amber-400">
              {isLoading ? "..." : `${data?.mam_cases?.toLocaleString() ?? 0} Cases`}
            </div>
          </div>
        </div>

        <div className="bg-dark-card border border-dark-cardBorder rounded-2xl shadow-md overflow-hidden">
          <div className="p-4 bg-dark-inset border-b border-dark-insetBorder text-xs font-bold text-white uppercase">
            Priority Anganwadi Centres by SAM / MAM Caseload (Top 50 in Scope)
          </div>
          <div className="overflow-x-auto max-h-[420px]">
            <table className="w-full text-left text-xs">
              <thead className="bg-dark-inset text-slate-300 font-bold border-b border-dark-insetBorder uppercase sticky top-0">
                <tr>
                  <th className="p-3">Centre ID</th>
                  <th className="p-3">Centre Name</th>
                  <th className="p-3">Village / Taluk</th>
                  <th className="p-3">Screened</th>
                  <th className="p-3">SAM</th>
                  <th className="p-3">MAM</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-insetBorder text-slate-200">
                {data?.centers?.map((c: any) => (
                  <tr key={c.anganwadi_id} className="hover:bg-dark-inset/50">
                    <td className="p-3 font-mono text-slate-400">{c.anganwadi_id}</td>
                    <td className="p-3 font-bold text-white">{c.anganwadi_name}</td>
                    <td className="p-3 text-slate-300">{c.village_name} ({c.taluk_name || "N/A"})</td>
                    <td className="p-3 font-mono">{c.children_screened}</td>
                    <td className="p-3 font-mono font-bold text-rose-400">{c.sam_cases}</td>
                    <td className="p-3 font-mono font-bold text-amber-400">{c.mam_cases}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </RoleGuard>
  );
}
