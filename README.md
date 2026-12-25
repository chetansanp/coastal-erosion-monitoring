# Add live satellite viewing to the original Streamlit project

This add-on adds a Live Satellite page to the existing app.py project. It uses NASA GIBS Terra MODIS imagery directly and leaves the existing analysis pages unchanged.

## Install

1. Extract this ZIP.
2. Copy the pages and assets folders into the repository root beside app.py. If those folders already exist, merge their contents and keep existing files.
3. Commit the two added files to the branch used by Streamlit.
4. Open the Streamlit app and select Live Satellite in the sidebar. If the existing app uses custom navigation, register pages/1_Live_Satellite.py in that navigation.

The existing requirements must include streamlit. The new page needs no additional Python packages.

## Use

Choose a coastal location and two dates. Switch between the earlier and later imagery. Select Draw area, click three or more corners, then Finish. Export GeoJSON to retain the mapped areas.

NASA imagery is regional and coarse. Manual polygons are estimates and clouds and tides can affect interpretation. The original Sentinel-2 analysis remains a separate feature. Internet access to NASA GIBS is required for imagery.

## Verification

The HTML dashboard passed JavaScript initialization, projection and drawing smoke checks using a simulated DOM. The Streamlit page was checked for Python syntax. A live Streamlit deployment and NASA tile loading have not been verified in this environment.
