"use client";

import React, { useEffect, useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiService } from "@/lib/api";
import { useAuth } from "@/lib/AuthContext";
import { Truck, Send, CheckCircle2, Play, X } from "lucide-react";
import { RoleGuard } from "@/components/shell/RoleGuard";
import { MMUMission } from "@/lib/types";

export default function MMUPage() {
  const { role, selectedDistrict, selectedTaluk } = useAuth();
  const queryClient = useQueryClient();

  const canAuthorizeDispatch = role && ["STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO"].includes(role);
  const canUpdateExecution = role && ["MMU_COORDINATOR", "DHO", "THO", "STATE_HEALTH_OFFICER"].includes(role);

  const [showDispatchModal, setShowDispatchModal] = useState(false);
  const [targetVillageCode, setTargetVillageCode] = useState<number>(598623);
  const [mmuId, setMmuId] = useState<string>("KA-MMU-524-01");
  const [missionName, setMissionName] = useState<string>("");
  const [scheduledDate, setScheduledDate] = useState<string>(new Date().toISOString().split("T")[0]);
  const [statusModalMission, setStatusModalMission] = useState<MMUMission | null>(null);
  const [nextStatus, setNextStatus] = useState<string>("DISPATCHED");
  const [servedCount, setServedCount] = useState<number>(0);
  const [outcomeNotes, setOutcomeNotes] = useState<string>("");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: fleet } = useQuery({
    queryKey: ["mmuFleet", selectedDistrict],
    queryFn: () => apiService.getMMUFleet(selectedDistrict),
  });

  useEffect(() => {
    if (fleet && fleet.length > 0 && !fleet.some((f) => f.mmu_id === mmuId)) {
      setMmuId(fleet[0].mmu_id);
    }
  }, [fleet, mmuId]);

  const nextStatusOptions: Record<string, string[]> = {
    ASSIGNED: ["DISPATCHED", "IN_PROGRESS", "CANCELLED"],
    SCHEDULED: ["DISPATCHED", "IN_PROGRESS", "CANCELLED"],
    DISPATCHED: ["IN_PROGRESS", "COMPLETED", "CANCELLED"],
    IN_PROGRESS: ["COMPLETED", "CANCELLED"],
  };

  const { data: missions } = useQuery({
    queryKey: ["mmuMissions", selectedDistrict, selectedTaluk],
    queryFn: () => apiService.getMMUMissions(selectedDistrict, selectedTaluk),
  });

  const dispatchMutation = useMutation({
    mutationFn: (data: any) => apiService.dispatchMMU(data),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["mmuMissions"] });
      setShowDispatchModal(false);
      setFeedback(`Mission #${res.id} assigned (${res.status}) by ${res.assigned_by}.`);
      setErrorMsg(null);
    },
    onError: (err: any) => {
      setErrorMsg(err?.response?.data?.detail || "Dispatch authorization failed.");
    },
  });

  const statusMutation = useMutation({
    mutationFn: ({ id, data }: { id: number; data: any }) => apiService.updateMissionStatus(id, data),
    onSuccess: (res) => {
      queryClient.invalidateQueries({ queryKey: ["mmuMissions"] });
      setStatusModalMission(null);
      setFeedback(`Mission #${res.id} transitioned to ${res.status}.`);
      setErrorMsg(null);
    },
    onError: (err: any) => {
      setErrorMsg(err?.response?.data?.detail || "Invalid mission workflow transition.");
    },
  });

  const handleDispatch = (e: React.FormEvent) => {
    e.preventDefault();
    dispatchMutation.mutate({
      mmu_id: mmuId,
      village_code: targetVillageCode,
      mission_name: missionName || `MMU Health Camp - Village ${targetVillageCode}`,
      scheduled_date: scheduledDate,
      priority: "HIGH",
      beneficiaries_targeted: 75,
    });
  };

  const handleStatusSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!statusModalMission) return;
    statusMutation.mutate({
      id: statusModalMission.id,
      data: {
        status: nextStatus,
        beneficiaries_served: servedCount,
        outcome_summary: outcomeNotes,
      },
    });
  };

  return (
    <RoleGuard allowedRoles={["STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO", "MMU_COORDINATOR"]}>
      <div className="space-y-6">
        <div className="bg-dark-card p-6 rounded-2xl border border-dark-cardBorder shadow-md flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2 text-brand-emerald text-xs font-bold uppercase tracking-wider mb-1">
              <Truck className="w-4 h-4" />
              <span>MOBILE MEDICAL UNIT (MMU) COORDINATION WORKFLOW</span>
            </div>
            <h1 className="text-2xl font-bold text-white">MMU Mission Authorization & Field Execution</h1>
            <p className="text-xs text-slate-400 mt-1">
              Separation of duties: Health officers assign missions; MMU coordinators track dispatch, field progress, and completion outcomes.
            </p>
          </div>

          {canAuthorizeDispatch && (
            <button
              onClick={() => setShowDispatchModal(true)}
              className="px-5 py-2.5 bg-brand-emerald text-dark-bg font-extrabold text-xs rounded-xl shadow hover:bg-emerald-400 transition flex items-center space-x-2"
            >
              <Send className="w-4 h-4" />
              <span>Assign New MMU Mission</span>
            </button>
          )}
        </div>

        {feedback && (
          <div className="bg-emerald-950/80 border border-brand-emerald p-3.5 rounded-xl text-xs text-emerald-300 flex items-center justify-between">
            <span>{feedback}</span>
            <button onClick={() => setFeedback(null)}><X className="w-4 h-4" /></button>
          </div>
        )}
        {errorMsg && (
          <div className="bg-rose-950/80 border border-rose-800 p-3.5 rounded-xl text-xs text-rose-300 flex items-center justify-between">
            <span>{errorMsg}</span>
            <button onClick={() => setErrorMsg(null)}><X className="w-4 h-4" /></button>
          </div>
        )}

        {/* Fleet Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {fleet?.map((mmu) => (
            <div key={mmu.id} className="bg-dark-card border border-dark-cardBorder rounded-2xl p-5 space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="font-mono text-xs font-bold text-slate-400">{mmu.mmu_id}</span>
                <span className="bg-emerald-950/80 text-brand-emerald text-[10px] font-bold px-2 py-0.5 rounded border border-emerald-800 font-mono">
                  {mmu.status}
                </span>
              </div>
              <h3 className="font-bold text-white text-sm">{mmu.mmu_name}</h3>
              <p className="text-xs text-slate-400">Area: <strong className="text-slate-200">{mmu.assigned_area || `District ${mmu.district_code}`}</strong></p>
              <p className="text-[10px] text-amber-400 font-mono bg-dark-inset p-2 rounded-lg border border-dark-insetBorder">
                GPS Stream: {mmu.data_status}
              </p>
            </div>
          ))}
        </div>

        {/* Persistent Missions Workflow Table */}
        <div className="bg-dark-card border border-dark-cardBorder rounded-2xl shadow-md p-6 space-y-4">
          <h2 className="text-base font-bold text-white border-b border-dark-cardBorder pb-3">
            Persistent MMU Mission Lifecycle Queue
          </h2>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-dark-inset text-slate-300 font-bold border-b border-dark-insetBorder uppercase">
                <tr>
                  <th className="p-3">Mission</th>
                  <th className="p-3">MMU Unit</th>
                  <th className="p-3">Target Village</th>
                  <th className="p-3">Date</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Served / Target</th>
                  <th className="p-3">Authorized By</th>
                  {canUpdateExecution && <th className="p-3 text-right">Workflow Action</th>}
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-insetBorder text-slate-200">
                {missions?.map((m) => (
                  <tr key={m.id} className="hover:bg-dark-inset/50 transition">
                    <td className="p-3 font-bold text-white">
                      {m.mission_name}
                      {m.outcome_summary && <p className="text-[10px] text-emerald-400 font-normal mt-0.5">{m.outcome_summary}</p>}
                    </td>
                    <td className="p-3 font-mono text-brand-emerald font-bold">{m.mmu_id}</td>
                    <td className="p-3">{m.village_name || m.village_code}</td>
                    <td className="p-3 font-mono">{m.scheduled_date}</td>
                    <td className="p-3">
                      <span className="bg-emerald-950/80 text-brand-emerald text-[10px] font-bold px-2 py-0.5 rounded border border-emerald-800 font-mono">
                        {m.status}
                      </span>
                    </td>
                    <td className="p-3 font-mono">{m.beneficiaries_served} / {m.beneficiaries_targeted}</td>
                    <td className="p-3 text-slate-400">{m.assigned_by}</td>
                    {canUpdateExecution && (
                      <td className="p-3 text-right">
                        {!["COMPLETED", "CANCELLED"].includes(m.status) && (
                          <button
                            onClick={() => {
                              setStatusModalMission(m);
                              setNextStatus(
                                m.status === "ASSIGNED" || m.status === "SCHEDULED"
                                  ? "DISPATCHED"
                                  : m.status === "DISPATCHED"
                                  ? "IN_PROGRESS"
                                  : "COMPLETED"
                              );
                              setServedCount(m.beneficiaries_served || 0);
                              setOutcomeNotes(m.outcome_summary || "");
                            }}
                            className="px-3 py-1.5 bg-dark-inset hover:bg-brand-emerald hover:text-dark-bg text-slate-200 font-bold rounded-lg border border-dark-insetBorder transition inline-flex items-center space-x-1"
                          >
                            <Play className="w-3 h-3" />
                            <span>Update Status</span>
                          </button>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Assign Mission Modal */}
        {showDispatchModal && (
          <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-md flex items-center justify-center p-4">
            <div className="bg-dark-card border border-dark-cardBorder rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4">
              <h2 className="text-lg font-bold text-white">Authorize & Assign MMU Mission</h2>
              <form onSubmit={handleDispatch} className="space-y-3 text-xs">
                <div>
                  <label className="font-bold text-slate-300 block mb-1">Select MMU Unit</label>
                  {fleet && fleet.length > 0 ? (
                    <select value={mmuId} onChange={(e) => setMmuId(e.target.value)} className="w-full p-2.5 border border-dark-insetBorder rounded-xl bg-dark-inset text-white">
                      {fleet.map((f) => (
                        <option key={f.mmu_id} value={f.mmu_id}>{f.mmu_id} — {f.mmu_name}</option>
                      ))}
                    </select>
                  ) : (
                    <input type="text" required value={mmuId} onChange={(e) => setMmuId(e.target.value)} className="w-full p-2.5 border border-dark-insetBorder rounded-xl bg-dark-inset text-white font-mono" />
                  )}
                </div>
                <div>
                  <label className="font-bold text-slate-300 block mb-1">Target LGD Village Code</label>
                  <input type="number" required value={targetVillageCode} onChange={(e) => setTargetVillageCode(Number(e.target.value))} className="w-full p-2.5 border border-dark-insetBorder rounded-xl bg-dark-inset text-white font-mono" />
                </div>
                <div>
                  <label className="font-bold text-slate-300 block mb-1">Mission Title</label>
                  <input type="text" required value={missionName} onChange={(e) => setMissionName(e.target.value)} placeholder="e.g. Maternal & Immunization Outreach Camp" className="w-full p-2.5 border border-dark-insetBorder rounded-xl bg-dark-inset text-white" />
                </div>
                <div>
                  <label className="font-bold text-slate-300 block mb-1">Scheduled Date</label>
                  <input type="date" required value={scheduledDate} onChange={(e) => setScheduledDate(e.target.value)} className="w-full p-2.5 border border-dark-insetBorder rounded-xl bg-dark-inset text-white font-mono" />
                </div>
                <div className="pt-3 flex justify-end space-x-2">
                  <button type="button" onClick={() => setShowDispatchModal(false)} className="px-4 py-2 border border-dark-insetBorder rounded-xl text-slate-400">Cancel</button>
                  <button type="submit" disabled={dispatchMutation.isPending} className="px-5 py-2 bg-brand-emerald text-dark-bg rounded-xl font-extrabold">Authorize Assignment</button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Coordinator Status Update Modal */}
        {statusModalMission && (
          <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-md flex items-center justify-center p-4">
            <div className="bg-dark-card border border-dark-cardBorder rounded-2xl max-w-lg w-full p-6 shadow-2xl space-y-4">
              <h2 className="text-lg font-bold text-white">Update Mission #{statusModalMission.id} Status</h2>
              <form onSubmit={handleStatusSubmit} className="space-y-3 text-xs">
                <div>
                  <label className="font-bold text-slate-300 block mb-1">Next Lifecycle Stage</label>
                  <select value={nextStatus} onChange={(e) => setNextStatus(e.target.value)} className="w-full p-2.5 border border-dark-insetBorder rounded-xl bg-dark-inset text-white">
                    {(nextStatusOptions[statusModalMission.status] || ["DISPATCHED", "IN_PROGRESS", "COMPLETED", "CANCELLED"]).map((st) => (
                      <option key={st} value={st}>{st}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="font-bold text-slate-300 block mb-1">Beneficiaries Served</label>
                  <input type="number" min={0} value={servedCount} onChange={(e) => setServedCount(Number(e.target.value))} className="w-full p-2.5 border border-dark-insetBorder rounded-xl bg-dark-inset text-white font-mono" />
                </div>
                <div>
                  <label className="font-bold text-slate-300 block mb-1">Field Outcome Notes</label>
                  <textarea value={outcomeNotes} onChange={(e) => setOutcomeNotes(e.target.value)} rows={3} placeholder="Record outreach coverage and operational summary..." className="w-full p-2.5 border border-dark-insetBorder rounded-xl bg-dark-inset text-white" />
                </div>
                <div className="pt-3 flex justify-end space-x-2">
                  <button type="button" onClick={() => setStatusModalMission(null)} className="px-4 py-2 border border-dark-insetBorder rounded-xl text-slate-400">Cancel</button>
                  <button type="submit" disabled={statusMutation.isPending} className="px-5 py-2 bg-brand-emerald text-dark-bg rounded-xl font-extrabold flex items-center space-x-1">
                    <CheckCircle2 className="w-4 h-4" />
                    <span>Save Status Update</span>
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </RoleGuard>
  );
}
