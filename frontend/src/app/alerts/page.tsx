"use client";

export const dynamic = "force-dynamic";

import React from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiService } from "@/lib/api";
import { useAuth } from "@/lib/AuthContext";
import { AlertTriangle } from "lucide-react";
import { RoleGuard } from "@/components/shell/RoleGuard";

export default function AlertsPage() {
  const { selectedDistrict, selectedTaluk } = useAuth();
  const queryClient = useQueryClient();

  const { data: alerts, isLoading } = useQuery({
    queryKey: ["alerts", selectedDistrict, selectedTaluk],
    queryFn: () => apiService.getAlerts(selectedDistrict, undefined, undefined, selectedTaluk),
  });

  const actionMutation = useMutation({
    mutationFn: ({ id, action, assignedTo }: { id: number; action: string; assignedTo?: string }) =>
      apiService.actionAlert(id, action, assignedTo),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
    },
  });

  return (
    <RoleGuard allowedRoles={["STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO", "PHC_MO", "MMU_COORDINATOR"]}>
      <div className="space-y-6">
        <div className="bg-dark-card p-6 rounded-2xl border border-dark-cardBorder shadow-md">
          <div className="flex items-center space-x-2 text-rose-400 text-xs font-bold uppercase tracking-wider mb-1">
            <AlertTriangle className="w-4 h-4" />
            <span>JURISDICTION-SCOPED ALERT MANAGEMENT</span>
          </div>
          <h1 className="text-2xl font-bold text-white">Health & Weather Hazard Alerts</h1>
          <p className="text-xs text-slate-400 mt-1">
            Track, acknowledge, escalate, and resolve district and village alerts with persistent audit records.
          </p>
        </div>

        <div className="space-y-4">
          {isLoading ? (
            <div className="p-12 text-center text-slate-400 bg-dark-card rounded-2xl border border-dark-cardBorder">Loading alerts...</div>
          ) : alerts && alerts.length > 0 ? (
            alerts.map((alert) => (
              <div
                key={alert.id}
                className={`bg-dark-card border rounded-2xl p-6 shadow-md space-y-3 ${
                  alert.severity === "CRITICAL" ? "border-rose-900 bg-rose-950/20" : "border-dark-cardBorder"
                }`}
              >
                <div className="flex items-start justify-between">
                  <div className="flex items-center space-x-3">
                    <span className="px-2.5 py-1 rounded-md text-xs font-extrabold font-mono bg-rose-950/80 text-rose-400 border border-rose-800">
                      {alert.severity}
                    </span>
                    <h3 className="text-base font-bold text-white">{alert.title}</h3>
                  </div>

                  <span className="bg-dark-inset text-slate-300 text-xs font-mono px-2.5 py-1 rounded-md border border-dark-insetBorder">
                    {alert.status}
                  </span>
                </div>

                <p className="text-xs text-slate-300">{alert.description}</p>

                <div className="pt-2 border-t border-dark-cardBorder flex items-center justify-between text-xs">
                  <span className="text-slate-500 font-mono">
                    {new Date(alert.created_at).toLocaleString()}
                  </span>

                  {alert.status !== "RESOLVED" && (
                    <div className="flex items-center space-x-2">
                      {alert.status === "OPEN" && (
                        <button
                          onClick={() => actionMutation.mutate({ id: alert.id, action: "ACKNOWLEDGE" })}
                          className="px-3 py-1.5 bg-dark-inset hover:bg-dark-sidebar text-slate-200 font-bold rounded-lg border border-dark-insetBorder"
                        >
                          Acknowledge
                        </button>
                      )}
                      <button
                        onClick={() => actionMutation.mutate({ id: alert.id, action: "ESCALATE" })}
                        className="px-3 py-1.5 bg-amber-950/80 hover:bg-amber-900 text-amber-300 font-bold rounded-lg border border-amber-800"
                      >
                        Escalate
                      </button>
                      <button
                        onClick={() => actionMutation.mutate({ id: alert.id, action: "RESOLVE" })}
                        className="px-3 py-1.5 bg-brand-emerald hover:bg-emerald-400 text-dark-bg font-extrabold rounded-lg"
                      >
                        Mark Resolved
                      </button>
                    </div>
                  )}
                </div>
              </div>
            ))
          ) : (
            <div className="p-12 text-center text-slate-400 bg-dark-card rounded-2xl border border-dark-cardBorder">No active alerts in scope.</div>
          )}
        </div>
      </div>
    </RoleGuard>
  );
}
