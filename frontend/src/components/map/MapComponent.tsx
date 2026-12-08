"use client";

import React, { useEffect, useState } from "react";
import { VulnerabilityBadge } from "../village/VulnerabilityBadge";
import { GeographicCluster, VillageListItem } from "@/lib/types";

interface FacilityPoint {
  facility_id: string;
  facility_name: string;
  facility_type: string;
  latitude?: number;
  longitude?: number;
  beds?: number;
  facility_status?: string;
}

interface Props {
  clusters: GeographicCluster[];
  villages: VillageListItem[];
  facilities?: FacilityPoint[];
  viewMode: "clusters" | "villages";
  activeLayerId?: string;
  onSelectCluster: (cluster: GeographicCluster) => void;
  onSelectVillage: (villageCode: number) => void;
}

interface RecenterHelperProps {
  useMapHook: () => any;
  c: [number, number];
  z: number;
}

const RecenterHelper: React.FC<RecenterHelperProps> = ({ useMapHook, c, z }) => {
  const map = useMapHook();
  useEffect(() => {
    map.setView(c, z);
  }, [map, c[0], c[1], z]);
  return null;
};

const MapComponent: React.FC<Props> = ({
  clusters,
  villages,
  facilities = [],
  viewMode,
  activeLayerId = "vulnerability",
  onSelectCluster,
  onSelectVillage,
}) => {
  const [mounted, setMounted] = useState(false);
  const [LeafletMap, setLeafletMap] = useState<any>(null);

  useEffect(() => {
    setMounted(true);
    Promise.all([import("react-leaflet"), import("leaflet")]).then(([ReactLeaflet, L]) => {
      delete (L.Icon.Default.prototype as any)._getIconUrl;
      L.Icon.Default.mergeOptions({
        iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
        iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
        shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
      });

      setLeafletMap({
        MapContainer: ReactLeaflet.MapContainer,
        TileLayer: ReactLeaflet.TileLayer,
        Circle: ReactLeaflet.Circle,
        CircleMarker: ReactLeaflet.CircleMarker,
        Popup: ReactLeaflet.Popup,
        useMap: ReactLeaflet.useMap,
      });
    });
  }, []);

  if (!mounted || !LeafletMap) {
    return (
      <div className="w-full h-[600px] bg-dark-card rounded-2xl flex items-center justify-center text-slate-400">
        <div className="text-center space-y-3">
          <div className="animate-spin w-8 h-8 border-4 border-brand-emerald border-t-transparent rounded-full mx-auto" />
          <p className="text-xs font-mono text-slate-300">Initializing Karnataka GIS Engine...</p>
        </div>
      </div>
    );
  }

  const { MapContainer, TileLayer, Circle, CircleMarker, Popup, useMap } = LeafletMap;

  const pointsToCenter =
    viewMode === "clusters"
      ? clusters.filter((c) => c.latitude && c.longitude)
      : villages.filter((v) => v.latitude && v.longitude);

  const avgLat =
    pointsToCenter.length > 0
      ? pointsToCenter.reduce((acc, c) => acc + (c.latitude || 0), 0) / pointsToCenter.length
      : 14.8;
  const avgLng =
    pointsToCenter.length > 0
      ? pointsToCenter.reduce((acc, c) => acc + (c.longitude || 0), 0) / pointsToCenter.length
      : 75.8;

  const center: [number, number] = [avgLat, avgLng];
  const targetZoom = viewMode === "clusters" ? 7 : villages.length > 400 ? 10 : 11;

  const getScoreColor = (score: number) => {
    if (score >= 70) return "#ef4444";
    if (score >= 50) return "#f97316";
    if (score >= 30) return "#f59e0b";
    return "#10b981";
  };

  const getLayerMetric = (v: VillageListItem): { label: string; value: number; color: string } => {
    switch (activeLayerId) {
      case "accessibility": {
        const val = v.healthcare_access_subscore ?? v.vulnerability_score;
        return { label: "PHC Travel Access Risk", value: val, color: getScoreColor(val) };
      }
      case "nutrition": {
        const val = v.nutrition_subscore ?? v.vulnerability_score;
        return { label: "Nutrition Risk", value: val, color: getScoreColor(val) };
      }
      case "weather": {
        const val = v.environmental_subscore ?? v.vulnerability_score;
        return { label: "Weather / Hazard Risk", value: val, color: getScoreColor(val) };
      }
      case "mmu": {
        const isPriority = v.vulnerability_score >= 50;
        return {
          label: "MMU Priority Status",
          value: v.vulnerability_score,
          color: isPriority ? "#84cc16" : "#64748b",
        };
      }
      default:
        return { label: "Composite 10-D Index", value: v.vulnerability_score, color: getScoreColor(v.vulnerability_score) };
    }
  };

  return (
    <div className="w-full h-full min-h-[600px] rounded-xl overflow-hidden border border-dark-cardBorder shadow-inner relative z-0">
      <MapContainer center={center} zoom={targetZoom} scrollWheelZoom={true} style={{ width: "100%", height: "600px" }}>
        <RecenterHelper useMapHook={useMap} c={center} z={targetZoom} />
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        {/* Statewide / District Aggregate Clusters */}
        {viewMode === "clusters" &&
          clusters.map((cl) => {
            if (!cl.latitude || !cl.longitude) return null;
            const color = getScoreColor(cl.avg_vulnerability_score);
            return (
              <Circle
                key={`${cl.cluster_type}-${cl.district_code}-${cl.taluk_code || "all"}`}
                center={[cl.latitude, cl.longitude]}
                radius={cl.cluster_type === "district" ? 16000 : 7500}
                pathOptions={{
                  color,
                  fillColor: color,
                  fillOpacity: 0.45,
                  weight: 2,
                }}
              >
                <Popup>
                  <div className="p-1 space-y-2 min-w-[210px]">
                    <div>
                      <span className="text-[10px] font-bold text-slate-500 uppercase">
                        {cl.cluster_type === "taluk" ? `${cl.district_name} District` : "Karnataka District"}
                      </span>
                      <h4 className="font-bold text-slate-900 text-sm">
                        {cl.taluk_name ? `${cl.taluk_name} Taluk` : cl.district_name}
                      </h4>
                    </div>
                    <div className="text-xs text-slate-700 space-y-1">
                      <p>Mapped Villages: <strong>{cl.village_count.toLocaleString()}</strong></p>
                      <p>Avg Vulnerability: <strong>{cl.avg_vulnerability_score}/100</strong></p>
                      <p>Critical: <strong className="text-rose-600">{cl.critical_villages}</strong> | High: <strong className="text-amber-600">{cl.high_villages}</strong></p>
                    </div>
                    <button
                      onClick={() => onSelectCluster(cl)}
                      className="w-full py-1.5 px-3 bg-slate-900 text-white text-xs font-bold rounded-lg hover:bg-emerald-700 transition"
                    >
                      Drill Down into Villages →
                    </button>
                  </div>
                </Popup>
              </Circle>
            );
          })}

        {/* Individual Villages View */}
        {viewMode === "villages" &&
          villages.map((v) => {
            if (!v.latitude || !v.longitude) return null;
            const layerMetric = getLayerMetric(v);
            const color = layerMetric.color;
            const isEstimated = v.coordinate_precision !== "LGD_MASTER_SOURCE";
            return (
              <CircleMarker
                key={v.village_code}
                center={[v.latitude, v.longitude]}
                radius={layerMetric.value >= 70 ? 7 : 5}
                pathOptions={{
                  color,
                  fillColor: color,
                  fillOpacity: isEstimated ? 0.55 : 0.85,
                  weight: isEstimated ? 1.5 : 2,
                  dashArray: isEstimated ? "3 3" : undefined,
                }}
              >
                <Popup>
                  <div className="p-1 space-y-2 min-w-[230px]">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="text-[10px] font-mono text-slate-500">LGD: {v.village_code}</span>
                        <h4 className="font-bold text-slate-900 text-sm">{v.village_name}</h4>
                        <p className="text-[11px] text-slate-500">{v.taluk_name}, {v.district_name}</p>
                      </div>
                      <VulnerabilityBadge score={v.vulnerability_score} riskLevel={v.risk_level} size="sm" />
                    </div>
                    <div className="text-[10px] text-slate-600 font-mono space-y-0.5">
                      <div>Pop: {v.population.toLocaleString()} | {layerMetric.label}: <strong>{layerMetric.value.toFixed(1)}</strong></div>
                      <div className="text-[9px] text-slate-500">
                        Location: {isEstimated ? "District-Bounded Estimate (Not Exact Village Coord)" : "LGD Source Coordinate"}
                      </div>
                    </div>
                    <button
                      onClick={() => onSelectVillage(v.village_code)}
                      className="w-full py-1.5 px-3 bg-slate-900 text-white text-xs font-bold rounded-lg hover:bg-emerald-700 transition"
                    >
                      Open 10-D Explanation Profile
                    </button>
                  </div>
                </Popup>
              </CircleMarker>
            );
          })}

        {/* Health Facilities Overlay */}
        {facilities.map((fac) => {
          if (!fac.latitude || !fac.longitude) return null;
          return (
            <CircleMarker
              key={fac.facility_id}
              center={[fac.latitude, fac.longitude]}
              radius={6}
              pathOptions={{
                color: "#0ea5e9",
                fillColor: "#38bdf8",
                fillOpacity: 0.95,
                weight: 2,
              }}
            >
              <Popup>
                <div className="p-1 text-xs space-y-1 min-w-[180px]">
                  <span className="text-[10px] font-mono font-bold text-sky-700">{fac.facility_type} • {fac.facility_id}</span>
                  <h4 className="font-bold text-slate-900">{fac.facility_name}</h4>
                  <p className="text-slate-600">Beds: {fac.beds ?? 6} | Status: {fac.facility_status || "FUNCTIONAL"}</p>
                </div>
              </Popup>
            </CircleMarker>
          );
        })}
      </MapContainer>
      <div className="bg-dark-inset/95 border-t border-dark-cardBorder px-3.5 py-2 flex flex-wrap items-center justify-between gap-2 text-[10px] text-slate-300 font-mono">
        <div className="flex flex-wrap items-center gap-3">
          <span className="font-bold text-white uppercase">Layer: {activeLayerId}</span>
          {activeLayerId === "mmu" ? (
            <>
              <span>● Green: Priority MMU Target (≥50)</span>
              <span>● Slate: Routine (&lt;50)</span>
            </>
          ) : (
            <>
              <span className="text-rose-400">● Critical ≥70</span>
              <span className="text-orange-400">● High 50–69</span>
              <span className="text-amber-400">● Medium 30–49</span>
              <span className="text-emerald-400">● Low &lt;30</span>
            </>
          )}
          <span className="text-sky-400">● Sky: PHC/CHC Facility</span>
        </div>
        <div className="text-slate-400">
          Solid ring: LGD Source | Dashed ring: District-Bounded Estimate
        </div>
      </div>
    </div>
  );
};

export default MapComponent;
