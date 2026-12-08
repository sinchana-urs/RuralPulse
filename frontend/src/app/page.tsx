"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/AuthContext";
import { apiService } from "@/lib/api";
import { Activity, ArrowRight, Lock, Mail, ShieldAlert } from "lucide-react";
import { UserRole } from "@/lib/types";

export default function LoginPage() {
  const router = useRouter();
  const { login } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const routeByRole = (role: UserRole) => {
    const defaultRoutes: Record<UserRole, string> = {
      STATE_ADMIN: "/dashboard",
      STATE_HEALTH_OFFICER: "/dashboard",
      DHO: "/dashboard",
      THO: "/dashboard",
      PHC_MO: "/villages",
      MMU_COORDINATOR: "/mmu",
      SYS_ADMIN: "/admin",
    };
    router.push(defaultRoutes[role] || "/dashboard");
  };

  const performLogin = async (loginEmail: string, loginPass: string) => {
    setLoading(true);
    setError("");
    try {
      const data = await apiService.login(loginEmail, loginPass);
      login(data.access_token, {
        id: 0,
        email: data.email || loginEmail,
        full_name: data.user_name,
        role: data.role as UserRole,
        district_code: data.district_code,
        taluk_code: data.taluk_code,
        facility_id: data.facility_id,
        is_demo: data.is_demo,
      });
      routeByRole(data.role as UserRole);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Invalid login credentials. Please verify your email and password.");
    } finally {
      setLoading(false);
    }
  };

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    await performLogin(email, password);
  };

  return (
    <div className="min-h-screen bg-slate-950 flex flex-col justify-between p-6 relative overflow-hidden">
      <div className="max-w-6xl mx-auto w-full flex items-center justify-between z-10">
        <div className="flex items-center space-x-3">
          <div className="bg-emerald-500 p-2 rounded-lg text-slate-950 font-bold">
            <Activity className="w-6 h-6 stroke-[2.5]" />
          </div>
          <div>
            <span className="font-extrabold text-lg text-white tracking-wide uppercase flex items-center space-x-1.5">
              <span>RuralPulse</span>
              <span className="text-emerald-400 text-xs font-mono ml-2">[7-ROLE RBAC PORTAL]</span>
            </span>
            <p className="text-xs text-slate-400">Karnataka Rural Healthcare Intelligence & Spatial Decision Support</p>
          </div>
        </div>
      </div>

      <div className="max-w-lg mx-auto w-full bg-slate-900/95 border border-slate-800 p-7 rounded-2xl shadow-2xl z-10 space-y-5 my-4">
        <div className="text-center space-y-1.5">
          <h1 className="text-3xl font-black text-white">
            <span className="text-emerald-400">Rural</span>Pulse
          </h1>
          <p className="text-xs text-slate-400">
            Administrative Decision Support System (Not a Clinical Diagnosis Tool)
          </p>
        </div>

        {error && (
          <div className="bg-rose-950/80 border border-rose-800 text-rose-300 text-xs p-3 rounded-lg text-center font-medium">
            {error}
          </div>
        )}

        <form onSubmit={handleLogin} className="space-y-3.5">
          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-300">Account Email</label>
            <div className="relative">
              <Mail className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                className="w-full pl-9 pr-4 py-2 bg-slate-800 border border-slate-700 rounded-lg text-sm text-white focus:outline-none focus:border-emerald-500"
                placeholder="Enter assigned account email"
              />
            </div>
          </div>

          <div className="space-y-1">
            <label className="text-xs font-semibold text-slate-300">Password</label>
            <div className="relative">
              <Lock className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full pl-9 pr-4 py-2 bg-slate-800 border border-slate-700 rounded-lg text-sm text-white focus:outline-none focus:border-emerald-500"
                placeholder="••••••••"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-sm font-extrabold rounded-lg shadow-md transition flex items-center justify-center space-x-2 disabled:opacity-60"
          >
            <span>{loading ? "Authenticating..." : "Sign In"}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </form>

        <div className="pt-4 border-t border-slate-800 space-y-2 text-center">
          <div className="flex items-center justify-center space-x-1.5 text-[11px] text-amber-400 font-semibold uppercase tracking-wider">
            <ShieldAlert className="w-3.5 h-3.5" />
            <span>Authorized Personnel & Evaluation Accounts Only</span>
          </div>
          <p className="text-[11px] text-slate-400 leading-relaxed">
            Sign in with credentials provisioned by your System Administrator or via local{" "}
            <code className="text-emerald-400 font-mono">seed_data.py</code> initialization.
          </p>
        </div>
      </div>

      <div className="max-w-6xl mx-auto w-full text-center text-xs text-slate-500 z-10">
        Prototype System for Evaluation • Srinivas University Institute of Engineering and Technology
      </div>
    </div>
  );
}
