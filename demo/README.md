# Demo input files

Upload these two files in the SolarSaathi web app:

1. `panel_photo_dusty.jpg` — select for **Panel photo**.
2. `inverter_gradual_soiling.csv` — select for **Inverter readings**.

Suggested profile: Islamabad, 5 kW, latitude 33.7, longitude 73.1, and a tariff of PKR 35/kWh. The CSV contains daily example readings from June 1–30, 2025. Configure the NASA POWER endpoint as described in the root [README](../README.md) to calculate weather-adjusted output and PKR loss.

With the current local checkpoints, the photo was classified as **Dusty** at 99.0% confidence; YOLO found a panel and no defect boxes. This is an observed demo result, not a guarantee for other checkpoints or photos.

## Important limitations

- The photo comes from the held-out test split at `data/processed/test/Dusty/Dust (126).jpg`. It shows a rooftop array, not the intended close-up of one panel. It is included because it runs through the current models; it is not evidence of performance on the intended phone-photo input.
- The inverter CSV is an example, not a household export, and is not paired with the photo. Do not present the photo as the cause of the CSV's production pattern or estimated loss.
- The photo is from the Kaggle [PV Panel Defect Dataset](https://www.kaggle.com/datasets/alicjalena/pv-panel-defect-dataset), licensed CC BY-NC-SA 4.0. This demo copy is for the course project, not commercial use.
- Model checkpoints remain in `checkpoints/` and are not included in this folder. See the root README for app setup.
