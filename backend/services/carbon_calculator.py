"""
Carbon Impact Calculator — ported & adapted from BlueCarbon MVR System
Real sequestration rates, growth models, additionality, SDG scoring.
Used as a tool by the ReAct agent — no external API required.
"""

import math
from dataclasses import dataclass, asdict
from enum import Enum
from typing import Dict, List, Optional, Any
from datetime import datetime


# ── Enumerations ──────────────────────────────────────────────────────────────

class EcosystemType(Enum):
    MANGROVE_RESTORATION  = "mangrove_restoration"
    SEAGRASS_MEADOW       = "seagrass_meadow"
    SALT_MARSH            = "salt_marsh"
    COASTAL_WETLAND       = "coastal_wetland"
    FOREST_CONSERVATION   = "forest_conservation"
    REFORESTATION         = "reforestation"
    AFFORESTATION         = "afforestation"
    BLUE_CARBON           = "blue_carbon"
    AGROFORESTRY          = "agroforestry"


class CreditStandard(Enum):
    VCS           = "verified_carbon_standard"
    GOLD_STANDARD = "gold_standard"
    CDM           = "clean_development_mechanism"
    VOLUNTARY     = "voluntary"


# ── Data Classes ──────────────────────────────────────────────────────────────

@dataclass
class CarbonResult:
    ecosystem_type:         str
    area_hectares:          float
    duration_years:         int
    annual_sequestration:   float   # tCO2/year
    total_sequestration:    float   # tCO2 over project life
    carbon_credits:         float   # after buffer deduction
    estimated_revenue_usd:  float
    confidence_pct:         float
    additionality_factor:   float
    methodology:            str
    sdg_contributions:      List[Dict[str, Any]]
    environmental_benefits: Dict[str, Any]
    verification_requirements: List[str]
    calculated_at:          str


# ── Sequestration Models (science-backed rates) ───────────────────────────────

class SequestrationModels:
    """
    Base rates sourced from:
    - IPCC 2013 Wetlands Supplement
    - CCN Data Library (Smithsonian SERC)
    - BlueCarbon MRV System methodology
    Units: tCO2/ha/year
    """

    BASE_RATES: Dict[EcosystemType, float] = {
        EcosystemType.MANGROVE_RESTORATION: 6.8,
        EcosystemType.SEAGRASS_MEADOW:      2.1,
        EcosystemType.SALT_MARSH:           1.8,
        EcosystemType.COASTAL_WETLAND:      2.5,
        EcosystemType.FOREST_CONSERVATION:  4.5,
        EcosystemType.REFORESTATION:        5.2,
        EcosystemType.AFFORESTATION:        4.8,
        EcosystemType.BLUE_CARBON:          9.3,   # combined blue carbon
        EcosystemType.AGROFORESTRY:         3.8,
    }

    CLIMATE_MULTIPLIERS: Dict[str, float] = {
        "tropical":    1.30,
        "subtropical": 1.10,
        "temperate":   1.00,
        "boreal":      0.70,
        "arid":        0.40,
        "semi_arid":   0.60,
    }

    SOIL_MULTIPLIERS: Dict[str, float] = {
        "organic_rich": 1.20,
        "clay":         1.10,
        "loam":         1.00,
        "sandy":        0.80,
        "rocky":        0.60,
        "waterlogged":  1.40,   # peat / tidal soils — high carbon
    }

    ADDITIONALITY: Dict[EcosystemType, float] = {
        EcosystemType.BLUE_CARBON:          0.95,
        EcosystemType.MANGROVE_RESTORATION: 0.90,
        EcosystemType.SALT_MARSH:           0.88,
        EcosystemType.COASTAL_WETLAND:      0.85,
        EcosystemType.SEAGRASS_MEADOW:      0.82,
        EcosystemType.REFORESTATION:        0.80,
        EcosystemType.AFFORESTATION:        0.78,
        EcosystemType.FOREST_CONSERVATION:  0.70,
        EcosystemType.AGROFORESTRY:         0.75,
    }

    @classmethod
    def annual_base(
        cls,
        ecosystem: EcosystemType,
        area: float,
        climate: str = "temperate",
        soil: str = "loam",
    ) -> float:
        rate = cls.BASE_RATES.get(ecosystem, 3.0)
        cm   = cls.CLIMATE_MULTIPLIERS.get(climate, 1.0)
        sm   = cls.SOIL_MULTIPLIERS.get(soil, 1.0)
        return rate * area * cm * sm

    @classmethod
    def age_factor(cls, ecosystem: EcosystemType, year: int, base: float) -> float:
        """Apply S-curve growth model for restoration projects."""
        if ecosystem in (EcosystemType.MANGROVE_RESTORATION,
                         EcosystemType.REFORESTATION,
                         EcosystemType.AFFORESTATION):
            # S-curve peaks around year 12-15
            peak = base * 1.5
            growth = 1 / (1 + math.exp(-0.45 * (year - 10)))
            return base * 0.25 + (peak - base * 0.25) * growth
        elif ecosystem == EcosystemType.FOREST_CONSERVATION:
            return base * max(0.5, 1.0 - 0.008 * year)
        else:
            return base * min(1.4, 1.0 + 0.025 * year)


