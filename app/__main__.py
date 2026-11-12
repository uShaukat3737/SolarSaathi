import argparse
import json
import logging
from os import environ
from pathlib import Path
import ssl
from wsgiref.simple_server import make_server

from app.web import DEFAULTS, MAX_FORM_BYTES, analyze_form, create_app
from genai.hosted import HostedGuidance
from pvmodel.nasa_power import NasaPowerClient

LOGGER = logging.getLogger(__name__)
LOOPBACK = "127.0.0.1"
DEFAULT_CHECKPOINT = Path("checkpoints/classifier.pt")
DEFAULT_WEATHER_CACHE = Path("data/cache/nasa")


def configure_sources(checkpoint: Path):
    endpoint = environ.get("SOLARSAATHI_NASA_POWER_URL")
    weather = NasaPowerClient(endpoint, DEFAULT_WEATHER_CACHE).weather_hours if endpoint else None
    hosted_url = environ.get("SOLARSAATHI_LLM_URL")
    select = None
    if hosted_url:
        select = HostedGuidance(hosted_url, environ.get("SOLARSAATHI_LLM_MODEL", ""), environ.get("SOLARSAATHI_LLM_API_KEY", ""))
    predict = None
    if checkpoint.is_file():
        from vision.classifier import load_classifier

        predict = load_classifier(checkpoint).predict
    return weather, predict, select


def serve(args) -> None:
    weather, predict, select = configure_sources(args.checkpoint)
    application = create_app(weather=weather, predict=predict, select=select)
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
        sources = (None, None, None)
    else:
        files = {key: read_upload(path) for key, path in (("csv", args.csv), ("photo", args.photo)) if path}
        sources = configure_sources(args.checkpoint)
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
    }, indent=2, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SolarSaathi web app and report CLI.")
    commands = parser.add_subparsers(dest="command", required=True)
    server = commands.add_parser("serve", help="Run the local HTTPS web app.")
    server.add_argument("--port", type=int, required=True)
    server.add_argument("--tls-cert", type=Path, required=True)
    server.add_argument("--tls-key", type=Path, required=True)
    server.add_argument("--checkpoint", type=Path, default=DEFAULT_CHECKPOINT)
    report = commands.add_parser("report", help="Write a maintenance report as JSON.")
    report.add_argument("--sample", action="store_true")
    report.add_argument("--csv", type=Path)
    report.add_argument("--photo", type=Path)
    report.add_argument("--checkpoint", type=Path, default=DEFAULT_CHECKPOINT)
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
