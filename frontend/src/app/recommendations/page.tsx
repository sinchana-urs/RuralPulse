"use client";

import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiService } from "@/lib/api";
import { useAuth } from "@/lib/AuthContext";
import { Cpu, CheckCircle, XCircle, ShieldCheck, Edit3, Truck } from "lucide-react";
import { RoleGuard } from "@/components/shell/RoleGuard";

export default function RecommendationsPage() {
  const { role, selectedDistrict, selectedTaluk } = useAuth();
  const queryClient = useQueryClient();

  const canApprove = role && ["STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO"].includes(role);

  const [selectedStatus, setSelectedStatus] = useState<string>("PENDING_REVIEW");
  const [reviewNotes, setReviewNotes] = useState<string>("");
  const [modifiedAction, setModifiedAction] = useState<string>("");
  const [activeRecId, setActiveRecId] = useState<number | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: engineStatus } = useQuery({
    queryKey: ["aiEngineStatus"],
    queryFn: () => apiService.getEngineStatus(),
  });

  const { data: mmuFleet } = useQuery({
    queryKey: ["mmuFleet", selectedDistrict],
    queryFn: () => apiService.getMMUFleet(selectedDistrict),
  });

  const { data: recommendations, isLoading } = useQuery({
    queryKey: ["recommendations", selectedDistrict, selectedTaluk, selectedStatus],
    queryFn: () => apiService.getRecommendations(selectedDistrict, selectedStatus, selectedTaluk),
  });

  const reviewMutation = useMutation({
    mutationFn: ({ id, status, notes, modAction }: { id: number; status: string; notes?: string; modAction?: string }) =>
      apiService.reviewRecommendation(id, status, notes, modAction),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["recommendations"] });
      setActiveRecId(null);
      setReviewNotes("");
      setModifiedAction("");
      setErrorMsg(null);
      setFeedback(`Recommendation #${data.id} marked as ${data.status}.`);
    },
    onError: (err: any) => {
      setErrorMsg(err?.response?.data?.detail || "Failed to update recommendation review status.");
    },
  });

  const assignMissionMutation = useMutation({
    mutationFn: (rec: any) => {
      const matchedMmu = mmuFleet?.find((m) => m.district_code === rec.district_code);
      return apiService.dispatchMMU({
        mmu_id: matchedMmu?.mmu_id || `KA-MMU-${rec.district_code || 524}-01`,
        village_code: rec.village_code,
        mission_name: rec.action,
        scheduled_date: new Date().toISOString().split("T")[0],
        priority: rec.priority,
        beneficiaries_targeted: 100,
        recommendation_id: rec.id,
      });
    },
    onSuccess: (mission) => {
      queryClient.invalidateQueries({ queryKey: ["recommendations"] });
      queryClient.invalidateQueries({ queryKey: ["mmuMissions"] });
      setErrorMsg(null);
      setFeedback(`Assigned Mission #${mission.id} cleanly from approved recommendation.`);
    },
    onError: (err: any) => {
      setErrorMsg(err?.response?.data?.detail || "Failed to dispatch MMU mission.");
    },
  });

  return (
    <RoleGuard allowedRoles={["STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO", "MMU_COORDINATOR"]}>
      <div className="space-y-6">
        <div className="bg-dark-card p-6 rounded-2xl border border-dark-cardBorder shadow-md flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2 text-amber-400 text-xs font-bold uppercase tracking-wider mb-1">
              <Cpu className="w-4 h-4" />
              <span>HUMAN-IN-THE-LOOP DECISION SUPPORT WORKFLOW</span>
            </div>
            <h1 className="text-2xl font-bold text-white">Decision Support & Intervention Plans</h1>
            <p className="text-xs text-slate-400 mt-1">
              Active Engine: <strong className="text-brand-emerald font-mono">{engineStatus?.active_provider || "DETERMINISTIC_RULES_V2"}</strong> • Live External LLM: <strong className="text-slate-200">{engineStatus?.live_ai_connected ? "Connected" : "Offline (Deterministic Fallback Active)"}</strong>
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-1.5 bg-dark-inset p-1.5 rounded-xl border border-dark-insetBorder text-xs">
            {["PENDING_REVIEW", "APPROVED", "MODIFIED", "ASSIGNED", "DISPATCHED", "IN_PROGRESS", "REJECTED", "COMPLETED", "CANCELLED"].map((st) => (
              <button
                key={st}
                onClick={() => setSelectedStatus(st)}
                className={`px-3 py-1.5 rounded-lg font-bold transition ${
                  selectedStatus === st ? "bg-brand-emerald text-dark-bg" : "text-slate-400 hover:text-white"
                }`}
              >
                {st.replace(/_/g, " ")}
              </button>
            ))}
          </div>
        </div>

        {feedback && (
          <div className="bg-emerald-950/80 border border-brand-emerald p-3.5 rounded-xl text-xs text-emerald-300 font-bold">
            {feedback}
          </div>
        )}

        {errorMsg && (
          <div className="bg-rose-950/80 border border-rose-800 p-3.5 rounded-xl text-xs text-rose-300 font-bold">
            {errorMsg}
          </div>
        )}

        <div className="space-y-4">
          {isLoading ? (
            <div className="p-12 text-center text-slate-400 bg-dark-card rounded-2xl border border-dark-cardBorder">Loading recommendation feed...</div>
          ) : recommendations && recommendations.length > 0 ? (
            recommendations.map((rec) => (
              <div key={rec.id} className="bg-dark-card border border-dark-cardBorder rounded-2xl p-6 shadow-md space-y-4">
                <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-2 border-b border-dark-cardBorder pb-3">
                  <div className="flex items-center space-x-3">
                    <span className="px-2.5 py-1 rounded-md text-xs font-extrabold font-mono bg-amber-950/80 text-amber-400 border border-amber-800">
                      {rec.priority}
                    </span>
                    <h3 className="text-base font-bold text-white">{rec.action}</h3>
                  </div>

                  <span className="bg-dark-inset text-slate-300 font-mono text-[11px] font-bold px-2.5 py-0.5 rounded border border-dark-insetBorder">
                    Source: {rec.source || "DETERMINISTIC_RULES_V2"}
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
                  <div className="bg-dark-inset p-3.5 rounded-xl border border-dark-insetBorder space-y-1">
                    <span className="text-slate-400 font-bold block">TARGET VILLAGE</span>
                    <p className="font-bold text-white text-sm">{rec.village_name || `Village #${rec.village_code}`}</p>
                    <p className="text-slate-400 font-mono">LGD: {rec.village_code} | Dist: {rec.district_code}</p>
                  </div>
                  <div className="bg-dark-inset p-3.5 rounded-xl border border-dark-insetBorder md:col-span-2 space-y-1">
                    <span className="text-slate-400 font-bold block">DECISION SUPPORT RATIONALE</span>
                    <p className="text-slate-200">{rec.reason}</p>
                    {rec.required_resources && <p className="text-slate-400 pt-1">Resources: {rec.required_resources}</p>}
                  </div>
                </div>

                {rec.status === "PENDING_REVIEW" && canApprove && (
                  <div className="pt-3 border-t border-dark-cardBorder space-y-2">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                      <input
                        type="text"
                        placeholder="Officer authorization notes..."
                        value={activeRecId === rec.id ? reviewNotes : ""}
                        onChange={(e) => {
                          setActiveRecId(rec.id);
                          setReviewNotes(e.target.value);
                        }}
                        className="text-xs px-3 py-2 bg-dark-inset border border-dark-insetBorder rounded-xl text-white"
                      />
                      <input
                        type="text"
                        placeholder="Optional modified action description (if Modifying)..."
                        value={activeRecId === rec.id ? modifiedAction : ""}
                        onChange={(e) => {
                          setActiveRecId(rec.id);
                          setModifiedAction(e.target.value);
                        }}
                        className="text-xs px-3 py-2 bg-dark-inset border border-dark-insetBorder rounded-xl text-white"
                      />
                    </div>
                    <div className="flex flex-wrap justify-end gap-2">
                      <button
                        onClick={() => reviewMutation.mutate({ id: rec.id, status: "REJECTED", notes: activeRecId === rec.id ? reviewNotes : "Rejected by officer" })}
                        className="px-4 py-2 bg-rose-950/80 hover:bg-rose-900 text-rose-300 font-bold text-xs rounded-xl border border-rose-800 flex items-center space-x-1"
                      >
                        <XCircle className="w-4 h-4" />
                        <span>Reject</span>
                      </button>
                      <button
                        onClick={() =>
                          reviewMutation.mutate({
                            id: rec.id,
                            status: "MODIFIED",
                            notes: activeRecId === rec.id ? reviewNotes : "Modified by officer",
                            modAction: activeRecId === rec.id && modifiedAction ? modifiedAction : rec.action,
                          })
                        }
                        className="px-4 py-2 bg-amber-950/80 hover:bg-amber-900 text-amber-300 font-bold text-xs rounded-xl border border-amber-800 flex items-center space-x-1"
                      >
                        <Edit3 className="w-4 h-4" />
                        <span>Modify & Approve</span>
                      </button>
                      <button
                        onClick={() => reviewMutation.mutate({ id: rec.id, status: "APPROVED", notes: activeRecId === rec.id ? reviewNotes : "Approved for outreach" })}
                        className="px-5 py-2 bg-brand-emerald hover:bg-emerald-400 text-dark-bg font-extrabold text-xs rounded-xl flex items-center space-x-1"
                      >
                        <CheckCircle className="w-4 h-4" />
                        <span>Approve Plan</span>
                      </button>
                    </div>
                  </div>
                )}

                {(rec.status === "APPROVED" || rec.status === "MODIFIED") && canApprove && (
                  <div className="bg-emerald-950/50 border border-emerald-800 p-3 rounded-xl text-xs flex items-center justify-between">
                    <div className="flex items-center space-x-2 text-brand-emerald font-bold">
                      <ShieldCheck className="w-4 h-4" />
                      <span>{rec.status} BY: {rec.approved_by}</span>
                    </div>
                    <button
                      onClick={() => assignMissionMutation.mutate(rec)}
                      className="px-4 py-1.5 bg-brand-emerald text-dark-bg font-extrabold rounded-lg flex items-center space-x-1.5"
                    >
                      <Truck className="w-3.5 h-3.5" />
                      <span>Assign to MMU Coordinator Queue</span>
                    </button>
                  </div>
                )}
              </div>
            ))
          ) : (
            <div className="p-12 text-center text-slate-400 bg-dark-card rounded-2xl border border-dark-cardBorder">
              No recommendations in status: <strong>{selectedStatus}</strong>.
            </div>
          )}
        </div>
      </div>
    </RoleGuard>
  );
}
