import argparse
import json
import logging
from os import environ
from pathlib import Path
import ssl
from wsgiref.simple_server import make_server

from app.web import DEFAULTS, MAX_FORM_BYTES, analyze_form, create_app
from app.config import load_local_env
from genai.hosted import HostedGuidance, HostedReportWriter
from genai.vlm import HostedVLM
from pvmodel.nasa_power import NasaPowerClient

LOGGER = logging.getLogger(__name__)
load_local_env()
LOOPBACK = "127.0.0.1"
DEFAULT_CHECKPOINT = Path("checkpoints/classifier.pt")
DEFAULT_WEATHER_CACHE = Path("data/cache/nasa")
DEFAULT_NASA_POWER_URL = "https://power.larc.nasa.gov/api/temporal/hourly/point"
DEFAULT_GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"
DEFAULT_VLM_MODEL = "qwen/qwen3.8-27b"
DEFAULT_MODEL = "efficientnet_v2_s"
MODEL_CHOICES = ("resnet18", "efficientnet_v2_s", "mobilenet_v2")
DEFAULT_DETECTOR_CHECKPOINT = Path("checkpoints/yolo_best.pt")


def configure_sources(checkpoint: Path, model_name: str = DEFAULT_MODEL, detector_checkpoint: Path = DEFAULT_DETECTOR_CHECKPOINT):
    endpoint = environ.get("SOLARSAATHI_NASA_POWER_URL") or DEFAULT_NASA_POWER_URL
    weather = NasaPowerClient(endpoint, DEFAULT_WEATHER_CACHE).weather_hours if endpoint else None
    hosted_key = environ.get("SOLARSAATHI_LLM_API_KEY")
    hosted_url = environ.get("SOLARSAATHI_LLM_URL") or (DEFAULT_GROQ_URL if hosted_key else None)
    select = None
    writer = None
    if hosted_url:
        writer = HostedReportWriter(
            hosted_url,
            environ.get("SOLARSAATHI_LLM_MODEL", DEFAULT_GROQ_MODEL),
            hosted_key or "",
        )
    vlm_model = environ.get("SOLARSAATHI_VLM_MODEL")
    vlm_key = environ.get("SOLARSAATHI_VLM_API_KEY") or hosted_key
    describe = None
    if vlm_model and vlm_key:
        describe = HostedVLM(hosted_url or DEFAULT_GROQ_URL, vlm_model, vlm_key)
    predict = None
    if checkpoint.is_file():
        from vision.classifier import load_classifier

        classifier = load_classifier(checkpoint, model_name=model_name)

        def predict(image_file):
            prediction = classifier.predict(image_file)
            if hasattr(image_file, "seek"):
                image_file.seek(0)
            return prediction.__class__(
                prediction.label,
                prediction.confidence,
                classifier.gradcam(image_file),
            )
    detector = None
    if detector_checkpoint.is_file():
        from vision.detection import load_detector

        try:
            detector = load_detector(detector_checkpoint)
        except (FileNotFoundError, ImportError, RuntimeError, OSError) as error:
            LOGGER.warning("Panel detector unavailable", extra={"reason_type": type(error).__name__})
    return weather, predict, detector, select, writer, describe


def serve(args) -> None:
    weather, predict, detector, select, writer, describe = configure_sources(args.checkpoint, args.model, args.detector_checkpoint)
    application = create_app(weather=weather, predict=predict, detector=detector, select=select, writer=writer, describe=describe)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(args.tls_cert, args.tls_key)
    with make_server(LOOPBACK, args.port, application) as server:
        server.base_environ["HTTPS"] = "on"
        server.socket = context.wrap_socket(server.socket, server_side=True)
        LOGGER.info("SolarSaathi listening at https://localhost:%s/", server.server_port)
        server.serve_forever()


def read_upload(path: Path) -> bytes:
    with path.open("rb") as stream:
        data = stream.read(MAX_FORM_BYTES + 1)
    if not 0 < len(data) <= MAX_FORM_BYTES:
        raise ValueError("Choose a non-empty upload under 12 MB.")
    return data


def print_report(args) -> None:
    fields = {key: getattr(args, key) for key in DEFAULTS}
    files = {}
    if args.sample:
        fields["mode"] = "sample"
        sources = (None, None, None, None, None, None)
    else:
        files = {key: read_upload(path) for key, path in (("csv", args.csv), ("photo", args.photo)) if path}
        sources = configure_sources(args.checkpoint, args.model, args.detector_checkpoint)
    analysis, sample = analyze_form(fields, files, *sources)
    report = analysis.report
    print(json.dumps({
        "sample": sample,
        "label": report.label,
        "confidence": report.confidence,
        "pattern": report.pattern if analysis.days else None,
        "loss_pkr": str(round(report.loss_pkr, 2)) if analysis.loss.months else None,
        "months": {
            month: {"gap_kwh": str(round(loss.gap_kwh, 2)), "loss_pkr": str(round(loss.loss_pkr, 2))}
            for month, loss in analysis.loss.months.items()
        },
        "zero_output_days": [day.isoformat() for day in analysis.assessment.outage_days],
        "missing_weather_days": [day.isoformat() for day in analysis.missing_weather_days],
        "recommendation": report.recommendation,
        "guidance_mode": report.guidance_mode,
        "sources": [{"id": item.id, "guidance": item.text, "url": item.source_url} for item in report.guidance],
        "gradcam_available": analysis.gradcam_png is not None,
        "detector": {
            "panel": report_detection.panel.class_name if (report_detection := analysis.detection) and report_detection.panel else None,
            "defects": [item.class_name for item in report_detection.defects] if report_detection else [],
            "affected_area_pct": round(report_detection.affected_area_pct, 2) if report_detection and report_detection.affected_area_pct is not None else None,
        },
    }, indent=2, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SolarSaathi web app and report CLI.")
    commands = parser.add_subparsers(dest="command", required=True)
    server = commands.add_parser("serve", help="Run the local HTTPS web app.")
    server.add_argument("--port", type=int, required=True)
    server.add_argument("--tls-cert", type=Path, required=True)
    server.add_argument("--tls-key", type=Path, required=True)
    server.add_argument("--checkpoint", type=Path, default=DEFAULT_CHECKPOINT)
    server.add_argument("--model", choices=MODEL_CHOICES, default=DEFAULT_MODEL)
    server.add_argument("--detector-checkpoint", type=Path, default=DEFAULT_DETECTOR_CHECKPOINT)
    report = commands.add_parser("report", help="Write a maintenance report as JSON.")
    report.add_argument("--sample", action="store_true")
    report.add_argument("--csv", type=Path)
    report.add_argument("--photo", type=Path)
    report.add_argument("--checkpoint", type=Path, default=DEFAULT_CHECKPOINT)
    report.add_argument("--model", choices=MODEL_CHOICES, default=DEFAULT_MODEL)
    report.add_argument("--detector-checkpoint", type=Path, default=DEFAULT_DETECTOR_CHECKPOINT)
    for key, value in DEFAULTS.items():
        report.add_argument(f"--{key.replace('_', '-')}", default=value)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    try:
        if args.command == "serve":
            serve(args)
        else:
            print_report(args)
    except (OSError, ValueError) as error:
        parser.exit(2, f"SolarSaathi: {error}\n")
    except KeyboardInterrupt:
        LOGGER.info("SolarSaathi stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
