# SolarSaathi recorded walkthrough (target 4:30)

## Pre-flight (do once, before recording)
- [ ] Set env vars in the shell that launches the app: `SOLARSAATHI_LLM_URL`, `SOLARSAATHI_LLM_MODEL`, `SOLARSAATHI_LLM_API_KEY`, and the VLM model/key (see README). Without them the app runs in local mode and the "hosted" report/VLM shots will not appear.
- [ ] Internet on (NASA POWER is live; cached after first run, so do one dry run first).
- [ ] `.\start-demo.bat`; accept the self-signed certificate warning once.
- [ ] Profile: Islamabad, 5 kW, lat 33.7, lon 73.1, tariff PKR 35/kWh.
- [ ] Clear the browser's saved CSV history (the app stores uploaded months in local storage) so the chart starts from June.
- [ ] Have these ready: `demo/panel_photo_dusty.jpg`, `demo/panel_photo_physical_damage.jpg`, `demo/inverter_gradual_soiling.csv`, `demo/inverter_july_2025.csv`, a blurry or noise image for the failure shot.
- [ ] Fallback if the hosted models or network fail: `python -m app report --sample` (offline).
- [ ] Record at 1080p, browser zoom 110%, notifications off.

## Shot list

| Time | On screen | Say |
|---|---|---|
| 0:00-0:25 | Title slide, then the app home | "Millions of new rooftop panels in Pakistan, and no way to know if dust or a fault is costing money. SolarSaathi turns one photo and an inverter file into a report." |
| 0:25-1:30 | Upload dusty photo + June CSV, profile filled, click analyse. Show classifier label, confidence, quality checks passing | "Photo is checked for size, blur and noise first, then a panel check. The classifier says Dusty, shown as a possible condition, not a diagnosis." |
| 1:30-2:15 | Scroll to output chart, PKR loss, break-even days, then add July CSV so the chart extends | "Numbers come from code: NASA weather gives expected output, the gap is the loss in rupees. The language model never calculates anything." |
| 2:15-2:45 | Open "Photo visualizations" (detector boxes, Grad-CAM). Show cited sources and VLM cross-check | "Boxes and Grad-CAM are explanation, not proof. Advice cites DOE, NREL and manufacturer sources." |
| 2:45-3:15 | Switch language to Urdu, resubmit, show RTL report, click PDF download | "Same facts in Urdu, and a PDF to share with a cleaner." |
| 3:15-3:45 | Upload `panel_photo_physical_damage.jpg` | "Damage forces technician urgency now. Even if the language model tried to soften it, Python rejects that and uses the fixed action." |
| 3:45-4:20 | Upload a blurry/noise image; show re-upload message. Then (slide 8) mention bird-drop photo where models disagree and boxes are hidden | "When the AI cannot be trusted, it abstains or hides its guess instead of bluffing." |
| 4:20-4:30 | Limits slide | "Classifier is 0.807 grouped macro F1, below our 0.85 goal. We say so, and the output-gap check backs it up." |

## If something goes wrong on camera
- Hosted call fails: that is a feature. Say "validator rejected or provider unavailable, so the local report is shown" and continue.
- Panel gate rejects a photo: use the bundled demo photos, which are known to pass.
