"""
Defensible, deterministic PHC matching & provenance resolver.

Never assigns random PHCs and detects cross-district modulo mismatches between
`village_accessibility.nearest_phc_id` and `health_facilities`.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional

from app.models.domain import HealthFacility


@dataclass
class PHCMatchResult:
    facility: Optional[HealthFacility]
    method: str        # DIRECT_VERIFIED_TALUK_MATCH | SAME_DISTRICT_CROSS_TALUK_MATCH | TALUK_PRIMARY_PHC_DETERMINISTIC | DISTRICT_PHC_FALLBACK | UNMATCHED
    confidence: str    # HIGH | MEDIUM_LOW | MODERATE_TALUK_MATCH | LOW | NONE
    raw_reference_id: Optional[str] = None
    reason: str = ""


class PHCMatchIndex:
    """In-memory deterministic lookup index built from HealthFacility master rows."""

    def __init__(self, facilities: List[HealthFacility]) -> None:
        self.by_id: Dict[str, HealthFacility] = {}
        self.phcs_by_taluk: Dict[int, List[HealthFacility]] = {}
        self.phcs_by_district: Dict[int, List[HealthFacility]] = {}

        for f in sorted(facilities, key=lambda x: str(x.facility_id)):
            self.by_id[f.facility_id] = f
            is_phc = str(f.facility_type or "").upper() in ("PHC", "DEMO_PHC")
            if is_phc:
                self.phcs_by_taluk.setdefault(f.taluk_code, []).append(f)
                self.phcs_by_district.setdefault(f.district_code, []).append(f)

    def resolve(
        self,
        nearest_phc_id: Optional[str],
        village_district_code: int,
        village_taluk_code: int,
    ) -> PHCMatchResult:
        raw_id = nearest_phc_id.strip() if nearest_phc_id else None
        direct = self.by_id.get(raw_id) if raw_id else None

        # Tier 1: Direct ID match inside the village's exact taluk
        if direct and direct.taluk_code == village_taluk_code:
            return PHCMatchResult(
                facility=direct,
                method="DIRECT_VERIFIED_TALUK_MATCH",
                confidence="HIGH",
                raw_reference_id=raw_id,
                reason=f"Verified direct ID {raw_id} within taluk {village_taluk_code}.",
            )

        # Tier 2: Direct ID match inside same district (cross-taluk border catchment)
        if direct and direct.district_code == village_district_code:
            return PHCMatchResult(
                facility=direct,
                method="SAME_DISTRICT_CROSS_TALUK_MATCH",
                confidence="MEDIUM_LOW",
                raw_reference_id=raw_id,
                reason=f"Direct ID {raw_id} belongs to adjacent taluk {direct.taluk_code} in district {village_district_code}.",
            )

        # Tier 3: Deterministic same-taluk PHC assignment when raw ID is missing or cross-district mismatched
        taluk_phcs = self.phcs_by_taluk.get(village_taluk_code)
        if taluk_phcs:
            chosen = taluk_phcs[0]
            mismatch_note = (
                f"raw '{raw_id}' belongs to district {direct.district_code}"
                if direct
                else f"raw '{raw_id}' missing from facility master"
            )
            return PHCMatchResult(
                facility=chosen,
                method="TALUK_PRIMARY_PHC_DETERMINISTIC",
                confidence="MODERATE_TALUK_MATCH",
                raw_reference_id=raw_id,
                reason=f"Mapped to taluk primary PHC {chosen.facility_id} ({mismatch_note}).",
            )

        # Tier 4: Deterministic same-district PHC fallback
        dist_phcs = self.phcs_by_district.get(village_district_code)
        if dist_phcs:
            chosen = dist_phcs[0]
            return PHCMatchResult(
                facility=chosen,
                method="DISTRICT_PHC_FALLBACK",
                confidence="LOW",
                raw_reference_id=raw_id,
                reason=f"No PHC found in taluk {village_taluk_code}; mapped to district primary {chosen.facility_id}.",
            )

        return PHCMatchResult(
            facility=None,
            method="UNMATCHED",
            confidence="NONE",
            raw_reference_id=raw_id,
            reason="No matching facility available in taluk or district master.",
        )
