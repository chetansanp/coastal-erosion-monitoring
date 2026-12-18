# Coastal Erosion Monitoring Using Python and Google Earth Engine

A geospatial analytics and remote sensing web application built with **Python**, **Google Earth Engine (GEE)**, **Sentinel-2**, **Geemap**, and **Streamlit** to monitor coastal erosion, accretion, and shoreline displacement.

---

## 📁 Project Structure

```text
Coastal-Erosion-Monitoring/
├── app.py                          # Main Streamlit web dashboard
├── config.py                       # Configuration, study regions, and constants
├── requirements.txt                # Python dependencies
├── README.md                       # Project documentation and setup guide
├── modules/
│   ├── __init__.py
│   ├── data_collection.py          # GEE initialization & Sentinel-2 querying
│   ├── preprocessing.py            # QA60/SCL cloud masking & median compositing
│   ├── water_index.py              # NDWI & MNDWI calculation & water masking
│   ├── shoreline_extraction.py     # Shoreline boundary & vector extraction
│   ├── change_detection.py         # Erosion/accretion & meter displacement
│   ├── visualization.py            # Geemap maps, Plotly & Matplotlib charts
│   └── report_generation.py        # CSV & Markdown analysis report export
├── tests/
│   └── test_modules.py             # Unit & integration tests (pytest)
├── outputs/                        # Generated charts, thumbnails, and reports
├── data/                           # Optional local AOI/export data
└── docs/
    └── GEE_SETUP_AND_LIMITATIONS.md
```

---

## 🪟 Windows Installation & Setup

### 1. Open PowerShell & Navigate to the Project
```powershell
cd C:\Users\csanp\.gemini\antigravity\scratch\Coastal-Erosion-Monitoring
```

### 2. Create & Activate a Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(If PowerShell blocks script execution, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.)*

### 3. Install Dependencies
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Authenticate Google Earth Engine (One-Time Setup)
1. Create or sign in to a Google Cloud Project with the **Earth Engine API** enabled at [console.cloud.google.com](https://console.cloud.google.com/) and register it for Earth Engine at [code.earthengine.google.com](https://code.earthengine.google.com/).
2. Run in PowerShell:
```powershell
earthengine authenticate
```
3. Follow the browser login prompt and paste the authorization code if requested.

---

## 🚀 Running the Application

```powershell
streamlit run app.py
```
Then open your browser at `http://localhost:8501`.

---

## 🧪 Running Tests

Run offline unit tests (no GEE authentication required):
```powershell
pytest -v -m "not gee"
```

Run all tests including live Google Earth Engine integration tests (requires `earthengine authenticate`):
```powershell
pytest -v
```

---

## ⚠️ Scientific Limitations

- **Tidal Stage:** Sentinel-2 captures imagery at ~10:30 AM local solar time regardless of high/low tide. Intertidal mudflats or sandbars can appear as apparent erosion or accretion if tidal stages differ between scenes.
- **Spatial Resolution:** Sentinel-2 optical bands (B2, B3, B4, B8) are **10 m** and SWIR1 (B11) is **20 m**. Displacements smaller than 10–20 m lie within sub-pixel uncertainty.
- **Cloud Cover & Monsoon Bias:** Persistent clouds can reduce scene availability; matching dry-season month windows (e.g., Jan–Apr) are recommended.
- **Turbidity & Vegetation:** Suspended river sediment and mangrove phenology can affect NDWI/MNDWI thresholding near the shoreline.
