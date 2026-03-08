#!/usr/bin/env python3
"""
prepare_lod2.py
───────────────────────────────────────────────────────────────────────────────
Downloads the LoD2 CityGML building tile that covers Sandhausen, Germany
from the LGL Baden-Württemberg open data portal, then converts it to
Cesium 3D Tiles format so it can be uploaded to Cesium ion.

WHY THIS EXISTS
  basemap.de tiles and Mapbox fill-extrusion only give you flat boxes.
  LoD2 CityGML from LGL BW models every building with real roof geometry:
  Satteldach (saddle), Walmdach (hip), Pultdach (mono-pitch), Zeltdach (tent),
  Mansardendach, etc.  CesiumJS renders these as true 3D meshes.

REQUIREMENTS
  pip install requests lxml
  citygml-tools (Java CLI) — https://github.com/citygml4j/citygml-tools/releases
  (or skip local conversion and upload CityGML directly to Cesium ion)

USAGE
  python prepare_lod2.py

OUTPUT
  lod2_output/   ← upload this folder to Cesium ion (Asset type: 3D Tiles)
               → note down the Asset ID
               → put it in office-map-cesium.html CONFIG.lod2AssetId

CESIUM ION UPLOAD (free tier, 5 GB)
  1. Go to https://ion.cesium.com/assets
  2. Add data → 3D Tiles
  3. Upload lod2_output/tileset.json + all .b3dm files
  4. Note the Asset ID shown after processing
  5. In office-map-cesium.html:
       CONFIG.lod2AssetId = 1234567   ← your asset ID

LICENSE
  LoD2 data: Datengrundlage: LGL, www.lgl-bw.de
  (Datenlizenz Deutschland Namensnennung 2.0)
───────────────────────────────────────────────────────────────────────────────
"""

import os
import sys
import zipfile
import urllib.request
import urllib.parse

# ── Sandhausen tile identifier ───────────────────────────────────────────────
# LGL BW distributes LoD2 in 1 km × 1 km tiles on the UTM 32N grid.
# Sandhausen (Hauptstraße 98) = approx. UTM 32N: E 459500, N 5461000
# → tile 459_5461  (floor to nearest km)
#
# Browse the full tile grid at:
#   https://opengeodata.lgl-bw.de/#/p/DATEN?
#   Filter: "3D-Gebäudemodell LoD2"  → select tiles visually

# Direct download URL pattern for LGL BW LoD2 CityGML
# Replace the tile ID below with the correct one for your area.
# You can find URLs via the map at https://opengeodata.lgl-bw.de
TILE_URL = (
    "https://opengeodata.lgl-bw.de/fcgi-bin/opengeodata.fcgi"
    "?id=3DGeb_LoD2_459_5461&type=CityGML"
)

DOWNLOAD_ZIP = "lod2_sandhausen.zip"
EXTRACT_DIR = "lod2_citygml"
OUTPUT_DIR = "lod2_output"


def download_tile():
    print(f"Downloading LoD2 CityGML tile …")
    print(f"  URL: {TILE_URL}\n")
    try:
        urllib.request.urlretrieve(TILE_URL, DOWNLOAD_ZIP)
        print(f"  Saved → {DOWNLOAD_ZIP}")
    except Exception as exc:
        print(f"\n⚠  Auto-download failed: {exc}")
        print("\nManual download steps:")
        print("  1. Open https://opengeodata.lgl-bw.de")
        print("  2. Search for '3D-Gebäudemodell LoD2'")
        print("  3. Click the tile covering Sandhausen (UTM 32N ~459/5461)")
        print("  4. Download the CityGML ZIP")
        print(f"  5. Save it as '{DOWNLOAD_ZIP}' next to this script")
        print("\nThen re-run this script.\n")
        return False
    return True


