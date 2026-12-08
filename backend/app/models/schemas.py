from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime


# Token & Auth
class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    user_name: str
    email: str
    district_code: Optional[int] = None
    taluk_code: Optional[int] = None
    facility_id: Optional[str] = None
    is_demo: bool = False
    expires_in_minutes: int = 60


class LoginRequest(BaseModel):
    email: str
    password: str


class CreateUserRequest(BaseModel):
    email: str
    password: str
    full_name: str
    role: str
    district_code: Optional[int] = None
    taluk_code: Optional[int] = None
    facility_id: Optional[str] = None


class UpdateUserRequest(BaseModel):
    role: Optional[str] = None
    district_code: Optional[int] = None
    taluk_code: Optional[int] = None
    facility_id: Optional[str] = None
    is_active: Optional[bool] = None


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str


class ResetPasswordRequest(BaseModel):
    new_password: str


class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    district_code: Optional[int] = None
    taluk_code: Optional[int] = None
    facility_id: Optional[str] = None
    is_active: bool = True
    is_demo: bool = False


# District / Taluk Summary
class DistrictSummary(BaseModel):
    district_code: int
    district_name: str
    total_villages: int
    high_risk_villages: int
    critical_villages: int = 0
    medium_risk_villages: int
    low_risk_villages: int
    avg_vulnerability_score: float


class TalukSummary(BaseModel):
    taluk_code: int
    taluk_name: str
    district_code: int
    total_villages: int
    high_risk_villages: int
    critical_villages: int = 0
    avg_vulnerability_score: float


# Village Profile & List
class VillageListItem(BaseModel):
    village_code: int
    village_name: str
    district_code: int
    district_name: str
    taluk_code: int
    taluk_name: str
    population: int
    vulnerability_score: float
    risk_level: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    coordinate_precision: Optional[str] = None
    healthcare_access_subscore: Optional[float] = None
    nutrition_subscore: Optional[float] = None
    environmental_subscore: Optional[float] = None


class VillageProfileResponse(BaseModel):
    village_code: int
    village_name: str
    district_code: int
    district_name: str
    taluk_code: int
    taluk_name: str
    gram_panchayat_name: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    coordinate_precision: Optional[str] = None
    population: int
    children_under_5: int
    elderly_population: int
    literacy_rate: float
    road_access: Optional[str] = None
    drinking_water_access: Optional[str] = None
    electricity_access: Optional[str] = None
    telecom_connectivity: Optional[str] = None
    vulnerability_score: float
    risk_level: str
    predicted_score_7d: Optional[float] = None
    scoring_version: str = "2.0.0"
    data_completeness_pct: float = 100.0
    missing_dimensions: List[str] = []
    subscores: Dict[str, float]
    top_contributing_factors: List[Dict[str, Any]]
    all_dimensions: List[Dict[str, Any]] = []
    classification_reason: str = ""
    nearest_phc_name: Optional[str] = None
    phc_match_method: Optional[str] = None
    phc_match_confidence: Optional[str] = None
    distance_to_phc_km: Optional[float] = None
    travel_time_to_phc_minutes: Optional[float] = None
    flood_prone_indicator: Optional[str] = None
    provenance_classification: str = "LGD_VILLAGE_MASTER_AGGREGATE"


# AI Recommendation & Approval
class RecommendationResponse(BaseModel):
    id: int
    village_code: int
    village_name: Optional[str] = None
    district_code: Optional[int] = None
    taluk_code: Optional[int] = None
    action: str
    reason: str
    priority: str
    expected_impact: Optional[str] = None
    required_resources: Optional[str] = None
    suggested_deadline: Optional[str] = None
    confidence: float
    status: str
    source: Optional[str] = "DETERMINISTIC_RULES_V2"
    modified_action: Optional[str] = None
    modified_resources: Optional[str] = None
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    rejection_reason: Optional[str] = None
    mission_id: Optional[int] = None


class RecommendationReviewRequest(BaseModel):
    status: str  # APPROVED, REJECTED, MODIFIED
    notes: Optional[str] = None
    modified_action: Optional[str] = None
    modified_resources: Optional[str] = None


# MMU Operations & Missions
class MMUResponse(BaseModel):
    id: int
    mmu_id: str
    mmu_name: str
    district_code: int
    taluk_code: int
    status: str
    assigned_area: Optional[str] = None
    available_from: Optional[str] = None
    data_status: str


class MMUMissionCreateRequest(BaseModel):
    mmu_id: str
    village_code: int
    mission_name: str
    scheduled_date: str
    priority: str = "HIGH"
    beneficiaries_targeted: int = 50
    recommendation_id: Optional[int] = None


class MMUMissionStatusUpdateRequest(BaseModel):
    status: str  # ASSIGNED, DISPATCHED, IN_PROGRESS, COMPLETED, CANCELLED
    beneficiaries_served: Optional[int] = None
    clinical_notes: Optional[str] = None
    outcome_summary: Optional[str] = None


class MMUMissionResponse(BaseModel):
    id: int
    mmu_id: str
    village_code: int
    village_name: Optional[str] = None
    district_code: Optional[int] = None
    taluk_code: Optional[int] = None
    recommendation_id: Optional[int] = None
    mission_name: str
    scheduled_date: str
    status: str
    priority: str
    beneficiaries_targeted: int
    beneficiaries_served: int
    clinical_notes: Optional[str] = None
    outcome_summary: Optional[str] = None
    assigned_by: str
    updated_by: Optional[str] = None
    created_at: datetime
    dispatched_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


# Alert
class AlertResponse(BaseModel):
    id: int
    village_code: Optional[int] = None
    village_name: Optional[str] = None
    district_code: int
    district_name: Optional[str] = None
    alert_type: str
    title: str
    description: str
    severity: str
    status: str
    assigned_to: Optional[str] = None
    recommended_action: Optional[str] = None
    created_at: datetime


class AlertActionRequest(BaseModel):
    action: str  # ACKNOWLEDGE, ASSIGN, RESOLVE, ESCALATE
    assigned_to: Optional[str] = None


# Data Quality & Ingestion
class DataAvailabilityItem(BaseModel):
    id: int
    dataset: str
    field: str
    source_organization: Optional[str] = None
    source_name: Optional[str] = None
    geographic_granularity: Optional[str] = None
    temporal_granularity: Optional[str] = None
    publicly_accessible: Optional[str] = None
    missingness: Optional[str] = None
    access_requirements: Optional[str] = None


# System KPIs & Overview
class ExecutiveKPIs(BaseModel):
    total_villages: int
    total_districts: int = 0
    total_taluks: int = 0
    total_facilities: int = 0
    critical_villages: int
    high_risk_villages: int
    medium_risk_villages: int
    low_risk_villages: int
    active_mmus: int
    active_missions: int = 0
    pending_deployments: int
    open_alerts: int
    avg_vulnerability_score: float
    avg_data_completeness_pct: float = 100.0
    last_scored_at: Optional[str] = None
