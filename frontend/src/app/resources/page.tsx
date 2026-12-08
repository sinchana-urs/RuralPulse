"use client";

import React from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiService } from "@/lib/api";
import { useAuth } from "@/lib/AuthContext";
import { Package, Lock, RefreshCw, CheckCircle2, Cpu, AlertTriangle } from "lucide-react";
import { RoleGuard } from "@/components/shell/RoleGuard";

export default function ResourcesPage() {
  const { role } = useAuth();
  const queryClient = useQueryClient();
  const canSyncWeather = role && ["STATE_ADMIN", "STATE_HEALTH_OFFICER", "SYS_ADMIN"].includes(role);

  const { data, isLoading } = useQuery({
    queryKey: ["integrationsStatus"],
    queryFn: () => apiService.getIntegrationsStatus(),
  });

  const syncWeatherMutation = useMutation({
    mutationFn: () => apiService.syncLiveWeather(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["integrationsStatus"] });
    },
  });

  return (
    <RoleGuard allowedRoles={["STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO", "MMU_COORDINATOR", "SYS_ADMIN"]}>
      <div className="space-y-6">
        <div className="bg-dark-card p-6 rounded-2xl border border-dark-cardBorder shadow-md flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2 text-brand-emerald text-xs font-bold uppercase tracking-wider mb-1">
              <Package className="w-4 h-4" />
              <span>EXTERNAL GOVERNMENT SYSTEM & AI INTEGRATION READINESS</span>
            </div>
            <h1 className="text-2xl font-bold text-white">External Integrations & Resource Interfaces</h1>
            <p className="text-xs text-slate-400 mt-1">
              Honest connection state, authentication requirements, and verified fallback modes for government APIs (HMIS, Poshan, IMD, DVDMS, 108, ABDM).
            </p>
          </div>

          {canSyncWeather && (
            <button
              onClick={() => syncWeatherMutation.mutate()}
              disabled={syncWeatherMutation.isPending}
              className="px-4 py-2 bg-dark-inset hover:bg-brand-emerald hover:text-dark-bg text-slate-200 border border-dark-insetBorder rounded-xl text-xs font-bold flex items-center space-x-1.5 transition"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${syncWeatherMutation.isPending ? "animate-spin" : ""}`} />
              <span>{syncWeatherMutation.isPending ? "Syncing Weather Proxy..." : "Test Public Weather Proxy"}</span>
            </button>
          )}
        </div>

        {syncWeatherMutation.isError && (
          <div className="bg-rose-950/70 border border-rose-800 p-3.5 rounded-xl text-xs text-rose-200 flex items-center space-x-2">
            <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>
              {(syncWeatherMutation.error as any)?.response?.data?.detail || "Weather proxy synchronization failed."}
            </span>
          </div>
        )}

        {syncWeatherMutation.data && (
          <div className="bg-emerald-950/70 border border-brand-emerald p-3.5 rounded-xl text-xs text-emerald-200 flex items-center space-x-2">
            <CheckCircle2 className="w-4 h-4 text-brand-emerald" />
            <span>
              Synced {syncWeatherMutation.data.synced_districts} districts via {syncWeatherMutation.data.source}.
            </span>
          </div>
        )}

        {/* AI Recommendation Engine Provider Card */}
        {data?.ai_engine && (
          <div className="bg-dark-card border border-dark-cardBorder p-5 rounded-2xl space-y-2 text-xs">
            <div className="flex items-center justify-between">
              <span className="font-bold text-amber-400 uppercase flex items-center space-x-2">
                <Cpu className="w-4 h-4" />
                <span>AI Recommendation Engine Status</span>
              </span>
              <span className="font-mono font-bold text-brand-emerald">{data.ai_engine.active_provider}</span>
            </div>
            <p className="text-slate-300">{data.ai_engine.governance_notice}</p>
          </div>
        )}

        {/* External Systems Matrix */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {isLoading ? (
            <div className="col-span-2 p-12 text-center text-slate-400">Checking integration adapters...</div>
          ) : (
            data?.integrations?.map((item: any) => (
              <div key={item.key} className="bg-dark-card border border-dark-cardBorder rounded-2xl p-5 space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <h3 className="text-sm font-bold text-white">{item.name}</h3>
                    <p className="text-[11px] text-slate-400">Owner: {item.system_owner}</p>
                  </div>
                  <span
                    className={`px-2 py-0.5 rounded text-[10px] font-mono font-bold border shrink-0 ${
                      item.configured
                        ? "bg-emerald-950 text-brand-emerald border-emerald-800"
                        : "bg-amber-950/80 text-amber-300 border-amber-800"
                    }`}
                  >
                    {item.integration_status}
                  </span>
                </div>

                <div className="bg-dark-inset p-3 rounded-xl border border-dark-insetBorder text-[11px] space-y-1 text-slate-300">
                  <p><strong className="text-slate-400">Data Required:</strong> {item.data_required}</p>
                  <p><strong className="text-slate-400">Auth / Frequency:</strong> {item.auth_method} | {item.update_frequency}</p>
                  <p><strong className="text-slate-400">Approval Needed:</strong> {item.permission_requirements}</p>
                </div>

                <div className="flex items-center space-x-2 text-[11px] text-slate-400">
                  <Lock className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                  <span><strong className="text-slate-200">Active Mode:</strong> {item.fallback_mode}</span>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </RoleGuard>
  );
}
