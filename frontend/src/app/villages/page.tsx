"use client";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiService } from "@/lib/api";
import { useAuth } from "@/lib/AuthContext";
import { VulnerabilityBadge } from "@/components/village/VulnerabilityBadge";
import { VillageProfileDrawer } from "@/components/village/VillageProfileDrawer";
import { Search, Home, ChevronLeft, ChevronRight, Eye } from "lucide-react";
import { RoleGuard } from "@/components/shell/RoleGuard";

export default function VillagesPage() {
  const { selectedDistrict, selectedTaluk } = useAuth();
  const [search, setSearch] = useState("");
  const [riskLevel, setRiskLevel] = useState<string>("");
  const [page, setPage] = useState(0);
  const [selectedVillageCode, setSelectedVillageCode] = useState<number | null>(null);

  const limit = 25;

  const { data: villages, isLoading, isError, refetch } = useQuery({
    queryKey: ["villagesList", selectedDistrict, selectedTaluk, search, riskLevel, page],
    queryFn: () =>
      apiService.getVillages({
        district_code: selectedDistrict,
        taluk_code: selectedTaluk,
        risk_level: riskLevel || undefined,
        search: search || undefined,
        limit,
        offset: page * limit,
      }),
  });

  return (
    <RoleGuard allowedRoles={["STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO", "PHC_MO", "MMU_COORDINATOR"]}>
      <div className="space-y-6">
        <div className="bg-dark-card p-6 rounded-2xl border border-dark-cardBorder shadow-md flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2 text-brand-emerald text-xs font-bold uppercase tracking-wider mb-1">
              <Home className="w-4 h-4" />
              <span>LGD ADMINISTRATIVE MASTER DIRECTORY</span>
            </div>
            <h1 className="text-2xl font-bold text-white">Karnataka Rural Village Directory</h1>
            <p className="text-xs text-slate-400 mt-1">
              Paginated searchable index across authorized district/taluk jurisdictions.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3 w-full md:w-auto">
            <div className="relative flex-1 md:w-64">
              <Search className="w-4 h-4 text-slate-500 absolute left-3 top-2.5" />
              <input
                type="text"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(0);
                }}
                placeholder="Search village name..."
                className="w-full pl-9 pr-4 py-2 text-xs bg-dark-inset border border-dark-insetBorder rounded-xl text-white"
              />
            </div>

            <select
              value={riskLevel}
              onChange={(e) => {
                setRiskLevel(e.target.value);
                setPage(0);
              }}
              className="text-xs bg-dark-inset border border-dark-insetBorder rounded-xl px-3 py-2 text-slate-200 font-semibold"
            >
              <option value="">All Risk Tiers</option>
              <option value="CRITICAL">Critical (70–100)</option>
              <option value="HIGH">High (50–69)</option>
              <option value="MEDIUM">Medium (30–49)</option>
              <option value="LOW">Low (0–29)</option>
            </select>
          </div>
        </div>

        <div className="bg-dark-card border border-dark-cardBorder rounded-2xl shadow-md overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-dark-inset text-slate-300 font-bold border-b border-dark-insetBorder uppercase">
                <tr>
                  <th className="p-3.5">LGD Code</th>
                  <th className="p-3.5">Village Name</th>
                  <th className="p-3.5">Taluk</th>
                  <th className="p-3.5">District</th>
                  <th className="p-3.5">Population</th>
                  <th className="p-3.5">Score</th>
                  <th className="p-3.5 text-right">Profile</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-insetBorder text-slate-200">
                {isLoading ? (
                  <tr><td colSpan={7} className="p-8 text-center text-slate-400">Loading villages...</td></tr>
                ) : isError ? (
                  <tr>
                    <td colSpan={7} className="p-8 text-center text-rose-300 space-y-2">
                      <div>Unable to fetch villages from API.</div>
                      <button onClick={() => refetch()} className="px-3 py-1 bg-rose-900 hover:bg-rose-800 rounded text-white font-bold">
                        Retry
                      </button>
                    </td>
                  </tr>
                ) : villages && villages.length > 0 ? (
                  villages.map((v) => (
                    <tr key={v.village_code} className="hover:bg-dark-inset/50">
                      <td className="p-3.5 font-mono text-slate-400">{v.village_code}</td>
                      <td className="p-3.5 font-bold text-white">{v.village_name}</td>
                      <td className="p-3.5">{v.taluk_name}</td>
                      <td className="p-3.5">{v.district_name}</td>
                      <td className="p-3.5 font-mono">{v.population.toLocaleString()}</td>
                      <td className="p-3.5"><VulnerabilityBadge score={v.vulnerability_score} riskLevel={v.risk_level} size="sm" /></td>
                      <td className="p-3.5 text-right">
                        <button
                          onClick={() => setSelectedVillageCode(v.village_code)}
                          className="px-3 py-1.5 bg-dark-inset hover:bg-brand-emerald hover:text-dark-bg text-slate-200 font-bold rounded-lg border border-dark-insetBorder inline-flex items-center space-x-1"
                        >
                          <Eye className="w-3.5 h-3.5" />
                          <span>Inspect</span>
                        </button>
                      </td>
                    </tr>
                  ))
                ) : (
                  <tr><td colSpan={7} className="p-8 text-center text-slate-400">No villages found.</td></tr>
                )}
              </tbody>
            </table>
          </div>

          <div className="bg-dark-inset p-4 border-t border-dark-insetBorder flex items-center justify-between text-xs">
            <span className="text-slate-400">Page {page + 1} (25 villages/page)</span>
            <div className="flex items-center space-x-2">
              <button disabled={page === 0} onClick={() => setPage((p) => Math.max(0, p - 1))} className="p-1.5 rounded-lg border border-dark-insetBorder bg-dark-card disabled:opacity-50">
                <ChevronLeft className="w-4 h-4" />
              </button>
              <button disabled={!villages || villages.length < limit} onClick={() => setPage((p) => p + 1)} className="p-1.5 rounded-lg border border-dark-insetBorder bg-dark-card disabled:opacity-50">
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>

        <VillageProfileDrawer villageCode={selectedVillageCode} onClose={() => setSelectedVillageCode(null)} />
      </div>
    </RoleGuard>
  );
}