# ── Pricing Engine ────────────────────────────────────────────────────────────

class PricingEngine:
    BASE_PRICES: Dict[CreditStandard, float] = {
        CreditStandard.VCS:           25.50,
        CreditStandard.GOLD_STANDARD: 32.80,
        CreditStandard.CDM:           18.20,
        CreditStandard.VOLUNTARY:     15.90,
    }

    ECOSYSTEM_PREMIUM: Dict[EcosystemType, float] = {
        EcosystemType.BLUE_CARBON:          1.40,
        EcosystemType.MANGROVE_RESTORATION: 1.30,
        EcosystemType.SALT_MARSH:           1.20,
        EcosystemType.COASTAL_WETLAND:      1.15,
        EcosystemType.SEAGRASS_MEADOW:      1.20,
        EcosystemType.FOREST_CONSERVATION:  1.10,
        EcosystemType.REFORESTATION:        1.00,
        EcosystemType.AFFORESTATION:        0.95,
        EcosystemType.AGROFORESTRY:         0.90,
    }

    REGION_PREMIUM: Dict[str, float] = {
        "north_america": 1.20,
        "europe":        1.15,
        "asia_pacific":  1.00,
        "latin_america": 0.95,
        "africa":        0.90,
        "south_asia":    0.92,
    }

    @classmethod
    def price_per_credit(
        cls,
        ecosystem: EcosystemType,
        lat: float,
        lon: float,
        standard: CreditStandard = CreditStandard.VCS,
    ) -> float:
        base   = cls.BASE_PRICES[standard]
        ep     = cls.ECOSYSTEM_PREMIUM.get(ecosystem, 1.0)
        region = cls._region(lat, lon)
        rp     = cls.REGION_PREMIUM.get(region, 1.0)
        return round(base * ep * rp, 2)

    @staticmethod
    def _region(lat: float, lon: float) -> str:
        if lat > 20 and lon < -60:
            return "north_america"
        if lat > 35 and -10 < lon < 40:
            return "europe"
        if -10 < lat < 35 and 60 < lon < 150:
            return "south_asia"
        if lat < -10 or (lat < 35 and lon > 100):
            return "asia_pacific"
        if lat < 15 and -20 < lon < 55:
            return "africa"
        if lat < 15 and lon < -35:
            return "latin_america"
        return "asia_pacific"


# ── SDG Mapping ───────────────────────────────────────────────────────────────

SDG_MAP: Dict[EcosystemType, List[Dict]] = {
    EcosystemType.BLUE_CARBON: [
        {"goal": 13, "name": "Climate Action",          "score": 95},
        {"goal": 14, "name": "Life Below Water",         "score": 90},
        {"goal": 15, "name": "Life on Land",             "score": 85},
        {"goal": 6,  "name": "Clean Water",              "score": 70},
    ],
    EcosystemType.MANGROVE_RESTORATION: [
        {"goal": 13, "name": "Climate Action",          "score": 90},
        {"goal": 14, "name": "Life Below Water",         "score": 95},
        {"goal": 15, "name": "Life on Land",             "score": 85},
        {"goal": 1,  "name": "No Poverty",               "score": 60},
    ],
    EcosystemType.REFORESTATION: [
        {"goal": 13, "name": "Climate Action",          "score": 85},
        {"goal": 15, "name": "Life on Land",             "score": 90},
        {"goal": 6,  "name": "Clean Water",              "score": 70},
        {"goal": 8,  "name": "Decent Work",              "score": 55},
    ],
    EcosystemType.AFFORESTATION: [
        {"goal": 13, "name": "Climate Action",          "score": 85},
        {"goal": 15, "name": "Life on Land",             "score": 88},
        {"goal": 6,  "name": "Clean Water",              "score": 65},
    ],
}


# ── Main Calculator ───────────────────────────────────────────────────────────