def extract_zip():
    os.makedirs(EXTRACT_DIR, exist_ok=True)
    print(f"Extracting to {EXTRACT_DIR}/ …")
    with zipfile.ZipFile(DOWNLOAD_ZIP, "r") as zf:
        zf.extractall(EXTRACT_DIR)
    gml_files = [
        f for f in os.listdir(EXTRACT_DIR) if f.endswith(".gml") or f.endswith(".xml")
    ]
    print(f"  Found {len(gml_files)} GML file(s): {gml_files}")
    return gml_files


def convert_to_3dtiles(gml_files):
    """
    Convert CityGML → 3D Tiles using citygml-tools (Java CLI).

    citygml-tools is the correct tool for CityGML LoD2 → 3D Tiles.
    py3dtiles only handles point clouds (LAS/LAZ) and cannot process CityGML.

    Install citygml-tools:
      https://github.com/citygml4j/citygml-tools/releases
      → download citygml-tools-<version>.zip, extract, add bin/ to PATH
    """
    import subprocess
    import shutil

    citygml_tools_bin = shutil.which("citygml-tools") or shutil.which("citygml-tools.bat")

    if citygml_tools_bin is None:
        print("\n⚠  citygml-tools not found on PATH.")
        print("   Download from: https://github.com/citygml4j/citygml-tools/releases")
        print("   Extract and add its bin/ folder to your PATH, then re-run.\n")
        print("   Recommended alternative: upload the CityGML ZIP directly to Cesium ion")
        print("   (ion accepts CityGML natively and converts server-side — no local tool needed).")
        return False

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for gml_file in gml_files:
        input_path = os.path.join(EXTRACT_DIR, gml_file)
        print(f"\nConverting {gml_file} → 3D Tiles …")
        print(f"  Output → {OUTPUT_DIR}/\n")

        cmd = [
            citygml_tools_bin,
            "to-3dtiles",
            "--output", OUTPUT_DIR,
            "--crs", "EPSG:25832",  # LGL BW uses ETRS89 / UTM Zone 32N
            input_path,
        ]

        try:
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            print(result.stdout)
            print(f"\n3D Tiles ready in {OUTPUT_DIR}/")
            print("    tileset.json + .glb/.b3dm files")
        except subprocess.CalledProcessError as exc:
            print(f"\n❌  Conversion failed: {exc.stderr}")
            print("\nFallback: upload the CityGML directly to Cesium ion")
            print("  (ion accepts CityGML natively — no local conversion needed)")
            return False

    return True


def print_cesium_ion_instructions():
    print(
        """
╔══════════════════════════════════════════════════════════════╗
║  NEXT STEP — Upload to Cesium ion                           ║
╠══════════════════════════════════════════════════════════════╣
║                                                              ║
║  Option A: Upload 3D Tiles (if conversion succeeded)        ║
║    1. https://ion.cesium.com/assets  →  Add data            ║
║    2. Choose "3D Tiles"                                     ║
║    3. Upload entire lod2_output/ folder                     ║
║                                                              ║
║  Option B: Upload CityGML directly (easier)                 ║
║    1. https://ion.cesium.com/assets  →  Add data            ║
║    2. Choose "3D Tiles"                                     ║
║    3. Upload lod2_sandhausen.zip  (or the .gml file)        ║
║    — Cesium ion converts CityGML server-side automatically  ║
║                                                              ║
║  After upload (takes 1-5 min):                              ║
║    - Note the Asset ID shown on the asset page              ║
║    - Open office-map-cesium.html                            ║
║    - Set:  CONFIG.lod2AssetId = <your asset ID>             ║
║    - Set:  CONFIG.cesiumToken  = <your ion access token>    ║
║                                                              ║
║  Free Cesium ion account: https://ion.cesium.com/signup     ║
║  (5 GB storage, no credit card required)                    ║
║                                                              ║
╚══════════════════════════════════════════════════════════════╝
"""
    )


if __name__ == "__main__":
    ok = True

    if not os.path.exists(DOWNLOAD_ZIP):
        ok = download_tile()

    if ok:
        gml_files = extract_zip()
        if gml_files:
            convert_to_3dtiles(gml_files)
        else:
            print("No GML files found in ZIP. Check the download.")
            ok = False

    print_cesium_ion_instructions()
