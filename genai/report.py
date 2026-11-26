from dataclasses import dataclass
from decimal import Decimal
import logging
from typing import Callable

from genai.kb import Guidance, KNOWLEDGE_BASE
from genai.vector_store import VectorKnowledgeBase
from pvmodel.anomaly import Assessment
from pvmodel.loss import LossEstimate

LOGGER = logging.getLogger(__name__)
MAX_GUIDANCE = 3
VECTOR_KB = VectorKnowledgeBase()
PATTERNS = {
    "possible_step_drop": ("Possible sudden output drop", "step"),
    "possible_soiling": ("Possible gradual soiling", "soiling"),
    "possible_uniform_low": ("Possible consistently low output", "uniform"),
    "no_pattern": ("No clear output pattern", "monitoring"),
    "insufficient_data": ("Too few clear days for an output pattern", "monitoring"),
}
LABEL_TAGS = {"Physical damage": "physical", "Dusty": "dust", "Bird droppings": "bird"}
RECOMMENDATIONS = {
    "call_technician": "Contact a qualified solar technician for inspection. Keep clear of damaged panels and electrical equipment.",
    "clean_now": "Arrange professional cleaning now if an inspection confirms surface deposits.",
    "request_cleaning_quote": "Ask a cleaning provider for a quote to compare with the estimated loss.",
    "monitor": "Continue monitoring and review the inverter records if the shortfall persists.",
    "all_clear": "The panel looks clean. All is good; no maintenance action is needed based on this photo.",
}
URDU_PATTERNS = {
    "Possible sudden output drop": "پیداوار میں اچانک کمی کا امکان",
    "Possible gradual soiling": "آہستہ آہستہ گرد و غبار جمع ہونے کا امکان",
    "Possible consistently low output": "مسلسل کم پیداوار کا امکان",
    "No clear output pattern": "پیداوار میں واضح نمونہ نہیں ملا",
    "Too few clear days for an output pattern": "پیداوار کا نمونہ جانچنے کے لیے صاف دن کم ہیں",
}
URDU_LABELS = {
    "Clean": "صاف",
    "Dusty": "گرد آلود",
    "Bird droppings": "پرندوں کی بیٹ",
    "Physical damage": "جسمانی نقصان",
}
URDU_RECOMMENDATIONS = {
    "call_technician": "معائنہ کے لیے کسی مستند سولر ٹیکنیشن سے رابطہ کریں۔ خراب پینل اور برقی سامان سے دور رہیں۔",
    "clean_now": "اگر سطح پر جمع مواد کی تصدیق ہو جائے تو ابھی پیشہ ورانہ صفائی کروائیں۔",
    "request_cleaning_quote": "صفائی کے خرچ کا تخمینہ لینے کے لیے صفائی فراہم کرنے والے سے رابطہ کریں۔",
    "monitor": "نگرانی جاری رکھیں اور کمی برقرار رہنے پر انورٹر کی ریڈنگ دوبارہ دیکھیں۔",
    "all_clear": "پینل صاف نظر آتا ہے۔ اس تصویر کی بنیاد پر دیکھ بھال کی ضرورت نہیں ہے۔",
}


@dataclass(frozen=True)
class MaintenanceReport:
    pattern: str
    label: str | None
    confidence: float | None
    loss_pkr: Decimal
    recommendation: str
    guidance: tuple[Guidance, ...]
    guidance_mode: str
    language: str


def retrieve(pattern_tag: str, label: str | None, has_outages: bool) -> tuple[Guidance, ...]:
    tag_scores = {pattern_tag: 4, "monitoring": 1} if pattern_tag != "monitoring" else {"monitoring": 4}
    if label in LABEL_TAGS:
        tag_scores[LABEL_TAGS[label]] = 4
    if pattern_tag == "step" or label == "Physical damage":
        tag_scores["electrical"] = 5
    if has_outages:
        tag_scores["outage"] = 2
    query_terms = [pattern_tag, label or "", "outage" if has_outages else "", "safe maintenance"]
    vector_candidates = VECTOR_KB.search(" ".join(query_terms), limit=len(KNOWLEDGE_BASE))
    vector_rank = {item.id: rank for rank, item in enumerate(vector_candidates)}
    ranked = sorted(
        vector_candidates,
        key=lambda item: -(
            sum(tag_scores.get(tag, 0) for tag in item.tags) * 10
            - vector_rank[item.id]
        ),
    )
    return tuple(ranked[:MAX_GUIDANCE])


def build_report(
    assessment: Assessment,
    loss: LossEstimate,
    *,
    label: str | None = None,
    confidence: float | None = None,
    detector_has_defects: bool = False,
    select: Callable[[dict], list[str]] | None = None,
    language: str = "en",
) -> MaintenanceReport:
    language = "ur" if language == "ur" else "en"
    pattern, tag = PATTERNS[assessment.pattern]
    guidance = retrieve(tag, label, bool(assessment.outage_days))
    no_output_issue = assessment.pattern in {"no_pattern", "insufficient_data"} and loss.total_pkr == 0
    if label == "Clean" and not detector_has_defects and no_output_issue:
        action = "all_clear"
    else:
        action = "call_technician" if label == "Physical damage" else loss.action
    if action == "clean_in_days":
        if language == "ur":
            recommendation = f"موجودہ شرح کے مطابق متوقع نقصان {loss.days_to_clean} دن میں صفائی کے خرچ تک پہنچ سکتا ہے۔ اگر سطح پر جمع مواد کی تصدیق ہو تو پیشہ ورانہ صفائی کروائیں۔"
        else:
            recommendation = f"At the observed rate, the estimated loss could reach the cleaning cost in {loss.days_to_clean} days. Arrange professional cleaning if deposits are confirmed."
    else:
        recommendation = (URDU_RECOMMENDATIONS if language == "ur" else RECOMMENDATIONS)[action]
    if language == "ur":
        pattern = URDU_PATTERNS[pattern]
    guidance_mode = "local"
    if select is not None:
        candidates = {item.id: item for item in guidance}
        try:
            ids = select({
                "pattern": pattern, "label": label, "confidence": confidence,
                "loss_pkr": str(loss.total_pkr), "gap_kwh": str(sum(item.gap_kwh for item in loss.months.values())),
                "passages": [{"id": item.id, "text": item.text} for item in guidance],
            })
            if len(ids) not in (2, MAX_GUIDANCE) or len(set(ids)) != len(ids) or any(item not in candidates for item in ids):
                raise ValueError("Report guidance did not match retrieved sources.")
            guidance = tuple(candidates[item] for item in ids)
            guidance_mode = "hosted"
        except (KeyError, OSError, TypeError, ValueError) as error:
            LOGGER.warning("Using local report guidance", extra={"reason_type": type(error).__name__})
    return MaintenanceReport(pattern, label, confidence, loss.total_pkr, recommendation, guidance, guidance_mode, language)
