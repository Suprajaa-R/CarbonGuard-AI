"""
MRV Verification Engine — adapted from BlueCarbon MVR System
10 automated verification criteria replacing simple evidence checklist.
Used by ValidatorAgent and ReActAgent tools.
"""

from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Any, Dict, List, Optional
from enum import Enum


class VerificationCriteria(str, Enum):
    LOCATION_ACCURACY         = "location_accuracy"
    ECOSYSTEM_TYPE            = "ecosystem_type"
    CARBON_CALCULATION        = "carbon_calculation_validity"
    FIELD_DATA_CONSISTENCY    = "field_data_consistency"
    SATELLITE_CORRELATION     = "satellite_data_correlation"
    TEMPORAL_CONSISTENCY      = "temporal_consistency"
    SPECIES_VALIDATION        = "species_validation"
    AREA_MEASUREMENT          = "area_measurement_accuracy"
    DOCUMENTATION_COMPLETENESS = "documentation_completeness"
    EVIDENCE_SUFFICIENCY      = "evidence_sufficiency"


class ComplianceStandard(str, Enum):
    VCS           = "verified_carbon_standard"
    GOLD_STANDARD = "gold_standard"
    CDM           = "clean_development_mechanism"
    VOLUNTARY     = "voluntary"


@dataclass
class CriteriaResult:
    criteria: str
    passed: bool
    score: Optional[float]          # 0.0 – 1.0; None when not evaluated
    confidence: Optional[float]     # 0.0 – 1.0; None when not evaluated
    details: str
    evidence: Dict[str, Any]
    timestamp: str
    evaluated: bool = True


@dataclass
class MRVReport:
    project_id: int
    overall_score: float
    overall_passed: bool
    compliance_standard: str
    criteria_results: List[Dict]
    missing_critical: List[str]
    recommendations: List[str]
    decision: str           # APPROVED / CONDITIONAL / REJECTED
    generated_at: str


# ── Ecosystem Data Tables ─────────────────────────────────────────────────────

# tCO2/ha/year — sourced from IPCC 2013 Wetlands + CCN Data Library
SEQUESTRATION_FACTORS = {
    "mangrove":            6.8,
    "mangrove_restoration":6.8,
    "seagrass":            2.1,
    "seagrass_meadow":     2.1,
    "salt_marsh":          1.8,
    "coastal_wetland":     2.5,
    "blue_carbon":         9.3,
    "forest_conservation": 4.5,
    "reforestation":       5.2,
    "afforestation":       4.8,
    "agroforestry":        3.8,
}

VALID_ECOSYSTEMS = set(SEQUESTRATION_FACTORS.keys()) | {
    "mangrove", "seagrass", "wetland", "forest", "coastal"
}

ECOSYSTEM_SPECIES = {
    "mangrove":  ["rhizophora", "avicennia", "bruguiera", "sonneratia", "aegiceras"],
    "seagrass":  ["zostera", "halophila", "cymodocea", "thalassia", "enhalus"],
    "salt_marsh": ["salicornia", "spartina", "limonium", "atriplex", "suaeda"],
    "coastal_wetland": ["phragmites", "typha", "scirpus", "juncus"],
    "forest":    ["tectona", "eucalyptus", "acacia", "pinus", "casuarina"],
}

MIN_SURVIVAL_RATES = {
    "mangrove": 0.70, "seagrass": 0.60,
    "salt_marsh": 0.80, "coastal_wetland": 0.75,
    "forest": 0.75, "reforestation": 0.75,
}

REQUIRED_DOCS = [
    "project_name", "project_type", "location_lat", "location_lon",
    "baseline_start", "monitoring_end",
]

EVIDENCE_CATEGORIES = [
    "project_boundary", "project_documentation",
    "baseline_evidence", "monitoring_evidence",
    "satellite_observation", "land_documentation",
]


# ── Core Engine ───────────────────────────────────────────────────────────────

