from dataclasses import dataclass

CANADIAN_SOLAR = "https://www.canadiansolar.com/wp-content/uploads/sites/3/2026/01/CS_Installation-Manual_PV-Modules_EN-v3.1-EN.pdf"
DOE_MAINTENANCE = "https://www.energy.gov/cmei/femp/life-cycle-photovoltaic-systems-operate-and-maintain-existing-photovoltaic-system"
DOE_MONITORING = "https://www.energy.gov/cmei/systems/solar-operations-and-maintenance-resources-plant-operators"
DOE_LONGEVITY = "https://www.energy.gov/cmei/femp/optimizing-solar-photovoltaic-performance-longevity"
NREL_OM = "https://www.nrel.gov/docs/fy17osti/68281.pdf"


@dataclass(frozen=True)
class Guidance:
    id: str
    title: str
    text: str
    source_url: str
    tags: frozenset[str]


def passage(id: str, title: str, text: str, url: str, tags: str) -> Guidance:
    return Guidance(id, title, text, url, frozenset(tags.split()))


KNOWLEDGE_BASE = (
    passage("damaged-glass", "Damaged modules", "Damaged glass can create an electrical hazard, particularly when wet. Arrange an inspection before any cleaning.", CANADIAN_SOLAR, "physical electrical"),
    passage("electrical-inspection", "Electrical inspection", "After an inverter trip, have a qualified technician check the system for electrical faults.", DOE_MAINTENANCE, "step electrical outage"),
    passage("inverter-alerts", "Inverter records", "Check the inverter display or monitoring portal for errors and note when they appeared for your installer.", DOE_MAINTENANCE, "step outage monitoring"),
    passage("compare-production", "Production monitoring", "Keep dated production records so a technician can compare changes against expected performance.", DOE_LONGEVITY, "step uniform monitoring"),
    passage("possible-masking", "Output can mask problems", "System design and operating conditions, including inverter clipping, can obscure individual equipment problems in total production.", DOE_MONITORING, "step uniform"),
    passage("cleaning-schedule", "Cleaning frequency", "Base a maintenance schedule on observed soiling and how the site operates.", NREL_OM, "soiling dust"),
    passage("cool-modules", "Cool module glass", "Have the cleaning provider follow the module manual and avoid washing hot modules, which can put stress on the glass.", CANADIAN_SOLAR, "soiling dust bird"),
    passage("dry-dirt", "Dry deposits", "Scraping or rubbing dry dirt can scratch module glass. Ask the cleaning provider to follow the manufacturer’s method.", CANADIAN_SOLAR, "soiling dust bird"),
    passage("cleaning-products", "Approved materials", "Ask the cleaning provider to use tools and cleaning products approved for the installed module.", CANADIAN_SOLAR, "dust bird"),
    passage("bird-soiling", "Bird-related soiling", "If bird deposits recur, ask a maintenance provider about ways to discourage birds from perching near the array.", NREL_OM, "bird soiling"),
    passage("maintenance-record", "Maintenance history", "Keep records of inspection findings, cleaning dates, warranties, and any changes made by your installer.", DOE_LONGEVITY, "monitoring uniform soiling"),
    passage("meter-check", "Meter and sensor checks", "Ask the installer to check meter and sensor calibration if measured performance stays below expectations.", DOE_MAINTENANCE, "uniform monitoring"),
    passage("baseline-check", "Baseline comparison", "Compare ongoing performance with historical monitoring data and inspect sustained deviations.", DOE_MONITORING, "monitoring uniform"),
    passage("schedule-inspection", "Routine inspection", "Arrange regular inspections to help identify issues such as corrosion or module cracking early.", DOE_MONITORING, "monitoring physical"),
    passage("daylight-electrical", "Electrical equipment in daylight", "Modules can generate hazardous electrical energy in daylight. Leave work on the array and its connections to qualified personnel.", CANADIAN_SOLAR, "electrical physical outage"),
)
