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
    passage("damaged-glass", "Damaged modules", "Cracked or damaged glass can create an electrical hazard, particularly when wet. Keep people away from the affected area and arrange a qualified inspection before cleaning or touching the module.", CANADIAN_SOLAR, "physical electrical"),
    passage("electrical-inspection", "Electrical inspection", "After an inverter trip or repeated fault, a qualified technician should check the system for electrical faults and protective-device operation. A phone photo cannot verify these conditions.", DOE_MAINTENANCE, "step electrical outage"),
    passage("inverter-alerts", "Inverter records", "Check the inverter display or monitoring portal for error codes and note when they appeared. Give the dated record to the installer rather than attempting electrical troubleshooting yourself.", DOE_MAINTENANCE, "step outage monitoring"),
    passage("compare-production", "Production monitoring", "Keep dated production records so a technician can compare changes against the system baseline. A sustained deviation is more useful evidence than a single low day.", DOE_LONGEVITY, "step uniform monitoring"),
    passage("possible-masking", "Output can mask problems", "System design and operating conditions, including inverter clipping, shading, and curtailment, can obscure an individual equipment problem in total production. Treat an output gap as an indicator for inspection, not proof of a specific failed part.", DOE_MONITORING, "step uniform"),
    passage("cleaning-schedule", "Cleaning frequency", "Base a cleaning schedule on observed soiling, local weather, bird activity, and the site environment. Use the output trend to decide whether cleaning is worth prioritizing, while keeping the action professional and safe.", NREL_OM, "soiling dust"),
    passage("cool-modules", "Cool module glass", "Have the cleaning provider follow the module manual and avoid washing hot modules, which can put stress on the glass. The app can suggest cleaning, but it cannot confirm glass temperature or material compatibility.", CANADIAN_SOLAR, "soiling dust bird"),
    passage("dry-dirt", "Dry deposits", "Scraping or rubbing dry dirt can scratch module glass. Ask the cleaning provider to follow the manufacturer’s method and confirm that deposits are safe to remove before cleaning.", CANADIAN_SOLAR, "soiling dust bird"),
    passage("cleaning-products", "Approved materials", "Ask the cleaning provider to use tools and cleaning products approved for the installed module. Do not treat a generic household cleaner as automatically compatible with the panel surface.", CANADIAN_SOLAR, "dust bird"),
    passage("bird-soiling", "Bird-related soiling", "If bird deposits recur, ask a maintenance provider about ways to discourage birds from perching near the array. Repeated deposits should be tracked with cleaning dates and output trends rather than judged from one image.", NREL_OM, "bird soiling"),
    passage("maintenance-record", "Maintenance history", "Keep records of inspection findings, cleaning dates, warranties, and changes made by the installer. These records help separate a new output change from an older maintenance issue.", DOE_LONGEVITY, "monitoring uniform soiling"),
    passage("meter-check", "Meter and sensor checks", "Ask the installer to check meter and sensor calibration if measured performance stays below expectations after visible soiling and weather effects have been considered. A bad reading can imitate an equipment problem.", DOE_MAINTENANCE, "uniform monitoring"),
    passage("baseline-check", "Baseline comparison", "Compare ongoing production with historical monitoring and inspect sustained deviations across comparable conditions. Use several clear days where possible instead of concluding from one unusual reading.", DOE_MONITORING, "monitoring uniform"),
    passage("schedule-inspection", "Routine inspection", "Arrange regular inspections to help identify issues such as corrosion, loose components, or module cracking early. The photo workflow covers visible evidence only and should not replace the inspection.", DOE_MONITORING, "monitoring physical"),
    passage("daylight-electrical", "Electrical equipment in daylight", "Modules can generate hazardous electrical energy in daylight, even when the inverter is off. Leave work on the array and its connections to qualified personnel and do not climb onto the roof to investigate.", CANADIAN_SOLAR, "electrical physical outage"),
)