class CarbonCalculator:
    """
    Main entry point — used by the ReAct agent as a tool.
    """

    def calculate(
        self,
        ecosystem_type: str,
        area_hectares: float,
        duration_years: int,
        lat: float = 0.0,
        lon: float = 0.0,
        climate_zone: str = "tropical",
        soil_type: str = "loam",
        credit_standard: str = "vcs",
        existing_carbon_stock: Optional[float] = None,
    ) -> Dict[str, Any]:
        """
        Full carbon impact calculation.

        Returns a dict the agent can reason about directly.
        """
        # Resolve ecosystem enum
        try:
            ecosystem = EcosystemType(ecosystem_type.lower().replace(" ", "_"))
        except ValueError:
            ecosystem = EcosystemType.REFORESTATION

        try:
            standard = CreditStandard(credit_standard.lower())
        except ValueError:
            standard = CreditStandard.VCS

        base_annual = SequestrationModels.annual_base(
            ecosystem, area_hectares, climate_zone, soil_type
        )

        # Accumulate over lifetime with growth curve
        yearly, total = [], 0.0
        for yr in range(1, duration_years + 1):
            yr_seq = SequestrationModels.age_factor(ecosystem, yr, base_annual)
            yearly.append(round(yr_seq, 2))
            total += yr_seq

        add_factor = SequestrationModels.ADDITIONALITY.get(ecosystem, 0.75)
        additional = total * add_factor

        # 15 % permanence buffer (VERRA standard)
        credits = additional * 0.85

        price = PricingEngine.price_per_credit(ecosystem, lat, lon, standard)
        revenue = round(credits * price, 2)

        confidence = self._confidence(ecosystem, existing_carbon_stock)
        env_benefits = self._env_benefits(ecosystem, area_hectares)
        sdgs = SDG_MAP.get(ecosystem, [{"goal": 13, "name": "Climate Action", "score": 80}])
        verif = self._verification_requirements(ecosystem, credits)

        result = CarbonResult(
            ecosystem_type        = ecosystem.value,
            area_hectares         = area_hectares,
            duration_years        = duration_years,
            annual_sequestration  = round(sum(yearly) / len(yearly), 2),
            total_sequestration   = round(additional, 2),
            carbon_credits        = round(credits, 2),
            estimated_revenue_usd = revenue,
            confidence_pct        = confidence,
            additionality_factor  = add_factor,
            methodology           = f"IPCC_2013_Wetlands + CCN_{ecosystem.value}_v2",
            sdg_contributions     = sdgs,
            environmental_benefits= env_benefits,
            verification_requirements = verif,
            calculated_at         = datetime.utcnow().isoformat(),
        )
        return asdict(result)

    def quick_estimate(
        self,
        project_type: str,
        area: float,
        lat: float = 0.0,
        lon: float = 0.0,
    ) -> Dict[str, Any]:
        """Lightweight estimate — used when agent needs fast numbers."""
        return self.calculate(
            ecosystem_type=project_type,
            area_hectares=area,
            duration_years=20,
            lat=lat,
            lon=lon,
            climate_zone="tropical",
            soil_type="loam",
        )

    # ── Helpers ──────────────────────────────────────────────────────────────

    @staticmethod
    def _confidence(ecosystem: EcosystemType, existing_stock: Optional[float]) -> float:
        base = {
            EcosystemType.FOREST_CONSERVATION:   88.0,
            EcosystemType.REFORESTATION:         85.0,
            EcosystemType.AFFORESTATION:         83.0,
            EcosystemType.MANGROVE_RESTORATION:  80.0,
            EcosystemType.BLUE_CARBON:           78.0,
            EcosystemType.SEAGRASS_MEADOW:       72.0,
        }.get(ecosystem, 75.0)
        if existing_stock:
            base += 5.0
        return min(98.0, base)

    @staticmethod
    def _env_benefits(ecosystem: EcosystemType, area: float) -> Dict[str, Any]:
        factors = {
            EcosystemType.MANGROVE_RESTORATION: {"biodiversity": 2.1, "water": 1.9, "coastal": 2.3},
            EcosystemType.BLUE_CARBON:          {"biodiversity": 2.3, "water": 1.8, "coastal": 2.5},
            EcosystemType.REFORESTATION:        {"biodiversity": 1.2, "water": 1.1, "coastal": 0.5},
            EcosystemType.AFFORESTATION:        {"biodiversity": 1.1, "water": 1.0, "coastal": 0.4},
        }.get(ecosystem, {"biodiversity": 1.0, "water": 1.0, "coastal": 0.5})

        return {
            "habitat_area_ha":           round(area * factors["biodiversity"], 1),
            "water_filtration_L_day":    round(area * factors["water"] * 1000, 0),
            "flood_protection_USD_yr":   round(area * factors["coastal"] * 500, 0),
            "biodiversity_score":        round(factors["biodiversity"] * 100, 1),
        }

    @staticmethod
    def _verification_requirements(ecosystem: EcosystemType, credits: float) -> List[str]:
        reqs = [
            "Third-party verification by accredited body",
            "Annual monitoring reports with satellite imagery",
            "Baseline assessment documentation",
            "Additionality demonstration",
        ]
        if ecosystem in (EcosystemType.BLUE_CARBON, EcosystemType.MANGROVE_RESTORATION,
                         EcosystemType.SEAGRASS_MEADOW):
            reqs += ["Tidal gauge measurements", "Sediment core analysis",
                     "Water quality monitoring"]
        if ecosystem in (EcosystemType.FOREST_CONSERVATION, EcosystemType.REFORESTATION,
                         EcosystemType.AFFORESTATION):
            reqs += ["Forest inventory measurements", "Tree growth monitoring",
                     "Biodiversity surveys"]
        if credits > 10_000:
            reqs += ["Independent EIA", "Community stakeholder consultation",
                     "Buffer pool contribution"]
        return reqs


# Singleton
_calculator = None

def get_carbon_calculator() -> CarbonCalculator:
    global _calculator
    if _calculator is None:
        _calculator = CarbonCalculator()
    return _calculator
