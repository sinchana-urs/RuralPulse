"use client";

import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { apiService } from "@/lib/api";
import { Shield, UserPlus, Users, X, CheckCircle2, KeyRound, ShieldCheck } from "lucide-react";
import { RoleGuard } from "@/components/shell/RoleGuard";

export default function AdminPage() {
  const queryClient = useQueryClient();
  const [showModal, setShowModal] = useState<boolean>(false);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const [fullName, setFullName] = useState<string>("");
  const [email, setEmail] = useState<string>("");
  const [password, setPassword] = useState<string>("");
  const [role, setRole] = useState<string>("DHO");
  const [districtCode, setDistrictCode] = useState<string>("524");
  const [talukCode, setTalukCode] = useState<string>("");
  const [facilityId, setFacilityId] = useState<string>("");

  const { data: districts } = useQuery({
    queryKey: ["adminDistricts"],
    queryFn: () => apiService.getDistricts(),
  });

  const { data: auditLogs, isLoading: logsLoading } = useQuery({
    queryKey: ["auditLogs"],
    queryFn: () => apiService.getAuditLogs(),
  });

  const { data: auditVerify } = useQuery({
    queryKey: ["auditVerify"],
    queryFn: () => apiService.verifyAuditChain(),
  });

  const { data: users, isLoading: usersLoading } = useQuery({
    queryKey: ["provisionedUsers"],
    queryFn: () => apiService.listUsers(),
  });

  const registerMutation = useMutation({
    mutationFn: (userData: any) => apiService.registerUser(userData),
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: ["provisionedUsers"] });
      queryClient.invalidateQueries({ queryKey: ["auditLogs"] });
      setSuccessMsg(`Account for ${data.full_name} (${data.role}) provisioned cleanly with bcrypt hashing.`);
      setErrorMsg(null);
      setShowModal(false);
      setFullName("");
      setEmail("");
      setPassword("");
    },
    onError: (err: any) => {
      setErrorMsg(err?.response?.data?.detail || "Failed to provision user account.");
      setSuccessMsg(null);
    },
  });

  const toggleActiveMutation = useMutation({
    mutationFn: ({ id, is_active }: { id: number; is_active: boolean }) =>
      apiService.updateUser(id, { is_active }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["provisionedUsers"] });
      queryClient.invalidateQueries({ queryKey: ["auditLogs"] });
    },
    onError: (err: any) => {
      setErrorMsg(err?.response?.data?.detail || "Failed to update account status.");
    },
  });

  const handleCreateAccount = (e: React.FormEvent) => {
    e.preventDefault();
    registerMutation.mutate({
      email,
      password,
      full_name: fullName,
      role,
      district_code: districtCode ? parseInt(districtCode, 10) : undefined,
      taluk_code: talukCode ? parseInt(talukCode, 10) : undefined,
      facility_id: facilityId || undefined,
    });
  };

  return (
    <RoleGuard allowedRoles={["STATE_ADMIN", "SYS_ADMIN"]}>
      <div className="space-y-6">
        <div className="bg-dark-card p-6 rounded-2xl border border-dark-cardBorder shadow-md flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2 text-purple-400 text-xs font-bold uppercase tracking-wider mb-1">
              <Shield className="w-4 h-4" />
              <span>7-ROLE USER ADMINISTRATION & DURABLE AUDIT LEDGER</span>
            </div>
            <h1 className="text-2xl font-bold text-white">System Administration & Security Governance</h1>
            <p className="text-xs text-slate-400 mt-1">
              Manage all 7 RBAC roles, jurisdiction scoping, account activation, and SHA-256 chained audit verification.
            </p>
          </div>

          <button
            onClick={() => setShowModal(true)}
            className="px-4 py-2.5 bg-brand-emerald hover:bg-emerald-400 text-dark-bg font-extrabold text-xs rounded-xl transition shadow-md flex items-center space-x-2"
          >
            <UserPlus className="w-4 h-4" />
            <span>Provision User Account</span>
          </button>
        </div>

        {successMsg && (
          <div className="bg-emerald-950/80 border border-brand-emerald p-4 rounded-xl text-brand-emerald text-xs font-bold flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <CheckCircle2 className="w-4 h-4" />
              <span>{successMsg}</span>
            </div>
            <button onClick={() => setSuccessMsg(null)}><X className="w-4 h-4" /></button>
          </div>
        )}

        {errorMsg && (
          <div className="bg-rose-950/80 border border-rose-800 p-4 rounded-xl text-rose-300 text-xs font-bold flex items-center justify-between">
            <span>{errorMsg}</span>
            <button onClick={() => setErrorMsg(null)}><X className="w-4 h-4" /></button>
          </div>
        )}

        {/* User Registry */}
        <div className="bg-dark-card border border-dark-cardBorder rounded-2xl shadow-md overflow-hidden">
          <div className="p-4 bg-dark-inset border-b border-dark-insetBorder flex items-center justify-between">
            <div className="flex items-center space-x-2 text-xs font-bold text-slate-200 uppercase tracking-wider">
              <Users className="w-4 h-4 text-brand-emerald" />
              <span>User Registry (7-Role Access Model)</span>
            </div>
            <span className="bg-dark-card text-slate-300 text-xs font-mono font-bold px-2.5 py-0.5 rounded border border-dark-cardBorder">
              {users?.length || 0} Accounts
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="bg-dark-inset text-slate-300 font-bold border-b border-dark-insetBorder uppercase">
                <tr>
                  <th className="p-3">ID</th>
                  <th className="p-3">Full Name</th>
                  <th className="p-3">Email</th>
                  <th className="p-3">Role</th>
                  <th className="p-3">Jurisdiction</th>
                  <th className="p-3">Type</th>
                  <th className="p-3">Status</th>
                  <th className="p-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-insetBorder text-slate-200">
                {usersLoading ? (
                  <tr><td colSpan={8} className="p-6 text-center text-slate-400">Loading users...</td></tr>
                ) : (
                  users?.map((u: any) => (
                    <tr key={u.id} className="hover:bg-dark-inset/50 transition">
                      <td className="p-3 font-bold text-slate-500">#{u.id}</td>
                      <td className="p-3 font-bold text-white font-sans">{u.full_name}</td>
                      <td className="p-3 text-slate-300">{u.email}</td>
                      <td className="p-3 font-bold text-brand-emerald">{u.role}</td>
                      <td className="p-3 text-slate-400">
                        {u.district_code
                          ? `Dist: ${u.district_code}${u.taluk_code ? ` / Taluk: ${u.taluk_code}` : ""}${u.facility_id ? ` / ${u.facility_id}` : ""}`
                          : "Statewide"}
                      </td>
                      <td className="p-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${u.is_demo ? "bg-amber-950 text-amber-300 border border-amber-800" : "bg-slate-800 text-slate-300"}`}>
                          {u.is_demo ? "DEMO" : "STANDARD"}
                        </span>
                      </td>
                      <td className="p-3">
                        <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${u.is_active ? "bg-emerald-950 text-emerald-400" : "bg-rose-950 text-rose-400"}`}>
                          {u.is_active ? "ACTIVE" : "DISABLED"}
                        </span>
                      </td>
                      <td className="p-3 text-right">
                        <button
                          onClick={() => toggleActiveMutation.mutate({ id: u.id, is_active: !u.is_active })}
                          className="px-2.5 py-1 bg-dark-inset hover:bg-dark-sidebar border border-dark-insetBorder rounded-lg text-[11px] font-bold"
                        >
                          {u.is_active ? "Deactivate" : "Activate"}
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Durable Audit Ledger */}
        <div className="bg-dark-card border border-dark-cardBorder rounded-2xl shadow-md overflow-hidden">
          <div className="p-4 bg-dark-inset border-b border-dark-insetBorder flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-bold text-slate-200 uppercase tracking-wider flex items-center space-x-2">
              <ShieldCheck className="w-4 h-4 text-brand-emerald" />
              <span>Tamper-Evident Audit Ledger (DB Chain + External Archive)</span>
            </span>
            <span
              className={`text-xs font-mono font-bold px-2.5 py-0.5 rounded border ${
                auditVerify?.chain_valid
                  ? "bg-emerald-950/80 text-brand-emerald border-emerald-800"
                  : "bg-amber-950/80 text-amber-300 border-amber-800"
              }`}
            >
              {auditVerify ? `${auditVerify.status} (${auditVerify.total_records} records | Archive: ${auditVerify.external_archive_present ? "ACTIVE" : "NONE"})` : "Checking..."}
            </span>
          </div>

          <div className="overflow-x-auto max-h-[420px]">
            <table className="w-full text-left text-xs font-mono">
              <thead className="bg-dark-inset text-slate-300 font-bold border-b border-dark-insetBorder uppercase sticky top-0">
                <tr>
                  <th className="p-3">ID</th>
                  <th className="p-3">Timestamp</th>
                  <th className="p-3">Actor</th>
                  <th className="p-3">Role</th>
                  <th className="p-3">Action</th>
                  <th className="p-3">Outcome</th>
                  <th className="p-3">Target</th>
                  <th className="p-3">Hash</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-dark-insetBorder text-slate-200">
                {logsLoading ? (
                  <tr><td colSpan={8} className="p-8 text-center text-slate-400">Loading audit logs...</td></tr>
                ) : (
                  auditLogs?.map((log) => (
                    <tr key={log.id} className="hover:bg-dark-inset/50 transition">
                      <td className="p-3 font-bold text-slate-500">#{log.id}</td>
                      <td className="p-3 text-slate-400">{new Date(log.timestamp).toLocaleString()}</td>
                      <td className="p-3 font-bold text-white">{log.user_id}</td>
                      <td className="p-3 text-brand-emerald font-bold">{log.user_role}</td>
                      <td className="p-3 font-bold text-purple-400">{log.action}</td>
                      <td className="p-3">
                        <span className={`px-1.5 py-0.5 rounded text-[10px] ${log.outcome === "SUCCESS" ? "text-emerald-400" : "text-rose-400"}`}>
                          {log.outcome}
                        </span>
                      </td>
                      <td className="p-3 text-slate-300">{log.target_record || log.resource}</td>
                      <td className="p-3 text-slate-500 text-[10px] truncate max-w-[140px]">{log.log_hash}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Provisioning Modal */}
        {showModal && (
          <div className="fixed inset-0 z-50 overflow-y-auto bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
            <div className="bg-dark-card border border-dark-cardBorder rounded-2xl w-full max-w-lg shadow-2xl overflow-hidden">
              <div className="bg-dark-bg p-5 border-b border-dark-cardBorder flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <KeyRound className="w-5 h-5 text-brand-emerald" />
                  <div>
                    <h3 className="text-base font-bold text-white">Provision System User Account</h3>
                    <p className="text-xs text-slate-400">Stored with salted bcrypt (cost factor 12)</p>
                  </div>
                </div>
                <button onClick={() => setShowModal(false)} className="text-slate-400 hover:text-white">
                  <X className="w-5 h-5" />
                </button>
              </div>

              <form onSubmit={handleCreateAccount} className="p-6 space-y-3.5 text-xs">
                {errorMsg && (
                  <div className="bg-rose-950/80 border border-rose-800 p-3 rounded-xl text-rose-200 text-xs font-semibold">
                    {errorMsg}
                  </div>
                )}
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Full Name *</label>
                  <input type="text" required value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full bg-dark-inset border border-dark-insetBorder text-white p-2.5 rounded-xl" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Email Address *</label>
                  <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="w-full bg-dark-inset border border-dark-insetBorder text-white p-2.5 rounded-xl font-mono" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Password (min 8 chars, letters + digit) *</label>
                  <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)} className="w-full bg-dark-inset border border-dark-insetBorder text-white p-2.5 rounded-xl font-mono" />
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Assigned Role (7-Role RBAC) *</label>
                  <select value={role} onChange={(e) => setRole(e.target.value)} className="w-full bg-dark-inset border border-dark-insetBorder text-white p-2.5 rounded-xl">
                    <option value="STATE_ADMIN">State Health Administrator (STATE_ADMIN)</option>
                    <option value="STATE_HEALTH_OFFICER">State Health Officer (STATE_HEALTH_OFFICER)</option>
                    <option value="DHO">District Health Officer (DHO)</option>
                    <option value="THO">Taluk Health Officer (THO)</option>
                    <option value="PHC_MO">PHC Medical Officer (PHC_MO)</option>
                    <option value="MMU_COORDINATOR">MMU Coordinator (MMU_COORDINATOR)</option>
                    <option value="SYS_ADMIN">System Administrator (SYS_ADMIN)</option>
                  </select>
                </div>
                <div>
                  <label className="block text-slate-300 font-semibold mb-1">Assigned District Scope</label>
                  <select value={districtCode} onChange={(e) => setDistrictCode(e.target.value)} className="w-full bg-dark-inset border border-dark-insetBorder text-white p-2.5 rounded-xl">
                    <option value="">Statewide (All 31 Districts)</option>
                    {districts?.map((d) => (
                      <option key={d.district_code} value={d.district_code}>
                        {d.district_name} ({d.district_code})
                      </option>
                    ))}
                  </select>
                </div>
                {(role === "THO" || role === "PHC_MO") && (
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block text-slate-300 font-semibold mb-1">Taluk Code *</label>
                      <input type="number" required value={talukCode} onChange={(e) => setTalukCode(e.target.value)} placeholder="e.g. 5446" className="w-full bg-dark-inset border border-dark-insetBorder text-white p-2.5 rounded-xl font-mono" />
                    </div>
                    {role === "PHC_MO" && (
                      <div>
                        <label className="block text-slate-300 font-semibold mb-1">Facility ID *</label>
                        <input type="text" required value={facilityId} onChange={(e) => setFacilityId(e.target.value)} placeholder="e.g. KA-PHC-10011" className="w-full bg-dark-inset border border-dark-insetBorder text-white p-2.5 rounded-xl font-mono" />
                      </div>
                    )}
                  </div>
                )}

                <div className="pt-3 flex justify-end space-x-2">
                  <button type="button" onClick={() => setShowModal(false)} className="px-4 py-2 bg-dark-inset text-slate-300 rounded-xl border border-dark-insetBorder">Cancel</button>
                  <button type="submit" disabled={registerMutation.isPending} className="px-4 py-2 bg-brand-emerald text-dark-bg font-extrabold rounded-xl">
                    {registerMutation.isPending ? "Saving..." : "Provision Account"}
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
