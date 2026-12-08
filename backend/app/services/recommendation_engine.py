import json
import urllib.request
import logging
from typing import List, Dict, Any
from app.config import settings
from app.services.watsonx_engine import WatsonXEngine

logger = logging.getLogger("recommendation_engine")


class RecommendationEngine:
    """
    AI Decision Support & Action Recommendation Engine for Rural Karnataka.
    Tier 1 (Optional): IBM watsonx.ai (requires WATSONX_API_KEY + WATSONX_PROJECT_ID in env).
    Tier 2 (Optional): Groq LLM API (requires GROQ_API_KEY in env).
    Tier 3 (Guaranteed Fallback): Deterministic Rule-Based Engine v2.
    All generated recommendations require human officer review before dispatch.
    """

    @staticmethod
    def get_engine_status() -> Dict[str, Any]:
        wx_configured = bool(settings.WATSONX_API_KEY.strip() and settings.WATSONX_PROJECT_ID.strip())
        groq_configured = bool(settings.GROQ_API_KEY.strip())
        active_provider = (
            "IBM_WATSONX" if wx_configured
            else ("GROQ_LLM" if groq_configured else "DETERMINISTIC_RULES_V2")
        )
        return {
            "active_provider": active_provider,
            "live_ai_connected": wx_configured or groq_configured,
            "providers": {
                "ibm_watsonx": {
                    "configured": wx_configured,
                    "model": settings.WATSONX_MODEL_ID,
                    "status": "CONFIGURED_FROM_ENV" if wx_configured else "NOT_CONFIGURED_USING_FALLBACK",
                },
                "groq_llm": {
                    "configured": groq_configured,
                    "model": settings.GROQ_MODEL,
                    "status": "CONFIGURED_FROM_ENV" if groq_configured else "NOT_CONFIGURED_USING_FALLBACK",
                },
                "deterministic_rules": {
                    "configured": True,
                    "version": "2.0.0",
                    "status": "ACTIVE_OFFLINE_FALLBACK",
                },
            },
            "governance_notice": "Recommendations are decision support only and require authorized officer review.",
        }

    @staticmethod
    def _generate_via_groq(
        village_code: int,
        village_name: str,
        vulnerability_score: float,
        risk_level: str,
        subscores: Dict[str, float],
        accessibility: Dict[str, Any],
        anganwadi: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        if not settings.GROQ_API_KEY or not settings.GROQ_API_KEY.strip():
            raise ValueError("Groq API Key not configured")

        prompt = (
            f"Generate 2-3 structured public health intervention plans for village '{village_name}' "
            f"(LGD: {village_code}), Vulnerability Score {vulnerability_score}/100 ({risk_level}). "
            f"PHC Travel: {accessibility.get('travel_time_to_phc_minutes', 'N/A')} mins. "
            f"SAM: {anganwadi.get('sam_cases', 0)}, MAM: {anganwadi.get('mam_cases', 0)}. "
            "Output ONLY valid JSON array matching schema: "
            "[{village_code, action, reason, priority, expected_impact, required_resources, suggested_deadline, confidence, supporting_indicators}]."
        )

        payload = {
            "model": settings.GROQ_MODEL,
            "messages": [
                {"role": "system", "content": "You are a public health planning assistant. Output strictly a JSON array."},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_completion_tokens": 800,
        }

        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                "Content-Type": "application/json",
                "User-Agent": "RuralPulse-DecisionSupport/2.0",
            },
        )

        with urllib.request.urlopen(req, timeout=5) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            content = res_data["choices"][0]["message"]["content"].strip()
            for fence in ("```json", "```"):
                if content.startswith(fence):
                    content = content[len(fence):]
            if content.endswith("```"):
                content = content[:-3]
            parsed = json.loads(content.strip())
            if isinstance(parsed, list) and len(parsed) > 0:
                validated = []
                for item in parsed:
                    if not isinstance(item, dict) or not item.get("action") or not item.get("reason"):
                        continue
                    item["village_code"] = village_code
                    item["source"] = f"GROQ_LLM ({settings.GROQ_MODEL})"
                    item.setdefault("supporting_indicators", [])
                    validated.append(item)
                if validated:
                    return validated
            raise ValueError("Invalid JSON list returned by Groq")

    @staticmethod
    def _generate_deterministic(
        village_code: int,
        village_name: str,
        vulnerability_score: float,
        risk_level: str,
        subscores: Dict[str, float],
        accessibility: Dict[str, Any],
        anganwadi: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        recommendations: List[Dict[str, Any]] = []
        accessibility = accessibility or {}
        anganwadi = anganwadi or {}
        subscores = subscores or {}

        try:
            travel_time = float(accessibility.get("travel_time_to_phc_minutes") or 0.0)
        except (ValueError, TypeError):
            travel_time = 0.0

        try:
            sam_cases = int(float(anganwadi.get("sam_cases") or 0))
            mam_cases = int(float(anganwadi.get("mam_cases") or 0))
        except (ValueError, TypeError):
            sam_cases, mam_cases = 0, 0

        if subscores.get("healthcare_access", 0) >= 40.0 or travel_time >= 30.0 or vulnerability_score >= 50.0:
            recommendations.append({
                "village_code": village_code,
                "action": "Propose Mobile Medical Unit (MMU) Outreach Visit",
                "reason": f"Village {village_name} has composite score {vulnerability_score:.1f}/100 ({risk_level}) with healthcare accessibility subscore {subscores.get('healthcare_access', 0):.1f}.",
                "priority": "CRITICAL" if vulnerability_score >= 70.0 else "HIGH",
                "expected_impact": "Expand primary care reach, antenatal screening, and referral triage for isolated households.",
                "required_resources": "1x MMU Vehicle, Medical Officer, Staff Nurse, Point-of-Care Diagnostics",
                "suggested_deadline": "Within 48 Hours" if vulnerability_score >= 70.0 else "Within 7 Days",
                "confidence": 0.90,
                "supporting_indicators": [
                    f"Composite Vulnerability: {vulnerability_score:.1f}/100",
                    f"Access Subscore: {subscores.get('healthcare_access', 0):.1f}/100",
                ],
                "source": "DETERMINISTIC_RULES_V2",
            })

        if sam_cases > 0 or mam_cases >= 3 or subscores.get("nutrition_malnutrition", 0) >= 35.0:
            recommendations.append({
                "village_code": village_code,
                "action": "Coordinate Anganwadi SAM/MAM Nutrition Screening Camp",
                "reason": f"Poshan indicator shows {sam_cases} SAM and {mam_cases} MAM cases in village catchment.",
                "priority": "CRITICAL" if sam_cases >= 2 else "HIGH",
                "expected_impact": "Enable timely anthropometric screening, Take-Home Ration verification, and NRC referral where indicated.",
                "required_resources": "Anganwadi Worker, ASHA Worker, RBSK Team, Therapeutic Food Kits",
                "suggested_deadline": "Within 5 Days",
                "confidence": 0.88,
                "supporting_indicators": [
                    f"SAM Cases: {sam_cases}",
                    f"MAM Cases: {mam_cases}",
                ],
                "source": "DETERMINISTIC_RULES_V2",
            })

        if subscores.get("immunization_coverage", 0) >= 25.0 or subscores.get("maternal_child_health", 0) >= 25.0:
            recommendations.append({
                "village_code": village_code,
                "action": "Schedule Targeted ANC & Immunization Outreach Session",
                "reason": "District maternal ANC registration or under-5 immunization subscore exceeds operational threshold.",
                "priority": "HIGH",
                "expected_impact": "Identify missed vaccination beneficiaries and support 1st-trimester ANC follow-up.",
                "required_resources": "ANM, Cold Chain Vaccine Carrier, ASHA Mobilizer",
                "suggested_deadline": "Within 10 Days",
                "confidence": 0.85,
                "supporting_indicators": [
                    f"Immunization Subscore: {subscores.get('immunization_coverage', 0):.1f}",
                    f"Maternal Care Subscore: {subscores.get('maternal_child_health', 0):.1f}",
                ],
                "source": "DETERMINISTIC_RULES_V2",
            })

        return recommendations

    @classmethod
    def generate_recommendations_for_village(
        cls,
        village_code: int,
        village_name: str,
        vulnerability_score: float,
        risk_level: str,
        subscores: Dict[str, float],
        top_factors: List[Dict[str, Any]],
        accessibility: Dict[str, Any],
        anganwadi: Dict[str, Any],
    ) -> List[Dict[str, Any]]:
        if settings.WATSONX_API_KEY.strip() and settings.WATSONX_PROJECT_ID.strip():
            try:
                return WatsonXEngine.generate_recommendations(
                    village_code=village_code,
                    village_name=village_name,
                    vulnerability_score=vulnerability_score,
                    risk_level=risk_level,
                    subscores=subscores,
                    accessibility=accessibility,
                    anganwadi=anganwadi,
                )
            except Exception as wx_err:
                logger.info("IBM watsonx.ai unavailable (%s); trying secondary provider.", type(wx_err).__name__)

        if settings.GROQ_API_KEY.strip():
            try:
                return cls._generate_via_groq(
                    village_code=village_code,
                    village_name=village_name,
                    vulnerability_score=vulnerability_score,
                    risk_level=risk_level,
                    subscores=subscores,
                    accessibility=accessibility,
                    anganwadi=anganwadi,
                )
            except Exception as groq_err:
                logger.warning("Groq LLM unavailable (%s); falling back to deterministic rule engine.", type(groq_err).__name__)

        return cls._generate_deterministic(
            village_code=village_code,
            village_name=village_name,
            vulnerability_score=vulnerability_score,
            risk_level=risk_level,
            subscores=subscores,
            accessibility=accessibility,
            anganwadi=anganwadi,
        )