class MRVVerificationEngine:
    """
    Runs all 10 automated MRV verification criteria against a project.
    Replaces the simple evidence-count checklist with science-backed rules.
    """

    def verify_project(
        self,
        project_data: Dict[str, Any],
        available_evidence: List[str],
        documents: List[Dict],
        standard: str = "vcs",
    ) -> MRVReport:
        results: List[CriteriaResult] = [
            self._check_location(project_data),
            self._check_ecosystem(project_data),
            self._check_carbon_calculation(project_data),
            self._check_temporal_consistency(project_data),
            self._check_area_measurement(project_data),
            self._check_documentation(project_data, documents),
            self._check_evidence_sufficiency(available_evidence),
            self._check_species(project_data),
            self._check_satellite_correlation(project_data),
            self._check_field_consistency(project_data, documents),
        ]

        evaluated_scores = [r.score for r in results if r.evaluated and r.score is not None]
        overall = sum(evaluated_scores) / len(evaluated_scores) if evaluated_scores else 0.0
        passed = all(
            r.passed for r in results
            if r.criteria in (
                VerificationCriteria.LOCATION_ACCURACY,
                VerificationCriteria.DOCUMENTATION_COMPLETENESS,
                VerificationCriteria.EVIDENCE_SUFFICIENCY,
            )
        )

        missing_critical = [
            r.criteria for r in results
            if not r.passed and r.criteria in (
                VerificationCriteria.LOCATION_ACCURACY,
                VerificationCriteria.DOCUMENTATION_COMPLETENESS,
                VerificationCriteria.CARBON_CALCULATION,
            )
        ]

        if overall >= 0.80 and not missing_critical:
            decision = "SCREENING PASS — Ready for human review"
        elif overall >= 0.55:
            decision = "SCREENING CONDITIONAL — Human review and/or evidence needed"
        else:
            decision = "SCREENING FLAG — Low score; human review required"

        return MRVReport(
            project_id=project_data.get("project_id", 0),
            overall_score=round(overall, 3),
            overall_passed=passed,
            compliance_standard=standard,
            criteria_results=[asdict(r) for r in results],
            missing_critical=missing_critical,
            recommendations=self._recommendations(results, project_data),
            decision=decision,
            generated_at=datetime.utcnow().isoformat(),
        )

    # ── Individual Criteria ───────────────────────────────────────────────────

    def _check_location(self, pd: Dict) -> CriteriaResult:
        lat = pd.get("location_lat") or pd.get("latitude", 0)
        lon = pd.get("location_lon") or pd.get("longitude", 0)
        valid = (lat is not None and lon is not None
                 and -90 <= float(lat) <= 90
                 and -180 <= float(lon) <= 180
                 and not (float(lat) == 0 and float(lon) == 0))
        score = 0.9 if valid else 0.1
        return CriteriaResult(
            criteria=VerificationCriteria.LOCATION_ACCURACY,
            passed=valid,
            score=score,
            confidence=0.95,
            details=f"Lat={lat}, Lon={lon} — {'valid' if valid else 'invalid/missing'}",
            evidence={"lat": lat, "lon": lon, "valid_range": valid},
            timestamp=datetime.utcnow().isoformat(),
        )

    def _check_ecosystem(self, pd: Dict) -> CriteriaResult:
        eco = (pd.get("project_type") or pd.get("ecosystem") or "").lower()
        valid = any(v in eco for v in VALID_ECOSYSTEMS)
        score = 0.9 if valid else 0.3
        return CriteriaResult(
            criteria=VerificationCriteria.ECOSYSTEM_TYPE,
            passed=valid,
            score=score,
            confidence=0.88,
            details=f"Ecosystem '{eco}' — {'recognized' if valid else 'unrecognized type'}",
            evidence={"declared": eco, "valid_types": list(VALID_ECOSYSTEMS)[:6]},
            timestamp=datetime.utcnow().isoformat(),
        )

    def _check_carbon_calculation(self, pd: Dict) -> CriteriaResult:
        eco = (pd.get("project_type") or "").lower()
        area = float(pd.get("area_hectares") or pd.get("area") or 0)
        factor = SEQUESTRATION_FACTORS.get(eco, 3.0)
        expected_annual = area * factor

        # Check if claimed credits are in a plausible range (±50 %)
        claimed = float(pd.get("credits_requested") or pd.get("carbon_credits") or 0)
        if claimed > 0 and expected_annual > 0:
            ratio = claimed / expected_annual
            score = 1.0 - min(abs(1.0 - ratio), 1.0) * 0.5
        else:
            # No claimed value — calculate anyway, score neutral
            score = 0.75

        return CriteriaResult(
            criteria=VerificationCriteria.CARBON_CALCULATION,
            passed=score >= 0.6,
            score=round(score, 3),
            confidence=0.82,
            details=(
                f"Expected annual sequestration: {expected_annual:.1f} tCO2/yr "
                f"({factor} tCO2/ha/yr × {area} ha). "
                f"Calculation methodology: IPCC_2013_Wetlands."
            ),
            evidence={
                "ecosystem": eco,
                "area_ha": area,
                "sequestration_factor_tco2_ha_yr": factor,
                "expected_annual_tco2": round(expected_annual, 2),
                "claimed_credits": claimed,
            },
            timestamp=datetime.utcnow().isoformat(),
        )

    def _check_temporal_consistency(self, pd: Dict) -> CriteriaResult:
        start = pd.get("baseline_start")
        end   = pd.get("monitoring_end")
        if not start or not end:
            return CriteriaResult(
                criteria=VerificationCriteria.TEMPORAL_CONSISTENCY,
                passed=False, score=0.0, confidence=1.0,
                details="Missing baseline_start or monitoring_end",
                evidence={}, timestamp=datetime.utcnow().isoformat(),
            )
        try:
            s = datetime.fromisoformat(str(start))
            e = datetime.fromisoformat(str(end))
            days = (e - s).days
            ok = 30 <= days <= 3650  # 1 month – 10 years
            score = 0.9 if ok else 0.4
        except Exception as ex:
            score = 0.5
            days  = 0
            ok    = False

        return CriteriaResult(
            criteria=VerificationCriteria.TEMPORAL_CONSISTENCY,
            passed=ok, score=score, confidence=0.95,
            details=f"Project span: {days} days — {'reasonable' if ok else 'outside expected range'}",
            evidence={"start": str(start), "end": str(end), "duration_days": days},
            timestamp=datetime.utcnow().isoformat(),
        )

    def _check_area_measurement(self, pd: Dict) -> CriteriaResult:
        area = float(pd.get("area_hectares") or pd.get("area") or 0)
        # Reasonable range: 0.1 ha to 1 million ha
        ok = 0.1 <= area <= 1_000_000
        score = 0.85 if ok else (0.4 if area > 0 else 0.0)
        return CriteriaResult(
            criteria=VerificationCriteria.AREA_MEASUREMENT,
            passed=ok, score=score, confidence=0.87,
            details=f"Area: {area} ha — {'plausible' if ok else 'outside valid range'}",
            evidence={"area_ha": area, "valid_range": "0.1–1,000,000 ha"},
            timestamp=datetime.utcnow().isoformat(),
        )

    def _check_documentation(self, pd: Dict, docs: List[Dict]) -> CriteriaResult:
        missing = [f for f in REQUIRED_DOCS if not pd.get(f)]
        req_score = (len(REQUIRED_DOCS) - len(missing)) / len(REQUIRED_DOCS)
        doc_bonus = min(1.0, len(docs) / 3) * 0.2
        score = 0.8 * req_score + doc_bonus
        return CriteriaResult(
            criteria=VerificationCriteria.DOCUMENTATION_COMPLETENESS,
            passed=score >= 0.75,
            score=round(score, 3),
            confidence=0.95,
            details=(
                f"{len(REQUIRED_DOCS) - len(missing)}/{len(REQUIRED_DOCS)} required fields present. "
                f"{len(docs)} supporting document(s) uploaded."
            ),
            evidence={
                "missing_fields": missing,
                "documents_uploaded": len(docs),
                "required_score": round(req_score, 3),
            },
            timestamp=datetime.utcnow().isoformat(),
        )

    def _check_evidence_sufficiency(self, available: List[str]) -> CriteriaResult:
        found = len([e for e in available if e in EVIDENCE_CATEGORIES])
        score = found / len(EVIDENCE_CATEGORIES)
        missing = [e for e in EVIDENCE_CATEGORIES if e not in available]
        return CriteriaResult(
            criteria=VerificationCriteria.EVIDENCE_SUFFICIENCY,
            passed=score >= 0.5,
            score=round(score, 3),
            confidence=0.90,
            details=f"{found}/{len(EVIDENCE_CATEGORIES)} evidence categories present.",
            evidence={
                "present": [e for e in available if e in EVIDENCE_CATEGORIES],
                "missing": missing,
                "completeness_pct": round(score * 100, 1),
            },
            timestamp=datetime.utcnow().isoformat(),
        )

    def _check_species(self, pd: Dict) -> CriteriaResult:
        eco  = (pd.get("project_type") or "").lower()
        spec = (pd.get("species") or "").lower()
        if not spec:
            return CriteriaResult(
                criteria=VerificationCriteria.SPECIES_VALIDATION,
                passed=True, score=0.7, confidence=0.5,
                details="No species data provided — neutral score",
                evidence={"declared_species": None},
                timestamp=datetime.utcnow().isoformat(),
            )
        candidates = []
        for k, v in ECOSYSTEM_SPECIES.items():
            if k in eco:
                candidates = v
                break
        match = any(s in spec for s in candidates) if candidates else True
        score = 0.9 if match else 0.5
        return CriteriaResult(
            criteria=VerificationCriteria.SPECIES_VALIDATION,
            passed=match, score=score, confidence=0.83,
            details=f"Species '{spec}' {'matches' if match else 'does not match'} {eco} ecosystem",
            evidence={"declared": spec, "expected_for_ecosystem": candidates},
            timestamp=datetime.utcnow().isoformat(),
        )

    def _check_satellite_correlation(self, pd: Dict) -> CriteriaResult:
        return CriteriaResult(
            criteria=VerificationCriteria.SATELLITE_CORRELATION,
            passed=False, score=None, confidence=None,
            details="Not evaluated by this scoring pass. Sentinel-2 observations require credentials and a validated project boundary for project-level correlation.",
            evidence={"status": "not_evaluated"},
            timestamp=datetime.utcnow().isoformat(),
            evaluated=False,
        )

    def _check_field_consistency(self, pd: Dict, docs: List[Dict]) -> CriteriaResult:
        if not docs:
            return CriteriaResult(
                criteria=VerificationCriteria.FIELD_DATA_CONSISTENCY,
                passed=True, score=0.6, confidence=0.4,
                details="No field data records — neutral score for new project",
                evidence={"records": 0},
                timestamp=datetime.utcnow().isoformat(),
            )
        monitoring = [d for d in docs if "monitoring" in (d.get("doc_type") or "").lower()]
        score = min(1.0, 0.5 + len(monitoring) * 0.15)
        return CriteriaResult(
            criteria=VerificationCriteria.FIELD_DATA_CONSISTENCY,
            passed=score >= 0.6, score=round(score, 3), confidence=0.75,
            details=f"{len(monitoring)} monitoring document(s) found",
            evidence={"total_docs": len(docs), "monitoring_docs": len(monitoring)},
            timestamp=datetime.utcnow().isoformat(),
        )

    # ── Recommendations ───────────────────────────────────────────────────────

    def _recommendations(
        self, results: List[CriteriaResult], pd: Dict
    ) -> List[str]:
        recs = []
        for r in results:
            if not r.passed:
                if r.criteria == VerificationCriteria.LOCATION_ACCURACY:
                    recs.append("Provide valid GPS coordinates for the project area")
                elif r.criteria == VerificationCriteria.DOCUMENTATION_COMPLETENESS:
                    missing = r.evidence.get("missing_fields", [])
                    recs.append(f"Complete missing fields: {', '.join(missing)}")
                elif r.criteria == VerificationCriteria.EVIDENCE_SUFFICIENCY:
                    missing = r.evidence.get("missing", [])
                    recs.append(f"Upload documents for: {', '.join(missing)}")
                elif r.criteria == VerificationCriteria.CARBON_CALCULATION:
                    recs.append("Review carbon credit estimates against IPCC methodology")
                elif r.criteria == VerificationCriteria.TEMPORAL_CONSISTENCY:
                    recs.append("Verify baseline_start and monitoring_end dates are realistic")
                elif r.criteria == VerificationCriteria.ECOSYSTEM_TYPE:
                    recs.append("Specify a recognized ecosystem type (mangrove, seagrass, forest, etc.)")
        if not recs:
            recs.append("All criteria passed — proceed to human review and certification")
        return recs


# Singleton
_engine = None

def get_mrv_engine() -> MRVVerificationEngine:
    global _engine
    if _engine is None:
        _engine = MRVVerificationEngine()
    return _engine
