from dataclasses import dataclass
from decimal import Decimal
import logging
import re
from typing import Callable

from genai.kb import Guidance, KNOWLEDGE_BASE
from genai.vector_store import VectorKnowledgeBase
from genai.verify import verify_numeric_faithfulness
from pvmodel.anomaly import Assessment
from pvmodel.loss import LossEstimate

LOGGER = logging.getLogger(__name__)
MAX_GUIDANCE = 5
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
UNSAFE_PHRASES = ("climb the roof", "climb onto the roof", "repair live", "touch live", "work on electrical")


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
    narrative: "ReportNarrative | None" = None


@dataclass(frozen=True)
class ReportNarrative:
    summary: str
    recommendation: str
    safety_note: str
    finding: str = ""
    why_it_matters: str = ""
    recommended_steps: tuple[str, ...] = ()
    urgency: str = "monitor"
    escalation: str = ""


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
    writer: Callable[[dict], object] | None = None,
    vlm_observation: dict | None = None,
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
    english_pattern = pattern
    guidance_mode = "local"
    narrative = None
    if writer is not None:
        context = {
            "language": language,
            "pattern": english_pattern,
            "label": label,
            "confidence": confidence,
            "loss_pkr": str(loss.total_pkr),
            "monthly_loss": {month: {"gap_kwh": str(item.gap_kwh), "loss_pkr": str(item.loss_pkr)} for month, item in loss.months.items()},
            "allowed_action": action,
            "days_to_clean": loss.days_to_clean,
            "vlm_observation": vlm_observation or {},
            "passages": [{"id": item.id, "title": item.title, "text": item.text} for item in guidance],
            "retrieval_note": "Cite only source IDs supplied here. Sources support maintenance guidance; they do not prove causation.",
        }
        try:
            candidate = writer(context)
            source_ids = candidate.source_ids if hasattr(candidate, "source_ids") else candidate["source_ids"]
            candidate_action = candidate.action if hasattr(candidate, "action") else candidate["action"]
            summary = candidate.summary if hasattr(candidate, "summary") else candidate["summary"]
            candidate_recommendation = candidate.recommendation if hasattr(candidate, "recommendation") else candidate["recommendation"]
            safety_note = candidate.safety_note if hasattr(candidate, "safety_note") else candidate["safety_note"]
            finding = candidate.finding if hasattr(candidate, "finding") else candidate["finding"]
            why_it_matters = candidate.why_it_matters if hasattr(candidate, "why_it_matters") else candidate["why_it_matters"]
            recommended_steps = candidate.recommended_steps if hasattr(candidate, "recommended_steps") else candidate["recommended_steps"]
            urgency = candidate.urgency if hasattr(candidate, "urgency") else candidate["urgency"]
            escalation = candidate.escalation if hasattr(candidate, "escalation") else candidate["escalation"]
            candidates = {item.id: item for item in guidance}
            if len(source_ids) not in (2, MAX_GUIDANCE) or len(set(source_ids)) != len(source_ids) or any(item not in candidates for item in source_ids):
                raise ValueError("Hosted report source IDs did not match retrieved sources.")
            if candidate_action != action:
                raise ValueError("Hosted report changed the code-approved action.")
            if urgency not in {"now", "soon", "monitor"}:
                raise ValueError("Hosted report used an invalid urgency.")
            if action == "call_technician" and urgency != "now":
                raise ValueError("Hosted report weakened the code-approved urgency.")
            if action == "clean_now" and urgency not in {"now", "soon"}:
                raise ValueError("Hosted report weakened the code-approved urgency.")
            if not isinstance(recommended_steps, (list, tuple)) or not 2 <= len(recommended_steps) <= 3:
                raise ValueError("Hosted report steps were invalid.")
            if not all(isinstance(item, str) and 0 < len(item) <= 800 for item in (summary, candidate_recommendation, safety_note)):
                raise ValueError("Hosted report text was invalid.")
            if not all(isinstance(item, str) and 0 < len(item) <= 800 for item in (finding, why_it_matters, escalation, *recommended_steps)):
                raise ValueError("Hosted report detail was invalid.")
            raw_allowed_numbers = [loss.total_pkr, *[item.loss_pkr for item in loss.months.values()], *[item.gap_kwh for item in loss.months.values()], confidence, confidence * 100 if confidence is not None else None, loss.days_to_clean]
            allowed_numbers = []
            for value in raw_allowed_numbers:
                if value is not None:
                    number = Decimal(str(value))
                    allowed_numbers.extend((number, number.quantize(Decimal("1")), number.quantize(Decimal("0.1")), number.quantize(Decimal("0.01"))))
            verify_numeric_faithfulness({"recommendation": summary}, allowed_numbers)
            verify_numeric_faithfulness({"recommendation": candidate_recommendation}, allowed_numbers)
            combined = " ".join((finding, why_it_matters, *recommended_steps, summary, candidate_recommendation, safety_note, escalation)).lower()
            actionable_text = " ".join((finding, why_it_matters, *recommended_steps, summary, candidate_recommendation, escalation)).lower()
            if re.search(r"\d", combined):
                raise ValueError("Hosted report narrative contained an unapproved numeric token.")
            if not safety_note.strip():
                raise ValueError("Hosted report omitted its safety note.")
            if escalation.strip().lower() in {"none", "n/a", "not applicable", "no escalation"}:
                raise ValueError("Hosted report omitted a meaningful escalation condition.")
            if any(phrase in actionable_text for phrase in UNSAFE_PHRASES):
                raise ValueError("Hosted report contained unsafe instructions.")
            if language == "ur" and not re.search(r"[\u0600-\u06ff]", combined):
                raise ValueError("Hosted report did not follow the Urdu language request.")
            guidance = tuple(candidates[item] for item in source_ids)
            narrative = ReportNarrative(summary, candidate_recommendation, safety_note, finding, why_it_matters, tuple(recommended_steps), urgency, escalation)
            guidance_mode = "hosted"
        except (KeyError, OSError, TypeError, ValueError) as error:
            LOGGER.warning("Using local report guidance: %s", str(error)[:160])
    if narrative is None:
        if language == "ur":
            finding = f"{URDU_LABELS.get(label, label or 'تصویر')} اور انورٹر کی دستیاب معلومات کی بنیاد پر ممکنہ نتیجہ: {URDU_PATTERNS[english_pattern]}۔ یہ حتمی تشخیص نہیں ہے۔"
            why_it_matters = "تصویر سطح کی حالت دکھا سکتی ہے، جبکہ پیداوار کا موازنہ ممکنہ نظامی مسئلے کی طرف اشارہ کرتا ہے؛ دونوں کو الگ سمجھنا ضروری ہے۔"
            if action == "call_technician":
                steps = ("خراب یا برقی حصے سے دور رہیں۔", "مستند سولر ٹیکنیشن کو تصویر اور انورٹر کی تاریخ دیں۔")
                urgency = "now"
            elif action in {"clean_now", "request_cleaning_quote"}:
                steps = ("پیشہ ور صفائی فراہم کرنے والے سے سطحی مواد کی تصدیق کروائیں۔", "مینوفیکچرر کے صفائی طریقے کے مطابق کام کروائیں۔")
                urgency = "soon"
            else:
                steps = ("انورٹر کی تاریخ وار ریڈنگ محفوظ رکھیں۔", "اگلی صاف مدت کی ریڈنگ کے ساتھ رجحان کا موازنہ کریں۔")
                urgency = "monitor"
            escalation = "اگر کمی برقرار رہے یا انورٹر کا الارم آئے تو مستند ٹیکنیشن سے رابطہ کریں۔"
            safety_note = "چھت پر نہ چڑھیں اور برقی سامان خود نہ کھولیں۔"
        else:
            finding = f"{label or 'Photo'} and inverter evidence indicate {pattern.lower()}. This is a possible finding, not a confirmed diagnosis."
            why_it_matters = "The photo shows visible surface evidence, while the output comparison indicates whether generation may also be affected. These are related clues, not proof of causation."
            if action == "call_technician":
                steps = ("Keep clear of the suspected damaged or electrical area.", "Give the photo and dated inverter record to a qualified solar technician.")
                urgency = "now"
            elif action in {"clean_now", "request_cleaning_quote"}:
                steps = ("Ask a professional cleaner to confirm the surface deposits.", "Use the module manufacturer’s cleaning method and approved materials.")
                urgency = "soon"
            else:
                steps = ("Keep dated inverter readings and error records.", "Compare the next clear-day readings with this baseline.")
                urgency = "monitor"
            escalation = "Contact a qualified technician if the shortfall persists or the inverter reports an alarm."
            safety_note = "Do not climb onto the roof or handle live electrical equipment."
        narrative = ReportNarrative(
            finding, recommendation, safety_note, finding, why_it_matters, steps, urgency, escalation,
        )
    elif select is not None:
        candidates = {item.id: item for item in guidance}
        try:
            ids = select({
                "pattern": english_pattern, "label": label, "confidence": confidence,
                "loss_pkr": str(loss.total_pkr), "gap_kwh": str(sum(item.gap_kwh for item in loss.months.values())),
                "passages": [{"id": item.id, "text": item.text} for item in guidance],
            })
            if len(ids) not in (2, MAX_GUIDANCE) or len(set(ids)) != len(ids) or any(item not in candidates for item in ids):
                raise ValueError("Report guidance did not match retrieved sources.")
            guidance = tuple(candidates[item] for item in ids)
            guidance_mode = "hosted"
        except (KeyError, OSError, TypeError, ValueError) as error:
            LOGGER.warning("Using local report guidance: %s", str(error)[:160])
    if language == "ur":
        pattern = URDU_PATTERNS[english_pattern]
    if narrative is not None:
        recommendation = narrative.recommendation
    return MaintenanceReport(pattern, label, confidence, loss.total_pkr, recommendation, guidance, guidance_mode, language, narrative)
