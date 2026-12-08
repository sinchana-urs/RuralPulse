from typing import List, Dict, Any
from app.config import settings


def get_integration_registry() -> List[Dict[str, Any]]:
    """
    Honest, code-verified registry of external government & AI integrations.
    Never fabricates live connections when credentials or departmental permissions are absent.
    """
    hmis_ready = bool(settings.HMIS_API_URL and settings.HMIS_API_KEY)
    poshan_ready = bool(settings.POSHAN_API_URL and settings.POSHAN_API_KEY)
    imd_ready = bool(settings.IMD_API_URL and settings.IMD_API_KEY)
    dvdms_ready = bool(settings.DVDMS_API_URL and settings.DVDMS_CLIENT_ID)
    gps108_ready = bool(settings.GPS_108_API_URL and settings.GPS_108_API_KEY)
    abdm_ready = bool(settings.ABDM_BASE_URL and settings.ABDM_CLIENT_ID)
    wx_ready = bool(settings.WATSONX_API_KEY and settings.WATSONX_PROJECT_ID)
    groq_ready = bool(settings.GROQ_API_KEY)

    return [
        {
            "key": "karnataka_hmis",
            "name": "Karnataka HMIS (Health Management Information System)",
            "system_owner": "MoHFW / State Health Society (NHM Karnataka)",
            "data_required": "Facility-level OPD/IPD, ANC registrations, institutional deliveries, immunization counts",
            "auth_method": "Departmental OAuth2 / Mutual TLS Client Certificate",
            "exchange_mechanism": "REST JSON API or Verified Monthly CSV Batch Extract",
            "data_format": "JSON / CSV (LGD & NIN Facility Codes)",
            "update_frequency": "Monthly (Scheduled Batch) / Daily Sync (Production Target)",
            "permission_requirements": "Formal Data-Sharing MOU + NHM Karnataka IT Cell Approval",
            "integration_status": "CONNECTED" if hmis_ready else "INTEGRATION_READY_NOT_CONNECTED",
            "fallback_mode": "Operates on pre-loaded verified CSV baseline (`04_health_service_utilization.csv`, `05_health_indicators.csv`).",
            "configured": hmis_ready,
        },
        {
            "key": "poshan_tracker",
            "name": "Poshan Tracker (Anganwadi Nutrition Surveillance)",
            "system_owner": "Ministry of Women & Child Development (WCD) / Dept of WCD Karnataka",
            "data_required": "Sector/village aggregate screened children, SAM/MAM case counts",
            "auth_method": "Inter-Departmental API Gateway Token",
            "exchange_mechanism": "Aggregated REST Sync (Zero Individual PII)",
            "data_format": "JSON / Standardized CSV",
            "update_frequency": "Fortnightly / Monthly",
            "permission_requirements": "WCD Inter-Departmental Data Sharing Sanction",
            "integration_status": "CONNECTED" if poshan_ready else "INTEGRATION_READY_NOT_CONNECTED",
            "fallback_mode": "Operates on baseline dataset (`06_karnataka_anganwadi_nutrition.csv`, 480 records).",
            "configured": poshan_ready,
        },
        {
            "key": "imd_weather",
            "name": "India Meteorological Department (IMD) Hazard Feeds",
            "system_owner": "India Meteorological Department (MoES) / KSNDMC",
            "data_required": "District rainfall, heavy rainfall warnings, heatwave & flood advisories",
            "auth_method": "IMD Portal API Key / Authenticated Feed",
            "exchange_mechanism": "Official IMD JSON API (Unofficial Open-Meteo Public Proxy active for test sync)",
            "data_format": "GeoJSON / REST JSON",
            "update_frequency": "6-Hourly / Daily",
            "permission_requirements": "Official Registration with IMD National Data Centre / KSNDMC",
            "integration_status": "CONNECTED" if imd_ready else "PUBLIC_PROXY_ACTIVE_OFFICIAL_IMD_PENDING",
            "fallback_mode": "Open-Meteo public telemetry proxy updates district weather table cleanly.",
            "configured": imd_ready,
        },
        {
            "key": "dvdms_eaushadhi",
            "name": "DVDMS / e-Aushadhi Logistics System",
            "system_owner": "Karnataka State Drugs Logistics & Warehousing Society (KSDLWS) / CDAC",
            "data_required": "Essential medicine stock days, vaccine cold-chain stock alerts",
            "auth_method": "OAuth2 Client Credentials + IP Whitelisting",
            "exchange_mechanism": "CDAC DVDMS REST API",
            "data_format": "JSON",
            "update_frequency": "Daily",
            "permission_requirements": "KSDLWS & CDAC Formal API Clearance",
            "integration_status": "CONNECTED" if dvdms_ready else "BLOCKED_PENDING_GOVT_CREDENTIALS",
            "fallback_mode": "Marks operational_resources explicitly as protected/unconnected rather than fabricating live stock.",
            "configured": dvdms_ready,
        },
        {
            "key": "mmu_108_gps",
            "name": "108 Arogya Kavacha & MMU Fleet GPS Telemetry",
            "system_owner": "Dept. of Health & Family Welfare / Fleet Operator (GVK EMRI)",
            "data_required": "Live MMU vehicle coordinates, active mission status",
            "auth_method": "Signed Webhook / Bearer API Token",
            "exchange_mechanism": "Telemetry REST Polling / MQTT",
            "data_format": "JSON (Lat/Lon + Timestamp)",
            "update_frequency": "Real-Time (Every 60s)",
            "permission_requirements": "Departmental Protocol + Fleet Vendor API Authorization",
            "integration_status": "CONNECTED" if gps108_ready else "BLOCKED_PENDING_GOVT_CREDENTIALS",
            "fallback_mode": "Manual MMU coordinator mission lifecycle updates (`ASSIGNED -> DISPATCHED -> IN_PROGRESS -> COMPLETED`).",
            "configured": gps108_ready,
        },
        {
            "key": "abdm_abha",
            "name": "Ayushman Bharat Digital Mission (ABDM) / ABHA",
            "system_owner": "National Health Authority (NHA)",
            "data_required": "Health Facility Registry (HFR) & Healthcare Professionals Registry (HPR) verification",
            "auth_method": "NHA Sandbox / Production Client ID & Secret (M1/M2/M3)",
            "exchange_mechanism": "ABDM Gateway APIs",
            "data_format": "FHIR / JSON",
            "update_frequency": "On-Demand / Sync",
            "permission_requirements": "NHA Production Milestone Certification",
            "integration_status": "CONNECTED" if abdm_ready else "PLANNED_SANDBOX_INTEGRATION",
            "fallback_mode": "RuralPulse currently avoids patient-level EHR/ABHA storage by design (village aggregates only).",
            "configured": abdm_ready,
        },
        {
            "key": "govt_sso_epramaan",
            "name": "Government SSO (e-Pramaan / Jan Parichay)",
            "system_owner": "NIC / MeitY / Karnataka CeG",
            "data_required": "Verified officer identity & departmental authentication assertion",
            "auth_method": "OIDC / SAML 2.0",
            "exchange_mechanism": "Single Sign-On Callback Flow",
            "data_format": "OIDC JWT / SAML XML",
            "update_frequency": "Per Login Session",
            "permission_requirements": "Karnataka CeG Onboarding & Service Registration",
            "integration_status": "INTEGRATION_READY_NOT_CONNECTED",
            "fallback_mode": "Local bcrypt + short-lived JWT RBAC active for development and controlled evaluation.",
            "configured": False,
        },
        {
            "key": "ai_recommendation_providers",
            "name": "Generative AI Recommendation Providers (IBM watsonx.ai / Groq)",
            "system_owner": "External Cloud LLM Services (Optional Enhancement)",
            "data_required": "Anonymized village vulnerability metrics (No PII)",
            "auth_method": "API Key / IAM OAuth Token from Environment Variables",
            "exchange_mechanism": "HTTPS REST Inference",
            "data_format": "JSON",
            "update_frequency": "On-Demand",
            "permission_requirements": "API Subscription & Security Data Clearance",
            "integration_status": "CONNECTED" if (wx_ready or groq_ready) else "NOT_CONFIGURED_DETERMINISTIC_FALLBACK_ACTIVE",
            "fallback_mode": "Deterministic Rule-Based Engine v2 active offline with zero external dependency.",
            "configured": wx_ready or groq_ready,
        },
    ]
