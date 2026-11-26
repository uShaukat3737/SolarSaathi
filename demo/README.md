# Demo input files

These are ready-to-upload photo examples for the four SolarSaathi labels:

The inverter-history demo is an explicit three-step sequence; the app does not inject demo readings into a real photo-only submission:

1. Upload `inverter_gradual_soiling.csv` (June 2025).
2. Upload `inverter_july_2025.csv`; the browser adds July to the saved June history.
3. Upload `inverter_august_2025.csv`; the browser adds August and the chart shows all three months with a continued weather-adjusted soiling signal.

| Photo | Expected classifier result | Detector result observed with the current checkpoints |
|---|---|---|
| `panel_photo_clean.jpg` | Clean (99.7%) | Panel found; no visible defect boxes |
| `panel_photo_dusty.jpg` | Dusty (66.5%) | Possible dust/dirt box (90.2%) |
| `panel_photo_bird_droppings.jpg` | Bird droppings (60.7%) | Possible bird-dropping boxes (highest confidence 87.0%) |
| `panel_photo_physical_damage.jpg` | Physical damage (100%) | Possible cracking box (99.7%) |

These confidence values are observed outputs, not guarantees. Upload `panel_photo_clean.jpg` by itself to see the all-clear message. To demo output analysis, pair `panel_photo_dusty.jpg` with `inverter_gradual_soiling.csv`. The CSV contains example daily readings from June 1–30, 2025; it is not paired with the photo and does not describe the photo's household.

Suggested profile: Islamabad, 5 kW, latitude 33.7, longitude 73.1, and a tariff of PKR 35/kWh. Set `SOLARSAATHI_NASA_POWER_URL` as described in the root [README](../README.md) to calculate weather-adjusted output and PKR loss. The web app starts with `inverter_gradual_soiling.csv`; later CSV uploads are saved in that browser and added by date, so each new month extends the chart and trend. A clean photo does not suppress an output warning or possible detector defect.

## Source and limitations

- The photos were selected from the user-provided Roboflow **Panel Solar v1** archive. Attribute them to **susan-ifblr, “panel solar”**: [source dataset](https://universe.roboflow.com/susan-ifblr/panel-solar-bw945), licensed [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The archive README says its export resized images to 640 × 640. Credit the source and license if redistributing these selected copies.
- The clean example is from the detector test split. The dusty, bird-dropping, and physical-damage examples are from its validation split. The detector test split has no bird-dropping examples, so the bird image is a demonstration only, not a held-out test result.
- These are a few selected examples from rooftop/detector data, not an independent accuracy evaluation. Their framing does not represent the intended close-up phone photo of one panel.
- The dusty and bird-dropping classifier confidences are modest. The bird example produces several candidate boxes; boxes are possible detections, not confirmed defects.
- The CSV is synthetic/demo input and is not evidence that these photos caused a household production loss.
- The July and August demo values are shaped against the Islamabad 5 kW demo weather profile so the normalized output trend is visible; they are still synthetic and not household data.
- Checkpoints are not included here. See the root README for app setup.
