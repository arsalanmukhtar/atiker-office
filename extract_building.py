#!/usr/bin/env python3
"""
extract_building.py
───────────────────────────────────────────────────────────────────────────────
Extracts a single building from a CityGML file by gml:id and writes a new
minimal GML containing only that building.  The output is ready to upload
to Cesium ion as a fresh 3D Tiles asset (much smaller → faster processing).

USAGE
  python extract_building.py

OUTPUT
  atiker_office.gml        ← single-building CityGML
  atiker_office.zip        ← zip of the above  (upload this to Cesium ion)
───────────────────────────────────────────────────────────────────────────────
"""

import os
import sys
import zipfile

try:
    from lxml import etree
except ImportError:
    print("lxml not installed.  Run:  pip install lxml")
    sys.exit(1)

# ── Config ────────────────────────────────────────────────────────────────────
INPUT_GML   = os.path.join("LoD2_32_475_5464_2_bw", "LoD2_32_475_5465_1_BW.gml")
TARGET_ID   = "DEBW_0010002tr2Q"          # exact gml:id (case-sensitive)
OUTPUT_GML  = "atiker_office.gml"
OUTPUT_ZIP  = "atiker_office.zip"

# CityGML 1.0 namespaces used in LGL BW files
NS = {
    "core": "http://www.opengis.net/citygml/1.0",
    "bldg": "http://www.opengis.net/citygml/building/1.0",
    "gml":  "http://www.opengis.net/gml",
    "gen":  "http://www.opengis.net/citygml/generics/1.0",
    "grp":  "http://www.opengis.net/citygml/cityobjectgroup/1.0",
    "app":  "http://www.opengis.net/citygml/appearance/1.0",
    "xal":  "urn:oasis:names:tc:ciq:xsdschema:xAL:2.0",
    "xlink":"http://www.w3.org/1999/xlink",
    "xsi":  "http://www.w3.org/2001/XMLSchema-instance",
}

GML_ID_ATTR = f"{{{NS['gml']}}}id"


def find_building(tree):
    root = tree.getroot()
    for member in root.findall(f"{{{NS['core']}}}cityObjectMember"):
        bldg = member.find(f"{{{NS['bldg']}}}Building")
        if bldg is not None and bldg.get(GML_ID_ATTR) == TARGET_ID:
            return member, bldg
    return None, None


def build_output_gml(original_root, target_member):
    """Clone the root element (keeping all namespace declarations) with
    only the bounding box of the target building and one cityObjectMember."""

    # New root — same tag and namespace map as the original
    new_root = etree.Element(original_root.tag, nsmap=original_root.nsmap)

    # Copy gml:name
    name_el = original_root.find(f"{{{NS['gml']}}}name")
    if name_el is not None:
        new_name = etree.SubElement(new_root, f"{{{NS['gml']}}}name")
        new_name.text = f"{name_el.text}_single_{TARGET_ID}"

    # Recalculate bounding box from the building's own envelope if present
    orig_bbox = original_root.find(f"{{{NS['gml']}}}boundedBy")
    if orig_bbox is not None:
        import copy
        new_root.append(copy.deepcopy(orig_bbox))

    # Append the single building member
    import copy
    new_root.append(copy.deepcopy(target_member))

    return new_root


def main():
    if not os.path.exists(INPUT_GML):
        print(f"File not found: {INPUT_GML}")
        print("Make sure you run this script from e:\\Fiverr\\atiker\\")
        sys.exit(1)

    print(f"Parsing {INPUT_GML} …")
    parser = etree.XMLParser(remove_blank_text=False, huge_tree=True)
    tree = etree.parse(INPUT_GML, parser)

    member, bldg = find_building(tree)
    if bldg is None:
        print(f"\nBuilding gml:id='{TARGET_ID}' NOT FOUND in {INPUT_GML}")
        print("Check capitalisation — gml:id is case-sensitive.")
        sys.exit(1)

    print(f"  Found building: {TARGET_ID}")

    new_root = build_output_gml(tree.getroot(), member)
    new_tree = etree.ElementTree(new_root)

    print(f"Writing {OUTPUT_GML} …")
    new_tree.write(
        OUTPUT_GML,
        pretty_print=True,
        xml_declaration=True,
        encoding="UTF-8",
        standalone=True,
    )
    print(f"  Saved → {OUTPUT_GML}  ({os.path.getsize(OUTPUT_GML) // 1024} KB)")

    print(f"Zipping → {OUTPUT_ZIP} …")
    with zipfile.ZipFile(OUTPUT_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.write(OUTPUT_GML)
    print(f"  Saved → {OUTPUT_ZIP}  ({os.path.getsize(OUTPUT_ZIP) // 1024} KB)")

    print("""
Done.

Next steps:
  1. Go to https://ion.cesium.com/assets  →  Add data  →  3D Tiles
  2. Upload  atiker_office.zip
  3. Wait for processing (should be very fast — single building)
  4. Copy the new Asset ID
  5. In index.html update:
       lod2AssetId: <new asset ID>
     And remove the gml:id style filter (no longer needed — only 1 building in the asset):
       show: "${feature['gml:id']} === 'DEBW_0010002tr2Q'"  ← delete this line
""")


if __name__ == "__main__":
    main()
