export type UserRole =
  | "STATE_ADMIN"
  | "STATE_HEALTH_OFFICER"
  | "DHO"
  | "THO"
  | "PHC_MO"
  | "MMU_COORDINATOR"
  | "SYS_ADMIN";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  district_code?: number | null;
  taluk_code?: number | null;
  facility_id?: string | null;
  is_active?: boolean;
  is_demo?: boolean;
}

export interface ExecutiveKPIs {
  total_villages: number;
  total_districts: number;
  total_taluks: number;
  total_facilities: number;
  critical_villages: number;
  high_risk_villages: number;
  medium_risk_villages: number;
  low_risk_villages: number;
  active_mmus: number;
  active_missions: number;
  pending_deployments: number;
  open_alerts: number;
  avg_vulnerability_score: number;
  avg_data_completeness_pct: number;
  last_scored_at?: string | null;
}

export interface DistrictSummary {
  district_code: number;
  district_name: string;
  total_villages: number;
  high_risk_villages: number;
  critical_villages: number;
  medium_risk_villages: number;
  low_risk_villages: number;
  avg_vulnerability_score: number;
}

export interface TalukSummary {
  taluk_code: number;
  taluk_name: string;
  district_code: number;
  total_villages: number;
  high_risk_villages: number;
  critical_villages: number;
  avg_vulnerability_score: number;
}

export interface GeographicCluster {
  cluster_type: "district" | "taluk";
  district_code: number;
  district_name: string;
  taluk_code?: number;
  taluk_name?: string;
  village_count: number;
  latitude: number | null;
  longitude: number | null;
  avg_vulnerability_score: number;
  critical_villages: number;
  high_villages: number;
}

export interface VillageListItem {
  village_code: number;
  village_name: string;
  district_code: number;
  district_name: string;
  taluk_code: number;
  taluk_name: string;
  population: number;
  vulnerability_score: number;
  risk_level: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
  latitude?: number;
  longitude?: number;
  coordinate_precision?: string;
  healthcare_access_subscore?: number | null;
  nutrition_subscore?: number | null;
  environmental_subscore?: number | null;
}

export interface SHAPFactor {
  dimension?: string;
  factor_name: string;
  weight_pct?: number;
  dimension_score?: number;
  impact_points: number;
  is_missing_data?: boolean;
  explanation: string;
}

export interface VillageProfile {
  village_code: number;
  village_name: string;
  district_code: number;
  district_name: string;
  taluk_code: number;
  taluk_name: string;
  gram_panchayat_name?: string;
  latitude?: number;
  longitude?: number;
  coordinate_precision?: string;
  population: number;
  children_under_5: number;
  elderly_population: number;
  literacy_rate: number;
  road_access: string;
  drinking_water_access: string;
  electricity_access: string;
  telecom_connectivity: string;
  vulnerability_score: number;
  risk_level: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
  predicted_score_7d: number;
  scoring_version: string;
  data_completeness_pct: number;
  missing_dimensions: string[];
  subscores: Record<string, number>;
  top_contributing_factors: SHAPFactor[];
  all_dimensions?: SHAPFactor[];
  classification_reason?: string;
  nearest_phc_name: string;
  phc_match_method?: string;
  phc_match_confidence?: string;
  distance_to_phc_km?: number | null;
  travel_time_to_phc_minutes?: number | null;
  flood_prone_indicator: string;
  provenance_classification: string;
}

export interface AIRecommendation {
  id: number;
  village_code: number;
  village_name?: string;
  district_code?: number;
  taluk_code?: number;
  action: string;
  reason: string;
  priority: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
  expected_impact?: string;
  required_resources?: string;
  suggested_deadline?: string;
  confidence: number;
  status: string;
  source?: string;
  modified_action?: string;
  modified_resources?: string;
  approved_by?: string;
  approved_at?: string;
  rejection_reason?: string;
  mission_id?: number;
}

export interface MMUOperation {
  id: number;
  mmu_id: string;
  mmu_name: string;
  district_code: number;
  taluk_code: number;
  status: string;
  assigned_area?: string;
  available_from?: string;
  data_status: string;
}

export interface MMUMission {
  id: number;
  mmu_id: string;
  village_code: number;
  village_name?: string;
  district_code?: number;
  taluk_code?: number;
  recommendation_id?: number;
  mission_name: string;
  scheduled_date: string;
  status: string;
  priority: string;
  beneficiaries_targeted: number;
  beneficiaries_served: number;
  clinical_notes?: string;
  outcome_summary?: string;
  assigned_by: string;
  updated_by?: string;
  created_at: string;
  dispatched_at?: string;
  started_at?: string;
  completed_at?: string;
}

export interface Alert {
  id: number;
  village_code?: number;
  village_name?: string;
  district_code: number;
  district_name?: string;
  alert_type: string;
  title: string;
  description: string;
  severity: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
  status: "OPEN" | "ACKNOWLEDGED" | "ASSIGNED" | "RESOLVED" | "ESCALATED";
  assigned_to?: string;
  recommended_action?: string;
  created_at: string;
}

export interface DataAvailabilityItem {
  id: number;
  dataset: string;
  field: string;
  source_organization?: string;
  source_name?: string;
  geographic_granularity?: string;
  temporal_granularity?: string;
  publicly_accessible?: string;
  missingness?: string;
  access_requirements?: string;
}

export interface AuditLogItem {
  id: number;
  timestamp: string;
  user_id: string;
  user_role: string;
  action: string;
  resource: string;
  target_record?: string;
  outcome?: string;
  details: string;
  previous_values?: string;
  new_values?: string;
  ip_address?: string;
  prev_hash: string;
  log_hash: string;
}
