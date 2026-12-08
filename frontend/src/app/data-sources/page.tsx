"use client";

import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiService } from "@/lib/api";
import { Database, Upload, Download, RotateCcw, CheckCircle2, AlertTriangle } from "lucide-react";
import { RoleGuard } from "@/components/shell/RoleGuard";

export default function DataSourcesPage() {
  const queryClient = useQueryClient();
  const [datasetKey, setDatasetKey] = useState<string>("anganwadi_nutrition");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [dryRun, setDryRun] = useState<boolean>(true);
  const [importResult, setImportResult] = useState<any>(null);
  const [importErr, setImportErr] = useState<any>(null);

  const { data: sources } = useQuery({
    queryKey: ["dataSources"],
    queryFn: () => apiService.getDataSources(),
  });

  const { data: specs } = useQuery({
    queryKey: ["importSpecs"],
    queryFn: () => apiService.getImportSpecs(),
  });

  const { data: importHistory } = useQuery({
    queryKey: ["importHistory"],
    queryFn: () => apiService.getImportHistory(),
  });

  const importMutation = useMutation({
    mutationFn: () => {
      if (!selectedFile) throw new Error("No CSV file selected");
      return apiService.importValidatedCsv(datasetKey, selectedFile, dryRun);
    },
    onSuccess: (res) => {
      setImportResult(res);
      setImportErr(null);
      queryClient.invalidateQueries({ queryKey: ["importHistory"] });
      queryClient.invalidateQueries({ queryKey: ["nutritionSummary"] });
    },
    onError: (err: any) => {
      setImportErr(err?.response?.data?.detail || "CSV validation failed.");
      setImportResult(null);
      queryClient.invalidateQueries({ queryKey: ["importHistory"] });
    },
  });

  const rollbackMutation = useMutation({
    mutationFn: (id: number) => apiService.rollbackImport(id),
    onSuccess: (res) => {
      setImportResult({ message: `Rolled back snapshot: ${res.restored_snapshot}` });
      setImportErr(null);
      queryClient.invalidateQueries({ queryKey: ["importHistory"] });
    },
    onError: (err: any) => {
      setImportErr(err?.response?.data?.detail || "Snapshot rollback failed.");
      setImportResult(null);
    },
  });

  const handleExport = async (key: string) => {
    try {
      setImportErr(null);
      const blob = await apiService.exportDatasetCsv(key);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `ruralpulse_${key}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err: any) {
      setImportErr(err?.response?.data?.detail || `Failed to export ${key} CSV.`);
    }
  };

  return (
    <RoleGuard allowedRoles={["SYS_ADMIN", "STATE_ADMIN"]}>
      <div className="space-y-6">
        <div className="bg-dark-card p-6 rounded-2xl border border-dark-cardBorder shadow-md flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2 text-brand-emerald text-xs font-bold uppercase tracking-wider mb-1">
              <Database className="w-4 h-4" />
              <span>VALIDATED DATA MANAGEMENT, CSV IMPORT & PROVENANCE MATRIX</span>
            </div>
            <h1 className="text-2xl font-bold text-white">Data Governance, Validated Import & Exports</h1>
            <p className="text-xs text-slate-400 mt-1">
              Enforces schema validation, duplicate key checks, LGD village_code foreign-key checks, and pre-commit SQLite backup snapshots.
            </p>
          </div>

          <div className="flex flex-wrap gap-2 text-xs">
            <button onClick={() => handleExport("vulnerability_scores")} className="px-3 py-2 bg-dark-inset hover:bg-brand-emerald hover:text-dark-bg border border-dark-insetBorder rounded-xl font-bold flex items-center space-x-1.5">
              <Download className="w-3.5 h-3.5" />
              <span>Export Scores CSV</span>
            </button>
            <button onClick={() => handleExport("health_facilities")} className="px-3 py-2 bg-dark-inset hover:bg-brand-emerald hover:text-dark-bg border border-dark-insetBorder rounded-xl font-bold flex items-center space-x-1.5">
              <Download className="w-3.5 h-3.5" />
              <span>Export Facilities CSV</span>
            </button>
          </div>
        </div>

        {/* Validated CSV Upload Panel */}
        <div className="bg-dark-card border border-dark-cardBorder rounded-2xl p-6 space-y-4">
          <h2 className="text-base font-bold text-white flex items-center space-x-2">
            <Upload className="w-4 h-4 text-brand-emerald" />
            <span>Validated CSV Data Import (Atomic with Pre-Commit Backup)</span>
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div>
              <label className="block text-slate-300 font-semibold mb-1">Target Dataset Schema</label>
              <select value={datasetKey} onChange={(e) => setDatasetKey(e.target.value)} className="w-full bg-dark-inset border border-dark-insetBorder text-white p-2.5 rounded-xl">
                {specs?.map((s: any) => (
                  <option key={s.dataset_key} value={s.dataset_key}>{s.label} ({s.dataset_key})</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-slate-300 font-semibold mb-1">Select UTF-8 CSV File</label>
              <input
                type="file"
                accept=".csv"
                onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                className="w-full bg-dark-inset border border-dark-insetBorder text-slate-300 p-2 rounded-xl text-xs"
              />
            </div>

            <div className="flex items-end space-x-3">
              <label className="flex items-center space-x-2 text-slate-300 cursor-pointer pb-2">
                <input type="checkbox" checked={dryRun} onChange={(e) => setDryRun(e.target.checked)} />
                <span>Dry-Run Validate Only</span>
              </label>
              <button
                disabled={!selectedFile || importMutation.isPending}
                onClick={() => importMutation.mutate()}
                className="px-4 py-2.5 bg-brand-emerald hover:bg-emerald-400 text-dark-bg font-extrabold rounded-xl disabled:opacity-50"
              >
                {importMutation.isPending ? "Validating..." : dryRun ? "Run Schema Check" : "Validate & Commit"}
              </button>
            </div>
          </div>

          {importResult && (
            <div className="bg-emerald-950/70 border border-brand-emerald p-3.5 rounded-xl text-xs text-emerald-200 flex items-center space-x-2">
              <CheckCircle2 className="w-4 h-4 text-brand-emerald shrink-0" />
              <span>{importResult.message}</span>
            </div>
          )}

          {importErr && (
            <div className="bg-rose-950/70 border border-rose-800 p-3.5 rounded-xl text-xs text-rose-200 space-y-1">
              <div className="flex items-center space-x-2 font-bold">
                <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
                <span>
                  {typeof importErr === "string"
                    ? importErr
                    : Array.isArray(importErr)
                    ? importErr.map((item: any) => item?.msg || JSON.stringify(item)).join("; ")
                    : importErr.message || importErr.error || "CSV validation or upload failed."}
                </span>
              </div>
              {importErr?.validation_errors && (
                <ul className="list-disc pl-5 font-mono text-[11px] text-rose-300">
                  {importErr.validation_errors.slice(0, 5).map((e: any, i: number) => (
                    <li key={i}>
                      {typeof e === "string"
                        ? e
                        : `Row ${e.row_number ?? "?"} [${e.field ?? e.error_code ?? "VALIDATION"}]: ${e.reason || JSON.stringify(e)}`}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>

        {/* Import History */}
        <div className="bg-dark-card border border-dark-cardBorder rounded-2xl shadow-md overflow-hidden">
          <div className="p-4 bg-dark-inset border-b border-dark-insetBorder text-xs font-bold text-white uppercase">
            Persistent Data Import History & Rollback Snapshots
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="bg-dark-inset text-slate-300 border-b border-dark-insetBorder">
                <tr>
                  <th className="p-3">ID</th>
                  <th className="p-3">Dataset</th>
                  <th className="p-3">File</th>
                  <th className="p-3">Status</th>
                  <th className="p-3">Rows (Ins/Upd/Rej)</th>
                  <th className="p-3">Uploaded By</th>
                  <th className="p-3 text-right">Rollback</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-insetBorder text-slate-200">
                {importHistory?.length > 0 ? importHistory.map((h: any) => (
                  <tr key={h.id}>
                    <td className="p-3">#{h.id}</td>
                    <td className="p-3 text-brand-emerald">{h.dataset_key}</td>
                    <td className="p-3">{h.filename}</td>
                    <td className="p-3 font-bold">{h.status}</td>
                    <td className="p-3">{h.rows_inserted} / {h.rows_updated} / {h.rows_rejected}</td>
                    <td className="p-3">{h.uploaded_by}</td>
                    <td className="p-3 text-right">
                      {h.backup_snapshot && h.status === "COMMITTED" && (
                        <button onClick={() => rollbackMutation.mutate(h.id)} className="px-2.5 py-1 bg-rose-950 border border-rose-800 text-rose-300 rounded-lg inline-flex items-center space-x-1">
                          <RotateCcw className="w-3 h-3" />
                          <span>Restore Snapshot</span>
                        </button>
                      )}
                    </td>
                  </tr>
                )) : (
                  <tr><td colSpan={7} className="p-6 text-center text-slate-400">No CSV imports executed yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Availability Matrix */}
        <div className="bg-dark-card border border-dark-cardBorder rounded-2xl shadow-md overflow-hidden">
          <div className="p-4 bg-dark-inset border-b border-dark-insetBorder text-xs font-bold text-white uppercase">
            10-Layer Data Source Availability & Governance Matrix
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-dark-inset text-slate-300 font-bold border-b border-dark-insetBorder uppercase">
                <tr>
                  <th className="p-3">Dataset Domain</th>
                  <th className="p-3">Source Organization</th>
                  <th className="p-3">Granularity</th>
                  <th className="p-3">Access Classification</th>
                  <th className="p-3">Missingness</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-insetBorder text-slate-200">
                {sources?.map((s) => (
                  <tr key={s.id}>
                    <td className="p-3 font-bold text-white">{s.dataset}</td>
                    <td className="p-3 text-slate-300">{s.source_organization}</td>
                    <td className="p-3 font-mono text-slate-400">{s.geographic_granularity}</td>
                    <td className="p-3 font-mono">{s.publicly_accessible === "YES" ? "PUBLIC BASELINE" : "PROTECTED / GOVT AUTH"}</td>
                    <td className="p-3 font-mono">{s.missingness}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </RoleGuard>
  );
}
