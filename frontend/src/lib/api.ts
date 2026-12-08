import axios from "axios";
import {
  ExecutiveKPIs,
  DistrictSummary,
  TalukSummary,
  GeographicCluster,
  VillageListItem,
  VillageProfile,
  AIRecommendation,
  MMUOperation,
  MMUMission,
  Alert,
  DataAvailabilityItem,
  AuditLogItem,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "/api/v1";

export const api = axios.create({
  baseURL: API_BASE,
});

api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("token");
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
  }
  if (config.data instanceof FormData && config.headers) {
    if (typeof (config.headers as any).delete === "function") {
      (config.headers as any).delete("Content-Type");
    } else {
      delete config.headers["Content-Type"];
    }
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (typeof window !== "undefined" && error?.response?.status === 401) {
      const path = window.location.pathname;
      if (path !== "/" && path !== "/login") {
        localStorage.removeItem("token");
        localStorage.removeItem("role");
        window.location.href = "/";
      }
    }
    return Promise.reject(error);
  }
);

export const apiService = {
  // Auth
  login: async (email: string, password: string) => {
    const res = await api.post("/auth/login", { email, password });
    return res.data;
  },
  logout: async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      // Ignore error on client cleanup
    }
  },
  getMe: async () => {
    const res = await api.get("/auth/me");
    return res.data;
  },
  registerUser: async (userData: {
    email: string;
    password: string;
    full_name: string;
    role: string;
    district_code?: number;
    taluk_code?: number;
    facility_id?: string;
  }) => {
    const res = await api.post("/auth/register", userData);
    return res.data;
  },
  listUsers: async () => {
    const res = await api.get("/auth/users");
    return res.data;
  },
  updateUser: async (
    userId: number,
    data: { role?: string; district_code?: number; taluk_code?: number; facility_id?: string; is_active?: boolean }
  ) => {
    const res = await api.patch(`/auth/users/${userId}`, data);
    return res.data;
  },
  resetUserPassword: async (userId: number, new_password: string) => {
    const res = await api.post(`/auth/users/${userId}/reset-password`, { new_password });
    return res.data;
  },

  // Geography & Villages
  getDistricts: async (): Promise<DistrictSummary[]> => {
    const res = await api.get("/geography/districts");
    return res.data;
  },
  getTaluks: async (districtCode?: number): Promise<TalukSummary[]> => {
    const res = await api.get("/geography/taluks", { params: { district_code: districtCode } });
    return res.data;
  },
  getGeographicClusters: async (
    level: "district" | "taluk",
    districtCode?: number
  ): Promise<{ level: string; total_clusters: number; clusters: GeographicCluster[] }> => {
    const res = await api.get("/geography/clusters", { params: { level, district_code: districtCode } });
    return res.data;
  },
  getVillages: async (params?: {
    district_code?: number;
    taluk_code?: number;
    risk_level?: string;
    search?: string;
    min_score?: number;
    limit?: number;
    offset?: number;
  }): Promise<VillageListItem[]> => {
    const res = await api.get("/geography/villages", { params });
    return res.data;
  },
  getVillageProfile: async (villageCode: number): Promise<VillageProfile> => {
    const res = await api.get(`/geography/villages/${villageCode}`);
    return res.data;
  },

  // Health Facilities
  getFacilities: async (params?: {
    district_code?: number;
    taluk_code?: number;
    facility_type?: string;
  }): Promise<any[]> => {
    const res = await api.get("/facilities", { params });
    return res.data;
  },

  // Vulnerability Intelligence & KPIs
  getKPIs: async (districtCode?: number, talukCode?: number): Promise<ExecutiveKPIs> => {
    const res = await api.get("/vulnerability/kpis", {
      params: { district_code: districtCode, taluk_code: talukCode },
    });
    return res.data;
  },

  // Recommendations & AI Status
  getEngineStatus: async () => {
    const res = await api.get("/recommendations/engine-status");
    return res.data;
  },
  getRecommendations: async (
    districtCode?: number,
    status?: string,
    talukCode?: number
  ): Promise<AIRecommendation[]> => {
    const res = await api.get("/recommendations", {
      params: { district_code: districtCode, taluk_code: talukCode, status },
    });
    return res.data;
  },
  reviewRecommendation: async (
    id: number,
    status: string,
    notes?: string,
    modified_action?: string,
    modified_resources?: string
  ) => {
    const res = await api.post(`/recommendations/${id}/review`, {
      status,
      notes,
      modified_action,
      modified_resources,
    });
    return res.data;
  },

  // MMU Fleet & Missions
  getMMUFleet: async (districtCode?: number): Promise<MMUOperation[]> => {
    const res = await api.get("/mmus", { params: { district_code: districtCode } });
    return res.data;
  },
  getMMUMissions: async (districtCode?: number, talukCode?: number): Promise<MMUMission[]> => {
    const res = await api.get("/mmus/missions", {
      params: { district_code: districtCode, taluk_code: talukCode },
    });
    return res.data;
  },
  dispatchMMU: async (data: {
    mmu_id: string;
    village_code: number;
    mission_name: string;
    scheduled_date: string;
    priority?: string;
    beneficiaries_targeted?: number;
    recommendation_id?: number;
  }) => {
    const res = await api.post("/mmus/dispatch", data);
    return res.data;
  },
  updateMissionStatus: async (
    missionId: number,
    data: {
      status: string;
      beneficiaries_served?: number;
      clinical_notes?: string;
      outcome_summary?: string;
    }
  ) => {
    const res = await api.patch(`/mmus/missions/${missionId}/status`, data);
    return res.data;
  },

  // Intelligent Alerts
  getAlerts: async (
    districtCode?: number,
    status?: string,
    severity?: string,
    talukCode?: number
  ): Promise<Alert[]> => {
    const res = await api.get("/alerts", {
      params: { district_code: districtCode, taluk_code: talukCode, status, severity },
    });
    return res.data;
  },
  actionAlert: async (id: number, action: string, assignedTo?: string) => {
    const res = await api.post(`/alerts/${id}/action`, { action, assigned_to: assignedTo });
    return res.data;
  },
  syncLiveWeather: async () => {
    const res = await api.post("/alerts/sync-live-weather");
    return res.data;
  },

  // Nutrition (Real DB queries)
  getNutritionSummary: async (districtCode?: number, talukCode?: number) => {
    const res = await api.get("/nutrition/summary", {
      params: { district_code: districtCode, taluk_code: talukCode },
    });
    return res.data;
  },

  // External Integrations Status
  getIntegrationsStatus: async () => {
    const res = await api.get("/integrations/status");
    return res.data;
  },

  // Reports
  generateReport: async (reportType: string, districtCode?: number, format: string = "PDF") => {
    const res = await api.post("/reports/generate", {
      report_type: reportType,
      district_code: districtCode,
      format,
    });
    return res.data;
  },
  downloadReportBlob: async (reportId: string): Promise<Blob> => {
    const res = await api.get(`/reports/${reportId}/download`, { responseType: "blob" });
    return res.data;
  },

  // Data Sources & Validated CSV Imports
  getDataSources: async (): Promise<DataAvailabilityItem[]> => {
    const res = await api.get("/data-sources");
    return res.data;
  },
  getImportSpecs: async () => {
    const res = await api.get("/data-sources/specs");
    return res.data;
  },
  getImportHistory: async () => {
    const res = await api.get("/data-sources/imports");
    return res.data;
  },
  importValidatedCsv: async (datasetKey: string, file: File, dryRun: boolean) => {
    const formData = new FormData();
    formData.append("dataset_key", datasetKey);
    formData.append("dry_run", dryRun ? "true" : "false");
    formData.append("file", file);
    const res = await api.post("/data-sources/import", formData);
    return res.data;
  },
  rollbackImport: async (importId: number) => {
    const res = await api.post(`/data-sources/imports/${importId}/rollback`);
    return res.data;
  },
  exportDatasetCsv: async (datasetKey: string): Promise<Blob> => {
    const res = await api.get(`/data-sources/export/${datasetKey}`, { responseType: "blob" });
    return res.data;
  },

  // Audit Logs
  getAuditLogs: async (): Promise<AuditLogItem[]> => {
    const res = await api.get("/audit/logs");
    return res.data;
  },
  verifyAuditChain: async () => {
    const res = await api.get("/audit/verify");
    return res.data;
  },
};
