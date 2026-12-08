"use client";

export const dynamic = "force-dynamic";

import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { apiService } from "@/lib/api";
import { useAuth } from "@/lib/AuthContext";
import { VulnerabilityBadge } from "@/components/village/VulnerabilityBadge";
import { VillageProfileDrawer } from "@/components/village/VillageProfileDrawer";
import {
  ShieldAlert,
  Truck,
  Home,
  Cpu,
  MapPin,
  ChevronRight,
  FileSpreadsheet,
  Layers,
  Building2,
  Database,
  Filter,
} from "lucide-react";
import Link from "next/link";
import { RoleGuard } from "@/components/shell/RoleGuard";

export default function DashboardPage() {
  const { role, selectedDistrict, selectedTaluk } = useAuth();
  const [filterDistrict, setFilterDistrict] = useState<number | undefined>(selectedDistrict);
  const [filterTaluk, setFilterTaluk] = useState<number | undefined>(selectedTaluk);
  const [selectedVillageCode, setSelectedVillageCode] = useState<number | null>(null);

  const effectiveDistrict = selectedDistrict ?? filterDistrict;
  const effectiveTaluk = selectedTaluk ?? filterTaluk;

  const { data: kpis, isLoading: kpisLoading, isError: kpisError, refetch: refetchKpis } = useQuery({
    queryKey: ["kpis", effectiveDistrict, effectiveTaluk],
    queryFn: () => apiService.getKPIs(effectiveDistrict, effectiveTaluk),
  });

  const { data: districts, isLoading: districtsLoading } = useQuery({
    queryKey: ["districts"],
    queryFn: () => apiService.getDistricts(),
  });

  const { data: taluks, isLoading: taluksLoading } = useQuery({
    queryKey: ["taluks", effectiveDistrict],
    queryFn: () => apiService.getTaluks(effectiveDistrict),
    enabled: Boolean(effectiveDistrict),
  });

  const { data: highRiskVillages, isLoading: villagesLoading } = useQuery({
    queryKey: ["highRiskVillages", effectiveDistrict, effectiveTaluk],
    queryFn: () =>
      apiService.getVillages({
        district_code: effectiveDistrict,
        taluk_code: effectiveTaluk,
        limit: 10,
      }),
  });

  const isDistrictLocked = selectedDistrict !== undefined;
  const isTalukLocked = selectedTaluk !== undefined;

  return (
    <RoleGuard allowedRoles={["STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO"]}>
      <div className="space-y-6">
        <div className="bg-dark-card text-white p-6 rounded-2xl shadow-lg border border-dark-cardBorder flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2 text-brand-emerald text-xs font-mono mb-1">
              <Layers className="w-3.5 h-3.5" />
              <span>DECISION SUPPORT OVERVIEW • ROLE: {role?.replace(/_/g, " ")}</span>
            </div>
            <h1 className="text-2xl font-bold text-white">
              {effectiveTaluk
                ? `Taluk Health Intelligence (Taluk ${effectiveTaluk})`
                : effectiveDistrict
                ? `District Health Intelligence (District ${effectiveDistrict})`
                : "Karnataka Statewide Health Intelligence Dashboard"}
            </h1>
            <p className="text-xs text-slate-400 mt-1">
              Live database telemetry: {kpis ? `${kpis.total_villages.toLocaleString()} villages across ${kpis.total_districts} districts & ${kpis.total_taluks} taluks` : "Loading spatial coverage..."}
            </p>
          </div>

          <div className="flex items-center space-x-3">
            <Link
              href="/map"
              className="px-4 py-2 bg-emerald-950/80 border border-brand-emeraldBorder text-brand-emerald hover:bg-emerald-900 text-xs font-bold rounded-xl transition flex items-center space-x-1.5 shadow"
            >
              <MapPin className="w-4 h-4" />
              <span>Open Map Intelligence</span>
            </Link>
            <Link
              href="/reports"
              className="px-4 py-2 bg-dark-inset text-slate-300 border border-dark-insetBorder hover:text-white text-xs font-bold rounded-xl transition flex items-center space-x-1.5"
            >
              <FileSpreadsheet className="w-4 h-4" />
              <span>Generate Report</span>
            </Link>
          </div>
        </div>

        {/* Jurisdiction & Drill-Down Filter Bar */}
        <div className="bg-dark-card p-4 rounded-2xl border border-dark-cardBorder flex flex-wrap items-center justify-between gap-4 text-xs">
          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center space-x-1.5 text-slate-300 font-bold">
              <Filter className="w-3.5 h-3.5 text-brand-emerald" />
              <span>Jurisdiction Filter:</span>
            </div>
            <select
              disabled={isDistrictLocked}
              value={effectiveDistrict ?? ""}
              onChange={(e) => {
                const val = e.target.value ? Number(e.target.value) : undefined;
                setFilterDistrict(val);
                setFilterTaluk(undefined);
              }}
              className="bg-dark-inset border border-dark-insetBorder text-white rounded-xl px-3 py-1.5 font-semibold disabled:opacity-60"
            >
              {!isDistrictLocked && <option value="">All 31 Districts (Karnataka)</option>}
              {districts?.map((d) => (
                <option key={d.district_code} value={d.district_code}>
                  {d.district_name} ({d.total_villages} villages)
                </option>
              ))}
            </select>

            <select
              disabled={isTalukLocked || !effectiveDistrict}
              value={effectiveTaluk ?? ""}
              onChange={(e) => setFilterTaluk(e.target.value ? Number(e.target.value) : undefined)}
              className="bg-dark-inset border border-dark-insetBorder text-white rounded-xl px-3 py-1.5 font-semibold disabled:opacity-60"
            >
              {!isTalukLocked && <option value="">All Taluks in Scope</option>}
              {taluks?.map((t) => (
                <option key={t.taluk_code} value={t.taluk_code}>
                  {t.taluk_name} ({t.total_villages} villages)
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center space-x-4 text-[11px] font-mono text-slate-400">
            <span className="flex items-center space-x-1">
              <Database className="w-3.5 h-3.5 text-brand-emerald" />
              <span>Completeness: <strong className="text-white">{kpis?.avg_data_completeness_pct ?? "..."}%</strong></span>
            </span>
            <span>
              Last Scored: <strong className="text-slate-200">{kpis?.last_scored_at ? new Date(kpis.last_scored_at).toLocaleDateString() : "Pending"}</strong>
            </span>
          </div>
        </div>

        {/* API Error Alert */}
        {kpisError && (
          <div className="bg-rose-950/80 border border-rose-800 text-rose-200 p-4 rounded-2xl flex items-center justify-between text-xs">
            <span>Unable to load KPI telemetry from backend API. Verify FastAPI service status and session token.</span>
            <button onClick={() => refetchKpis()} className="px-3 py-1 bg-rose-800 hover:bg-rose-700 rounded-lg font-bold text-white">
              Retry
            </button>
          </div>
        )}

        {/* KPI Cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="bg-dark-card p-5 rounded-2xl border border-dark-cardBorder shadow-sm space-y-2">
            <div className="flex items-center justify-between text-slate-400 text-xs font-semibold uppercase">
              <span>Villages Monitored</span>
              <Home className="w-4 h-4 text-slate-500" />
            </div>
            <div className="text-2xl font-black font-mono text-white">
              {kpisLoading ? "..." : kpis?.total_villages.toLocaleString()}
            </div>
            <p className="text-[11px] text-slate-400">
              {kpis?.total_taluks ?? 0} Taluks | Avg Index: <strong className="text-white">{kpis?.avg_vulnerability_score ?? 0}</strong>/100
            </p>
          </div>

          <div className="bg-dark-card p-5 rounded-2xl border border-rose-950/80 shadow-sm space-y-2">
            <div className="flex items-center justify-between text-rose-400 text-xs font-semibold uppercase">
              <span>High & Critical Risk</span>
              <ShieldAlert className="w-4 h-4 text-rose-400" />
            </div>
            <div className="text-2xl font-black font-mono text-rose-400">
              {kpisLoading ? "..." : ((kpis?.high_risk_villages || 0) + (kpis?.critical_villages || 0)).toLocaleString()}
            </div>
            <p className="text-[11px] text-rose-300 font-medium">
              Critical: {kpis?.critical_villages.toLocaleString() ?? 0} | Medium: {kpis?.medium_risk_villages.toLocaleString() ?? 0}
            </p>
          </div>

          <div className="bg-dark-card p-5 rounded-2xl border border-emerald-950/80 shadow-sm space-y-2">
            <div className="flex items-center justify-between text-brand-emerald text-xs font-semibold uppercase">
              <span>Facilities & MMUs</span>
              <Building2 className="w-4 h-4 text-brand-emerald" />
            </div>
            <div className="text-2xl font-black font-mono text-brand-emerald">
              {kpisLoading ? "..." : `${kpis?.total_facilities ?? 0} PHCs`}
            </div>
            <p className="text-[11px] text-emerald-400 font-medium">
              {kpis?.active_mmus ?? 0} MMUs | {kpis?.active_missions ?? 0} Active Missions
            </p>
          </div>

          <div className="bg-dark-card p-5 rounded-2xl border border-amber-950/80 shadow-sm space-y-2">
            <div className="flex items-center justify-between text-amber-400 text-xs font-semibold uppercase">
              <span>Pending Authorizations</span>
              <Cpu className="w-4 h-4 text-amber-400" />
            </div>
            <div className="text-2xl font-black font-mono text-amber-400">
              {kpisLoading ? "..." : kpis?.pending_deployments}
            </div>
            <p className="text-[11px] text-amber-300 font-medium">
              Open Alerts: {kpis?.open_alerts ?? 0} | Officer Review Req.
            </p>
          </div>
        </div>

        {/* District / Taluk Rankings & Priority Villages */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 bg-dark-card border border-dark-cardBorder rounded-2xl p-6 shadow-md space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-bold text-white">
                  {effectiveDistrict ? "Taluk Risk Breakdown" : "District Healthcare Risk Rankings (31 Districts)"}
                </h2>
                <p className="text-xs text-slate-400">Computed from persisted 10-dimensional village scores</p>
              </div>
              <Link href="/map" className="text-xs font-bold text-brand-emerald hover:underline flex items-center space-x-1">
                <span>Inspect on Map</span>
                <ChevronRight className="w-3.5 h-3.5" />
              </Link>
            </div>

            <div className="overflow-x-auto max-h-[420px]">
              <table className="w-full text-left text-xs">
                <thead className="bg-dark-inset text-slate-300 font-bold border-b border-dark-insetBorder uppercase sticky top-0">
                  <tr>
                    <th className="p-3">{effectiveDistrict ? "Taluk Name" : "District Name"}</th>
                    <th className="p-3">Villages</th>
                    <th className="p-3">Critical</th>
                    <th className="p-3">High+Crit</th>
                    <th className="p-3">Avg Score</th>
                    <th className="p-3 text-right">Drill Down</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-dark-insetBorder font-medium text-slate-200">
                  {effectiveDistrict
                    ? taluks?.map((t) => (
                        <tr key={t.taluk_code} className="hover:bg-dark-inset/50 transition">
                          <td className="p-3 font-bold text-white">{t.taluk_name}</td>
                          <td className="p-3 font-mono">{t.total_villages.toLocaleString()}</td>
                          <td className="p-3 font-mono text-rose-400 font-bold">{t.critical_villages}</td>
                          <td className="p-3 font-mono text-amber-400 font-bold">{t.high_risk_villages}</td>
                          <td className="p-3 font-mono font-bold">{t.avg_vulnerability_score}/100</td>
                          <td className="p-3 text-right">
                            <Link
                              href={`/map?district_code=${t.district_code}&taluk_code=${t.taluk_code}`}
                              className="text-brand-emerald font-bold hover:underline"
                            >
                              Map Taluk →
                            </Link>
                          </td>
                        </tr>
                      ))
                    : districts
                        ?.slice()
                        .sort((a, b) => b.avg_vulnerability_score - a.avg_vulnerability_score)
                        .map((d) => (
                          <tr key={d.district_code} className="hover:bg-dark-inset/50 transition">
                            <td className="p-3 font-bold text-white">{d.district_name}</td>
                            <td className="p-3 font-mono text-slate-300">{d.total_villages.toLocaleString()}</td>
                            <td className="p-3 font-mono font-bold text-rose-400">{d.critical_villages}</td>
                            <td className="p-3 font-mono font-bold text-amber-400">{d.high_risk_villages}</td>
                            <td className="p-3 font-mono font-bold text-white">{d.avg_vulnerability_score}/100</td>
                            <td className="p-3 text-right">
                              <Link
                                href={`/map?district_code=${d.district_code}`}
                                className="text-brand-emerald font-bold hover:underline"
                              >
                                Inspect →
                              </Link>
                            </td>
                          </tr>
                        ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="bg-dark-card border border-dark-cardBorder rounded-2xl p-6 shadow-md space-y-4">
            <div className="border-b border-dark-cardBorder pb-3">
              <h2 className="text-base font-bold text-white">Highest Priority Villages</h2>
              <p className="text-xs text-slate-400">Sorted by verified 10-D vulnerability index</p>
            </div>

            <div className="space-y-3 max-h-[420px] overflow-y-auto pr-1">
              {villagesLoading ? (
                <div className="p-8 text-center text-slate-400 text-xs">Loading priority villages...</div>
              ) : highRiskVillages && highRiskVillages.length > 0 ? (
                highRiskVillages.map((v) => (
                  <div
                    key={v.village_code}
                    onClick={() => setSelectedVillageCode(v.village_code)}
                    className="p-3 rounded-xl border border-dark-cardBorder hover:border-brand-emerald transition cursor-pointer bg-dark-inset/50 space-y-1.5"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-sm text-white">{v.village_name}</span>
                      <VulnerabilityBadge score={v.vulnerability_score} riskLevel={v.risk_level} size="sm" />
                    </div>
                    <div className="flex items-center justify-between text-xs text-slate-400">
                      <span>{v.taluk_name}, {v.district_name}</span>
                      <span>Pop: <strong className="text-slate-200">{v.population.toLocaleString()}</strong></span>
                    </div>
                  </div>
                ))
              ) : (
                <div className="p-8 text-center text-slate-400 text-xs">
                  {districtsLoading || taluksLoading ? "Loading jurisdiction rankings..." : "No village vulnerability records found in scope."}
                </div>
              )}
            </div>
          </div>
        </div>

        <VillageProfileDrawer villageCode={selectedVillageCode} onClose={() => setSelectedVillageCode(null)} />
      </div>
    </RoleGuard>
  );
}
