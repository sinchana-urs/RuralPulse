"use client";

export const dynamic = "force-dynamic";

import React, { Suspense, useState, useEffect } from "react";
import nextDynamic from "next/dynamic";
import { useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { apiService } from "@/lib/api";
import { useAuth } from "@/lib/AuthContext";
import { VillageProfileDrawer } from "@/components/village/VillageProfileDrawer";
import { GeographicCluster } from "@/lib/types";
import { Map, Filter, Layers, Building2, Info } from "lucide-react";
import { RoleGuard } from "@/components/shell/RoleGuard";

const MapComponent = nextDynamic(() => import("@/components/map/MapComponent"), {
  ssr: false,
  loading: () => (
    <div className="w-full h-[600px] bg-dark-card rounded-2xl flex items-center justify-center text-slate-400">
      <div className="text-center space-y-3">
        <div className="animate-spin w-8 h-8 border-4 border-brand-emerald border-t-transparent rounded-full mx-auto" />
        <p className="text-xs font-mono text-slate-300">Loading Karnataka Map Intelligence Engine...</p>
      </div>
    </div>
  ),
});

function MapPageInner() {
  const searchParams = useSearchParams();
  const { selectedDistrict, selectedTaluk } = useAuth();

  const initialDist = selectedDistrict ?? (searchParams.get("district_code") ? Number(searchParams.get("district_code")) : undefined);
  const initialTaluk = selectedTaluk ?? (searchParams.get("taluk_code") ? Number(searchParams.get("taluk_code")) : undefined);

  const [districtCode, setDistrictCode] = useState<number | undefined>(initialDist);
  const [talukCode, setTalukCode] = useState<number | undefined>(initialTaluk);
  const [riskFilter, setRiskFilter] = useState<string>("ALL");
  const [activeLayerId, setActiveLayerId] = useState<string>("vulnerability");
  const [showFacilities, setShowFacilities] = useState<boolean>(true);
  const [viewMode, setViewMode] = useState<"clusters" | "villages">(initialDist ? "villages" : "clusters");
  const [selectedVillageCode, setSelectedVillageCode] = useState<number | null>(null);

  useEffect(() => {
    if (selectedDistrict !== undefined) {
      setDistrictCode(selectedDistrict);
      setViewMode("villages");
    }
    if (selectedTaluk !== undefined) {
      setTalukCode(selectedTaluk);
      setViewMode("villages");
    }
  }, [selectedDistrict, selectedTaluk]);

  const { data: districts } = useQuery({
    queryKey: ["mapDistricts"],
    queryFn: () => apiService.getDistricts(),
  });

  const { data: taluks } = useQuery({
    queryKey: ["mapTaluks", districtCode],
    queryFn: () => apiService.getTaluks(districtCode),
    enabled: Boolean(districtCode),
  });

  const { data: clusterRes } = useQuery({
    queryKey: ["mapClusters", districtCode],
    queryFn: () => apiService.getGeographicClusters(districtCode ? "taluk" : "district", districtCode),
  });

  const { data: villages } = useQuery({
    queryKey: ["mapVillages", districtCode, talukCode, riskFilter, viewMode],
    queryFn: () =>
      apiService.getVillages({
        district_code: districtCode,
        taluk_code: talukCode,
        risk_level: riskFilter === "ALL" ? undefined : riskFilter,
        limit: talukCode ? 1000 : districtCode ? 1500 : 1000,
      }),
    enabled: viewMode === "villages" || Boolean(districtCode),
  });

  const { data: facilities } = useQuery({
    queryKey: ["mapFacilities", districtCode, talukCode, showFacilities],
    queryFn: () => apiService.getFacilities({ district_code: districtCode, taluk_code: talukCode }),
    enabled: showFacilities,
  });

  const handleClusterSelect = (cl: GeographicCluster) => {
    if (cl.cluster_type === "district") {
      setDistrictCode(cl.district_code);
      setTalukCode(undefined);
      setViewMode("villages");
    } else if (cl.cluster_type === "taluk" && cl.taluk_code) {
      setDistrictCode(cl.district_code);
      setTalukCode(cl.taluk_code);
      setViewMode("villages");
    }
  };

  const indicatorLayers = [
    { id: "vulnerability", name: "Overall 10-D Index" },
    { id: "accessibility", name: "PHC Travel Barriers" },
    { id: "nutrition", name: "Anganwadi SAM/MAM" },
    { id: "weather", name: "Weather & Flood Risk" },
    { id: "mmu", name: "MMU Fleet Coverage" },
  ];

  const isDistLocked = selectedDistrict !== undefined;
  const isTalukLocked = selectedTaluk !== undefined;

  return (
    <RoleGuard allowedRoles={["STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO", "PHC_MO", "MMU_COORDINATOR"]}>
      <div className="space-y-5">
        <div className="bg-dark-card p-6 rounded-2xl border border-dark-cardBorder shadow-md flex flex-col lg:flex-row items-start lg:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2 text-brand-emerald text-xs font-bold uppercase tracking-wider mb-1">
              <Map className="w-4 h-4" />
              <span>KARNATAKA STATEWIDE GIS • 31 DISTRICTS / 240 TALUKS / 30,771 VILLAGES</span>
            </div>
            <h1 className="text-2xl font-bold text-white">Karnataka Rural Health Spatial Intelligence Map</h1>
            <p className="text-xs text-slate-400 mt-1">
              Drill down from Karnataka district clusters into exact Taluk and LGD village vulnerability profiles and PHC/CHC locations.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <button
              onClick={() => setViewMode("clusters")}
              className={`px-3 py-1.5 rounded-xl font-bold border transition ${
                viewMode === "clusters"
                  ? "bg-brand-emerald text-dark-bg border-brand-emerald"
                  : "bg-dark-inset text-slate-300 border-dark-insetBorder"
              }`}
            >
              Cluster Overview ({clusterRes?.total_clusters ?? 0})
            </button>
            <button
              onClick={() => setViewMode("villages")}
              className={`px-3 py-1.5 rounded-xl font-bold border transition ${
                viewMode === "villages"
                  ? "bg-brand-emerald text-dark-bg border-brand-emerald"
                  : "bg-dark-inset text-slate-300 border-dark-insetBorder"
              }`}
            >
              Village Pinpoints ({villages?.length ?? 0})
            </button>
            <button
              onClick={() => setShowFacilities(!showFacilities)}
              className={`px-3 py-1.5 rounded-xl font-bold border transition flex items-center space-x-1 ${
                showFacilities
                  ? "bg-sky-950/80 text-sky-300 border-sky-700"
                  : "bg-dark-inset text-slate-400 border-dark-insetBorder"
              }`}
            >
              <Building2 className="w-3.5 h-3.5" />
              <span>PHC/CHC Overlay ({facilities?.length ?? 0})</span>
            </button>
          </div>
        </div>

        {/* Drill-Down Controls: District -> Taluk -> Risk Tier */}
        <div className="bg-dark-card p-4 rounded-2xl border border-dark-cardBorder grid grid-cols-1 md:grid-cols-4 gap-3 text-xs">
          <div>
            <label className="text-[10px] font-bold text-slate-400 uppercase block mb-1">District (All 31 Districts)</label>
            <select
              disabled={isDistLocked}
              value={districtCode ?? ""}
              onChange={(e) => {
                const val = e.target.value ? Number(e.target.value) : undefined;
                setDistrictCode(val);
                setTalukCode(undefined);
                setViewMode(val ? "villages" : "clusters");
              }}
              className="w-full bg-dark-inset border border-dark-insetBorder text-white p-2 rounded-xl font-semibold disabled:opacity-60"
            >
              {!isDistLocked && <option value="">All Karnataka (31 District Clusters)</option>}
              {districts?.map((d) => (
                <option key={d.district_code} value={d.district_code}>
                  {d.district_name} ({d.total_villages} villages)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="text-[10px] font-bold text-slate-400 uppercase block mb-1">Taluk Drill-Down</label>
            <select
              disabled={isTalukLocked || !districtCode}
              value={talukCode ?? ""}
              onChange={(e) => {
                const val = e.target.value ? Number(e.target.value) : undefined;
                setTalukCode(val);
                setViewMode("villages");
              }}
              className="w-full bg-dark-inset border border-dark-insetBorder text-white p-2 rounded-xl font-semibold disabled:opacity-60"
            >
              {!isTalukLocked && <option value="">All Taluks in District</option>}
              {taluks?.map((t) => (
                <option key={t.taluk_code} value={t.taluk_code}>
                  {t.taluk_name} ({t.total_villages} villages)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="text-[10px] font-bold text-slate-400 uppercase block mb-1">Vulnerability Tier Filter</label>
            <div className="flex items-center space-x-1 bg-dark-inset p-1 rounded-xl border border-dark-insetBorder">
              {["ALL", "CRITICAL", "HIGH", "MEDIUM", "LOW"].map((lvl) => (
                <button
                  key={lvl}
                  onClick={() => setRiskFilter(lvl)}
                  className={`flex-1 py-1 rounded-lg text-[10px] font-bold transition ${
                    riskFilter === lvl ? "bg-brand-emerald text-dark-bg" : "text-slate-400 hover:text-white"
                  }`}
                >
                  {lvl}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="text-[10px] font-bold text-slate-400 uppercase block mb-1">GIS Theme Layer</label>
            <select
              value={activeLayerId}
              onChange={(e) => setActiveLayerId(e.target.value)}
              className="w-full bg-dark-inset border border-dark-insetBorder text-white p-2 rounded-xl font-semibold"
            >
              {indicatorLayers.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="bg-dark-inset p-3.5 rounded-xl border border-dark-insetBorder flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-300">
          <div className="flex items-center space-x-2">
            <Info className="w-4 h-4 text-brand-emerald shrink-0" />
            <span>
              <strong>Coordinate Provenance Note:</strong> Settlements are positioned strictly within official Karnataka district bounding geometries (awaiting KGIS/BHUVAN cadastral village polygons for exact hamlet coordinates).
            </span>
          </div>
          <span className="font-mono text-slate-400">
            {viewMode === "clusters"
              ? `Rendering ${clusterRes?.clusters.length ?? 0} spatial clusters`
              : `Rendering ${villages?.length ?? 0} villages & ${facilities?.length ?? 0} PHCs`}
          </span>
        </div>

        <div className="bg-dark-card p-3 rounded-2xl border border-dark-cardBorder shadow-lg">
          <MapComponent
            clusters={clusterRes?.clusters || []}
            villages={villages || []}
            facilities={showFacilities ? facilities || [] : []}
            viewMode={viewMode}
            activeLayerId={activeLayerId}
            onSelectCluster={handleClusterSelect}
            onSelectVillage={(code) => setSelectedVillageCode(code)}
          />
        </div>

        <VillageProfileDrawer villageCode={selectedVillageCode} onClose={() => setSelectedVillageCode(null)} />
      </div>
    </RoleGuard>
  );
}

export default function MapPage() {
  return (
    <Suspense fallback={<div className="p-12 text-center text-slate-400 text-xs font-mono">Loading Karnataka GIS Intelligence...</div>}>
      <MapPageInner />
    </Suspense>
  );
}
