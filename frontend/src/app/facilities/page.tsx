"use client";

export const dynamic = "force-dynamic";

import React from "react";
import { useQuery } from "@tanstack/react-query";
import { apiService } from "@/lib/api";
import { useAuth } from "@/lib/AuthContext";
import { Building2 } from "lucide-react";
import { RoleGuard } from "@/components/shell/RoleGuard";

export default function FacilitiesPage() {
  const { selectedDistrict, selectedTaluk } = useAuth();

  const { data: facilities, isLoading } = useQuery({
    queryKey: ["healthFacilities", selectedDistrict, selectedTaluk],
    queryFn: () => apiService.getFacilities({ district_code: selectedDistrict, taluk_code: selectedTaluk }),
  });

  return (
    <RoleGuard allowedRoles={["STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO", "PHC_MO"]}>
      <div className="space-y-6">
        <div className="bg-dark-card border border-dark-cardBorder p-6 rounded-2xl shadow-md">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-emerald-950/80 rounded-lg text-brand-emerald border border-emerald-800/80">
              <Building2 className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-xl font-extrabold text-white">
                Health Facility Master & Staffing Registry ({facilities?.length ?? 0} Facilities in Scope)
              </h1>
              <p className="text-xs text-slate-400">
                Jurisdiction-scoped directory sourced from National Health Facility Registry / RHS Baseline.
              </p>
            </div>
          </div>
        </div>

        {isLoading ? (
          <div className="p-12 text-center text-slate-400 bg-dark-card rounded-2xl border border-dark-cardBorder text-xs">
            Loading health facilities registry...
          </div>
        ) : facilities && facilities.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {facilities.map((fac: any) => (
              <div key={fac.facility_id} className="bg-dark-card border border-dark-cardBorder rounded-2xl p-6 shadow-lg space-y-4">
                <div className="flex items-center justify-between">
                  <span className="bg-dark-inset text-slate-400 text-[10px] font-bold font-mono px-2.5 py-1 rounded-md border border-dark-insetBorder">
                    {fac.facility_id}
                  </span>
                  <span className="bg-brand-emeraldBg text-emerald-400 text-[10px] font-bold px-3 py-1 rounded-md border border-brand-emeraldBorder font-mono">
                    {fac.facility_status || "FUNCTIONAL"}
                  </span>
                </div>

                <div>
                  <div className="flex items-center space-x-2">
                    <span className="bg-emerald-950/80 text-brand-emerald font-mono font-bold text-[10px] px-2 py-0.5 rounded border border-emerald-800">
                      {fac.facility_type}
                    </span>
                    <h2 className="text-lg font-bold text-white">{fac.facility_name}</h2>
                  </div>
                  <p className="text-xs text-slate-400 mt-1 font-mono">
                    District: {fac.district_code} | Taluk: {fac.taluk_code}
                  </p>
                </div>

                <div className="bg-dark-inset border border-dark-insetBorder rounded-xl p-4 grid grid-cols-3 gap-2 text-center">
                  <div>
                    <span className="text-[10px] text-slate-400 uppercase block">Beds</span>
                    <span className="text-base font-extrabold text-white">{fac.beds}</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-400 uppercase block">Doctors</span>
                    <span className="text-base font-extrabold text-white">{fac.doctors_in_position} / {fac.doctors_sanctioned}</span>
                  </div>
                  <div>
                    <span className="text-[10px] text-slate-400 uppercase block">Nurses</span>
                    <span className="text-base font-extrabold text-white">{fac.nurses_in_position} / {fac.nurses_sanctioned}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="p-12 text-center text-slate-400 bg-dark-card rounded-2xl border border-dark-cardBorder text-xs">
            No health facilities found in your assigned jurisdiction.
          </div>
        )}
      </div>
    </RoleGuard>
  );
}
