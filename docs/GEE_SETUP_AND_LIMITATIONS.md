# Google Earth Engine Setup & Scientific Limitations

## 1. Google Earth Engine (GEE) Authentication on Windows

1. **Register for Earth Engine**: Visit https://earthengine.google.com/ and sign in with your Google account.
2. **Create/Link a Google Cloud Project**: Newer GEE accounts require a Google Cloud Project with the `Earth Engine API` (`earthengine.googleapis.com`) enabled.
3. **Authenticate via CLI**:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   earthengine authenticate
   ```
4. **Verify Connection**:
   ```powershell
   python -c "import ee; ee.Initialize(project='YOUR_PROJECT_ID'); print(ee.Number(1).getInfo())"
   ```

## 2. Scientific Methodology

- **Dataset:** `COPERNICUS/S2_SR_HARMONIZED` (Sentinel-2 Level-2A Surface Reflectance).
- **Cloud Masking:** Combines `QA60` bitmask (opaque clouds & cirrus) with `SCL` (Scene Classification Layer classes 3, 8, 9, 10) and applies a temporal median reducer.
- **Water Indices:**
  - `NDWI = (B3 - B8) / (B3 + B8)` (McFeeters, 1996) — 10 m native resolution.
  - `MNDWI = (B3 - B11) / (B3 + B11)` (Xu, 2006) — 20 m SWIR1 resampled to 10 m; superior suppression of urban/built-up and turbid sediment noise.
- **Shoreline Displacement:** Computed using `fastDistanceTransform` on the T1 shoreline raster, measuring Euclidean distance (in meters) to each T2 shoreline pixel, signed negative for landward retreat (erosion) and positive for seaward advance (accretion).

## 3. Known Limitations

1. **Tidal Variation:** Instantaneous waterlines depend on tidal height at overpass.
2. **Spatial Resolution (10m–20m):** Sub-pixel changes (<10 m) cannot be reliably resolved without sub-pixel waterline extraction or higher-resolution commercial imagery.
3. **Cloud Cover:** Tropical deltas (e.g., Sundarbans, Godavari) experience heavy monsoon cloud cover (Jun–Oct).
4. **Seasonal & Sediment Dynamics:** High turbidity in estuaries can shift NDWI/MNDWI values near 0.0.
