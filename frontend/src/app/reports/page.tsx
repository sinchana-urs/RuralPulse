"use client";

import React, { useEffect, useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { apiService } from "@/lib/api";
import { useAuth } from "@/lib/AuthContext";
import { FileText, Download, FileSpreadsheet } from "lucide-react";
import { RoleGuard } from "@/components/shell/RoleGuard";

export default function ReportsPage() {
  const { selectedDistrict } = useAuth();
  const [reportType, setReportType] = useState<string>("DISTRICT_HEALTH_REPORT");
  const [format, setFormat] = useState<string>("PDF");
  const [districtCode, setDistrictCode] = useState<number | undefined>(selectedDistrict);
  const [generatedReport, setGeneratedReport] = useState<any>(null);
  const [downloadErr, setDownloadErr] = useState<string | null>(null);

  useEffect(() => {
    if (selectedDistrict !== undefined) {
      setDistrictCode(selectedDistrict);
    }
  }, [selectedDistrict]);

  const { data: districts } = useQuery({
    queryKey: ["reportDistricts"],
    queryFn: () => apiService.getDistricts(),
  });

  const reportMutation = useMutation({
    mutationFn: () => apiService.generateReport(reportType, districtCode, format),
    onSuccess: (data) => {
      setDownloadErr(null);
      setGeneratedReport(data);
    },
  });

  const handleGenerate = (e: React.FormEvent) => {
    e.preventDefault();
    reportMutation.mutate();
  };

  const handleDownload = async () => {
    if (!generatedReport?.report_id) return;
    try {
      setDownloadErr(null);
      const blob = await apiService.downloadReportBlob(generatedReport.report_id);
      const reportFmt = String(generatedReport.format || "PDF").toUpperCase();
      const ext = reportFmt === "CSV" ? "csv" : "pdf";
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `${generatedReport.report_id}.${ext}`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setDownloadErr(err?.response?.data?.detail || "Failed to download report.");
    }
  };

  const isDistrictLocked = selectedDistrict !== undefined;

  return (
    <RoleGuard allowedRoles={["STATE_ADMIN", "STATE_HEALTH_OFFICER", "DHO", "THO", "SYS_ADMIN"]}>
      <div className="space-y-6">
        <div className="bg-dark-card p-6 rounded-2xl border border-dark-cardBorder shadow-md">
          <div className="flex items-center space-x-2 text-brand-emerald text-xs font-bold uppercase tracking-wider mb-1">
            <FileText className="w-4 h-4" />
            <span>OFFICIAL REPORTING & AUDITABLE EXPORTS</span>
          </div>
          <h1 className="text-2xl font-bold text-white">Health Administration & Provenance Reports</h1>
          <p className="text-xs text-slate-400 mt-1">
            Generate genuine PDF and CSV reports persisted in the database and restricted to your authorized jurisdiction.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="bg-dark-card border border-dark-cardBorder rounded-2xl p-6 shadow-md space-y-4">
            <h2 className="text-base font-bold text-white border-b border-dark-cardBorder pb-3">Configuration</h2>
            <form onSubmit={handleGenerate} className="space-y-4 text-xs">
              <div>
                <label className="font-bold text-slate-300 block mb-1">Report Type</label>
                <select value={reportType} onChange={(e) => setReportType(e.target.value)} className="w-full p-2.5 border border-dark-insetBorder rounded-xl bg-dark-inset font-semibold text-white">
                  <option value="DISTRICT_HEALTH_REPORT">District Vulnerability Summary</option>
                  <option value="HIGH_RISK_REGISTER">High-Risk Village Register</option>
                  <option value="MMU_MISSION_LOG">MMU Fleet Mission Log</option>
                  <option value="DATA_PROVENANCE_MATRIX">Data Provenance Audit Report</option>
                </select>
              </div>

              <div>
                <label className="font-bold text-slate-300 block mb-1">Target District Scope</label>
                <select
                  disabled={isDistrictLocked}
                  value={districtCode ?? ""}
                  onChange={(e) => setDistrictCode(e.target.value ? Number(e.target.value) : undefined)}
                  className="w-full p-2.5 border border-dark-insetBorder rounded-xl bg-dark-inset font-semibold text-white disabled:opacity-60"
                >
                  {!isDistrictLocked && <option value="">Statewide (All 31 Districts)</option>}
                  {districts?.map((d) => (
                    <option key={d.district_code} value={d.district_code}>
                      {d.district_name} (Code {d.district_code})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="font-bold text-slate-300 block mb-1">Export Format</label>
                <div className="grid grid-cols-2 gap-2">
                  {["PDF", "CSV"].map((fmt) => (
                    <button
                      key={fmt}
                      type="button"
                      onClick={() => setFormat(fmt)}
                      className={`py-2 rounded-xl font-bold border ${
                        format === fmt ? "bg-brand-emerald text-dark-bg border-brand-emerald" : "bg-dark-inset text-slate-300 border-dark-insetBorder"
                      }`}
                    >
                      {fmt}
                    </button>
                  ))}
                </div>
              </div>

              {reportMutation.isError && (
                <div className="p-2.5 bg-rose-950/80 border border-rose-800 rounded-xl text-rose-300 text-xs">
                  Failed to generate report. Verify API connectivity and permissions.
                </div>
              )}

              <button
                type="submit"
                disabled={reportMutation.isPending}
                className="w-full py-3 bg-brand-emerald hover:bg-emerald-400 text-dark-bg font-extrabold text-xs rounded-xl flex items-center justify-center space-x-2"
              >
                <FileSpreadsheet className="w-4 h-4" />
                <span>{reportMutation.isPending ? "Generating..." : "Generate Report"}</span>
              </button>
            </form>
          </div>

          <div className="lg:col-span-2 bg-dark-card border border-dark-cardBorder rounded-2xl p-6 shadow-md space-y-4">
            <div className="flex items-center justify-between border-b border-dark-cardBorder pb-3">
              <h2 className="text-base font-bold text-white">Document Preview & Binary Download</h2>
              {generatedReport && (
                <button
                  onClick={handleDownload}
                  className="px-4 py-1.5 bg-brand-emerald hover:bg-emerald-400 text-dark-bg font-extrabold text-xs rounded-xl flex items-center space-x-1.5"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Download Verified {generatedReport.format || format}</span>
                </button>
              )}
            </div>

            {downloadErr && (
              <div className="p-2.5 bg-rose-950/80 border border-rose-800 rounded-xl text-rose-300 text-xs">
                {downloadErr}
              </div>
            )}

            {generatedReport ? (
              <div className="space-y-3">
                <div className="bg-emerald-950/60 border border-emerald-800 p-3 rounded-xl text-xs text-brand-emerald flex items-center justify-between">
                  <span className="font-mono font-bold">ID: {generatedReport.report_id}</span>
                  <span>{generatedReport.summary}</span>
                </div>
                <pre className="bg-dark-inset text-slate-200 font-mono text-xs p-4 rounded-xl border border-dark-insetBorder overflow-x-auto whitespace-pre-wrap max-h-[450px]">
                  {generatedReport.content_text}
                </pre>
              </div>
            ) : (
              <div className="p-16 text-center text-slate-400 text-xs">
                Select parameters and click Generate Report.
              </div>
            )}
          </div>
        </div>
      </div>
    </RoleGuard>
  );
}
