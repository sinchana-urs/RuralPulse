"use client";

import React, { useEffect, useState } from "react";
import { VillageProfile } from "@/lib/types";
import { apiService } from "@/lib/api";
import { VulnerabilityBadge } from "./VulnerabilityBadge";
import { X, MapPin, HeartPulse, Droplets, Cpu, AlertCircle, Truck } from "lucide-react";
import { useAuth } from "@/lib/AuthContext";

interface Props {
  villageCode: number | null;
  onClose: () => void;
}

export const VillageProfileDrawer: React.FC<Props> = ({ villageCode, onClose }) => {
  const { role } = useAuth();
  const [profile, setProfile] = useState<VillageProfile | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [loadErr, setLoadErr] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [actionErr, setActionErr] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState<boolean>(false);

  const canAuthorizeDispatch = role && ["STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO"].includes(role);

  useEffect(() => {
    setActionMsg(null);
    setActionErr(null);
    setLoadErr(null);
    if (villageCode) {
      setLoading(true);
      apiService
        .getVillageProfile(villageCode)
        .then((data) => {
          setProfile(data);
        })
        .catch((err: any) => {
          setProfile(null);
          setLoadErr(err?.response?.data?.detail || "Unable to load village profile.");
        })
        .finally(() => {
          setLoading(false);
        });
    }
  }, [villageCode]);

  if (!villageCode) return null;

  return (
    <div className="fixed inset-0 z-50 overflow-hidden bg-black/60 backdrop-blur-sm flex justify-end">
      <div className="w-full max-w-2xl bg-dark-sidebar h-full shadow-2xl overflow-y-auto flex flex-col justify-between border-l border-dark-cardBorder">
        <div className="bg-dark-bg text-white p-6 sticky top-0 z-10 flex items-start justify-between border-b border-dark-cardBorder">
          <div>
            <div className="flex items-center space-x-2 text-brand-emerald text-xs font-mono mb-1">
              <MapPin className="w-3.5 h-3.5" />
              <span>LGD: {profile?.village_code || villageCode} • GP: {profile?.gram_panchayat_name || "N/A"}</span>
            </div>
            <h2 className="text-2xl font-bold text-white">{profile?.village_name || "Village Intelligence Profile"}</h2>
            <p className="text-xs text-slate-400 mt-1">
              Taluk: <span className="text-white font-semibold">{profile?.taluk_name}</span> • District: <span className="text-white font-semibold">{profile?.district_name}</span>
            </p>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-xl bg-dark-card text-slate-400 hover:text-white hover:bg-dark-inset transition border border-dark-cardBorder"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {loading ? (
          <div className="p-12 text-center text-slate-400">Loading verified 10-D village intelligence profile...</div>
        ) : profile ? (
          <div className="p-6 space-y-5 flex-1 text-slate-200">
            <div className="bg-dark-card border border-dark-cardBorder rounded-2xl p-5 space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-[10px] font-bold uppercase tracking-wider text-slate-400">
                    Composite Vulnerability Index (Scoring Engine v{profile.scoring_version})
                  </span>
                  <div className="flex items-center space-x-3 mt-1">
                    <span className="text-3xl font-extrabold text-white font-mono">{profile.vulnerability_score}/100</span>
                    <VulnerabilityBadge score={profile.vulnerability_score} riskLevel={profile.risk_level} size="lg" />
                  </div>
                </div>
                <div className="text-right">
                  <span className="text-xs text-slate-400 block">Data Completeness</span>
                  <span className="text-lg font-bold font-mono text-brand-emerald">{profile.data_completeness_pct}%</span>
                </div>
              </div>

              {profile.provenance_classification === "SYNTHETIC_DEMO_RECORD" && (
                <div className="bg-cyan-950/70 border border-cyan-700 p-2.5 rounded-xl text-[11px] text-cyan-200 flex items-center justify-between font-semibold">
                  <span>SYNTHETIC DEMONSTRATION RECORD — Evaluation scenario only (non-official)</span>
                  <span className="font-mono text-[10px] px-2 py-0.5 bg-cyan-900 rounded">DEMO DATA</span>
                </div>
              )}

              {profile.classification_reason && (
                <div className="bg-dark-inset border border-dark-insetBorder p-3 rounded-xl text-[11px] text-slate-300 leading-relaxed">
                  <strong className="text-white block text-[10px] uppercase tracking-wider mb-0.5">Classification Reason</strong>
                  {profile.classification_reason}
                </div>
              )}

              {profile.missing_dimensions.length > 0 && (
                <div className="bg-amber-950/50 border border-amber-800/80 p-2.5 rounded-xl text-[11px] text-amber-300 flex items-start space-x-2">
                  <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>
                    <strong>Missing-Data Transparency Notice:</strong> Conservative baseline (50.0) applied to missing dimensions: <span className="font-mono">{profile.missing_dimensions.join(", ")}</span>.
                  </span>
                </div>
              )}

              <div className="pt-2 border-t border-dark-cardBorder flex flex-wrap items-center justify-between text-[11px] text-slate-400 gap-2">
                <span>Spatial Precision: <strong className="text-slate-200 font-mono">{profile.coordinate_precision || "LGD_MASTER"}</strong></span>
                <span className="bg-emerald-950/80 text-brand-emerald px-2 py-0.5 rounded font-mono font-semibold border border-emerald-800">
                  {profile.provenance_classification}
                </span>
              </div>
            </div>

            <div className="bg-amber-950/30 border border-amber-900/60 rounded-2xl p-5 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2 text-amber-400 font-bold text-xs">
                  <Cpu className="w-4 h-4" />
                  <span>FULL 10-DIMENSIONAL SCORING BREAKDOWN (WEIGHT × SCORE = IMPACT)</span>
                </div>
                <span className="text-[10px] font-mono text-slate-400">Sum ≈ {profile.vulnerability_score}/100</span>
              </div>

              <div className="space-y-2">
                {(profile.all_dimensions && profile.all_dimensions.length > 0 ? profile.all_dimensions : profile.top_contributing_factors).map((factor, idx) => (
                  <div key={factor.dimension || idx} className="bg-dark-card p-3 rounded-xl border border-dark-cardBorder space-y-1">
                    <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-semibold text-white">
                      <span className="flex items-center gap-2">
                        <span>{idx + 1}. {factor.factor_name}</span>
                        {factor.is_missing_data && (
                          <span className="text-[9px] font-mono bg-amber-950 text-amber-300 border border-amber-800 px-1.5 py-0.5 rounded">
                            MISSING BASELINE (50.0)
                          </span>
                        )}
                      </span>
                      <span className="text-amber-400 font-mono text-[11px]">
                        {factor.dimension_score !== undefined && factor.weight_pct !== undefined
                          ? `${factor.dimension_score}/100 × ${factor.weight_pct}% = +${factor.impact_points} pts`
                          : `+${factor.impact_points} pts`}
                      </span>
                    </div>
                    <p className="text-xs text-slate-400">{factor.explanation}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="bg-dark-card border border-dark-cardBorder rounded-2xl p-4 space-y-2">
                <div className="flex items-center space-x-2 text-rose-400 font-bold text-xs">
                  <HeartPulse className="w-4 h-4" />
                  <span>HEALTHCARE ACCESSIBILITY</span>
                </div>
                <div className="text-xs space-y-1 text-slate-300">
                  <p><strong className="text-slate-400">Nearest PHC:</strong> {profile.nearest_phc_name}</p>
                  {profile.phc_match_method && (
                    <p className="text-[10px] text-slate-400 font-mono">
                      Match: {profile.phc_match_method} ({profile.phc_match_confidence})
                    </p>
                  )}
                  <p><strong className="text-slate-400">Distance:</strong> {profile.distance_to_phc_km ?? "N/A"} km</p>
                  <p><strong className="text-slate-400">Travel Time:</strong> <span className="font-bold text-rose-400">{profile.travel_time_to_phc_minutes ?? "N/A"} mins</span></p>
                  <p><strong className="text-slate-400">Road Access:</strong> {profile.road_access}</p>
                </div>
              </div>

              <div className="bg-dark-card border border-dark-cardBorder rounded-2xl p-4 space-y-2">
                <div className="flex items-center space-x-2 text-cyan-400 font-bold text-xs">
                  <Droplets className="w-4 h-4" />
                  <span>AGGREGATE DEMOGRAPHICS</span>
                </div>
                <div className="text-xs space-y-1 text-slate-300">
                  <p><strong className="text-slate-400">Population:</strong> {profile.population.toLocaleString()}</p>
                  <p><strong className="text-slate-400">Children &lt; 5:</strong> {profile.children_under_5} | <strong className="text-slate-400">Elderly:</strong> {profile.elderly_population}</p>
                  <p><strong className="text-slate-400">Literacy Rate:</strong> {profile.literacy_rate}%</p>
                  <p><strong className="text-slate-400">Water Access:</strong> {profile.drinking_water_access}</p>
                </div>
              </div>
            </div>

            <div className="bg-dark-card border border-dark-cardBorder rounded-2xl p-5 space-y-3">
              <h4 className="text-xs font-bold text-white uppercase tracking-wider">All 10 Weighted Dimension Scores (0–100)</h4>
              <div className="grid grid-cols-2 gap-3 text-xs">
                {Object.entries(profile.subscores).map(([key, val]) => (
                  <div key={key} className="space-y-1">
                    <div className="flex justify-between text-slate-400">
                      <span className="capitalize">{key.replace(/_/g, " ")}:</span>
                      <span className="font-mono font-semibold text-white">{val}/100</span>
                    </div>
                    <div className="w-full bg-dark-inset rounded-full h-1.5 overflow-hidden border border-dark-insetBorder">
                      <div
                        className={`h-1.5 rounded-full ${val >= 70 ? "bg-rose-500" : val >= 50 ? "bg-orange-500" : val >= 30 ? "bg-amber-500" : "bg-emerald-500"}`}
                        style={{ width: `${Math.min(100, val)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {canAuthorizeDispatch && (
              <div className="bg-emerald-950/30 border border-emerald-800/80 rounded-2xl p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-brand-emerald font-bold text-xs uppercase flex items-center space-x-2">
                    <Truck className="w-4 h-4" />
                    <span>Authorized Officer MMU Dispatch Action</span>
                  </span>
                </div>
                <p className="text-[11px] text-slate-300">
                  Creates a persistent MMU mission assignment in the database requiring field coordinator completion tracking. Decision support only — does not alter baseline mathematical scores artificially.
                </p>

                {actionMsg && <div className="bg-emerald-950 border border-brand-emerald p-2.5 rounded-lg text-xs text-emerald-300">{actionMsg}</div>}
                {actionErr && <div className="bg-rose-950 border border-rose-800 p-2.5 rounded-lg text-xs text-rose-300">{actionErr}</div>}

                <button
                  disabled={actionLoading}
                  onClick={async () => {
                    if (!villageCode) return;
                    setActionLoading(true);
                    setActionMsg(null);
                    setActionErr(null);
                    try {
                      const fleet = await apiService.getMMUFleet(profile.district_code);
                      const chosenMmuId = fleet?.[0]?.mmu_id || `KA-MMU-${profile.district_code}-01`;
                      const res = await apiService.dispatchMMU({
                        mmu_id: chosenMmuId,
                        village_code: villageCode,
                        mission_name: `Officer-Authorized Outreach: ${profile.village_name}`,
                        scheduled_date: new Date().toISOString().split("T")[0],
                        priority: profile.risk_level === "CRITICAL" ? "CRITICAL" : "HIGH",
                        beneficiaries_targeted: 100,
                      });
                      setActionMsg(`Mission #${res.id} assigned cleanly for ${profile.village_name} (Status: ${res.status}). Track under MMU Operations.`);
                    } catch (e: any) {
                      setActionErr(e?.response?.data?.detail || "Unable to assign MMU mission.");
                    } finally {
                      setActionLoading(false);
                    }
                  }}
                  className="px-4 py-2.5 bg-brand-emerald hover:bg-emerald-400 text-dark-bg font-extrabold rounded-xl text-xs transition"
                >
                  {actionLoading ? "Assigning Mission..." : "Assign MMU Mission for Field Execution"}
                </button>
              </div>
            )}
          </div>
        ) : loadErr ? (
          <div className="p-8 text-center space-y-3">
            <div className="bg-rose-950/70 border border-rose-800 p-4 rounded-xl text-xs text-rose-200">{loadErr}</div>
          </div>
        ) : null}

        <div className="p-4 bg-dark-bg border-t border-dark-cardBorder flex justify-end">
          <button
            onClick={onClose}
            className="px-4 py-2 text-xs font-semibold text-slate-300 bg-dark-card border border-dark-cardBorder rounded-xl hover:text-white transition"
          >
            Close Profile
          </button>
        </div>
      </div>
    </div>
  );
};
