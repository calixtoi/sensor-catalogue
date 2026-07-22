#!/usr/bin/env python
"""
Parse Electrical Components and Systems Catalogue.xlsx and generate generated_electrical.json
for sync_electrical_from_excel.py.

Usage:
    python scripts/regenerate_electrical_loader_data.py [--output path/to/output.json]

Parses 12 catalogue data sheets (Cables, Accessories, Sensors & Devices, etc.),
maps to component model fields, and outputs JSON that sync_electrical_from_excel.py can consume.
"""
import json
import re
import sys
from pathlib import Path
from collections import defaultdict

try:
    import openpyxl
except ImportError:
    print("ERROR: openpyxl not installed. Run: pip install openpyxl")
    sys.exit(1)


def normalize_headers(row):
    """Normalize header strings: strip whitespace, collapse newlines/tabs."""
    normalized = []
    for h in row:
        if h is None:
            normalized.append(None)
        else:
            # Strip leading/trailing whitespace and collapse newlines
            s = str(h).strip().replace('\n', ' ').replace('\t', ' ')
            # Collapse multiple spaces into one
            s = re.sub(r'\s+', ' ', s)
            normalized.append(s)
    return normalized


def clean_text(text):
    """Clean text: normalize dashes, strip narrow no-break spaces."""
    if text is None:
        return ''
    text = str(text)
    # Normalize dashes (– and — to -)
    text = text.replace('–', '-').replace('—', '-')
    # Strip narrow no-break spaces and other unicode whitespace
    text = text.replace(' ', '').replace('\xa0', ' ')
    return text.strip()


def parse_gland_description(desc_text):
    """
    Parse gland description for thread and range.
    E.g.: "Cable Gland, M20x1.5 (1x6-13mm)" → ('M20x1.5', 6.0, 13.0)
    """
    if not desc_text:
        return None, None, None

    desc = clean_text(desc_text)

    # Look for thread pattern (M + digits, optionally x + decimal)
    # E.g. M12, M20, M25x1.5
    thread_match = re.search(r'(M\d+(?:x[\d.]+)?|PG\s*\d+)', desc, re.IGNORECASE)
    thread = thread_match.group(1) if thread_match else None
    if thread:
        thread = clean_text(thread)

    # Look for range in parentheses, like (1x6-13mm) or (Ø 6-13 mm)
    # Match optional "Ø" or "1x" prefix, then number-dash-number
    range_match = re.search(r'\((?:.*?)(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*mm?\)', desc, re.IGNORECASE)
    diameter_min, diameter_max = None, None
    if range_match:
        try:
            diameter_min = float(range_match.group(1))
            diameter_max = float(range_match.group(2))
        except (ValueError, TypeError):
            pass

    return thread, diameter_min, diameter_max


def parse_cable_gland_fits(fits_text):
    """
    Parse cable's "Cable gland fits" column (may contain multiple semicolon-separated options).
    E.g.: "M25 (9.0–17.0 mm); M20 (6.0–12.0 mm)" → [(...), (...)]
    Returns list of (thread, diameter_min, diameter_max, raw_text) tuples.
    """
    if not fits_text:
        return []

    options = []
    # Split on semicolon
    for segment in str(fits_text).split(';'):
        segment = segment.strip()
        if not segment:
            continue

        # Parse segment: "M25 (9.0–17.0 mm)" or "M20 (6.0–12.0 mm)"
        # Thread is the first token, range is in parentheses
        thread_match = re.search(r'(M\d+(?:x[\d.]+)?|PG\s*\d+)', segment, re.IGNORECASE)
        thread = clean_text(thread_match.group(1)) if thread_match else None

        # Look for range in parentheses
        range_match = re.search(r'\((\d+(?:\.\d+)?)\s*[-–—]\s*(\d+(?:\.\d+)?)\s*mm?\)', segment, re.IGNORECASE)
        diameter_min, diameter_max = None, None
        if range_match:
            try:
                diameter_min = float(range_match.group(1))
                diameter_max = float(range_match.group(2))
            except (ValueError, TypeError):
                pass

        if thread:
            options.append((thread, diameter_min, diameter_max, segment))

    return options


def parse_cable_protection_metric(metric_text, cable_mm_text):
    """
    Parse Cable Protection sheet's thread and range.
    Metric: "M20/P16(S)" → thread is first part before /
    Cable (mm): "6.00 / 16.50" → (6.0, 16.5)
    """
    thread = None
    if metric_text:
        # Extract first token before /
        metric_clean = clean_text(metric_text)
        thread_match = re.search(r'(M\d+(?:x[\d.]+)?|PG\s*\d+)', metric_clean, re.IGNORECASE)
        if thread_match:
            thread = clean_text(thread_match.group(1))

    diameter_min, diameter_max = None, None
    if cable_mm_text:
        # "6.00 / 16.50" or "6 / 16.5"
        cable_clean = clean_text(cable_mm_text)
        range_match = re.search(r'(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)', cable_clean)
        if range_match:
            try:
                diameter_min = float(range_match.group(1))
                diameter_max = float(range_match.group(2))
            except (ValueError, TypeError):
                pass

    return thread, diameter_min, diameter_max


def normalize_classification(raw_classification):
    """Normalize classification string: strip, collapse whitespace."""
    if not raw_classification:
        return ''
    s = str(raw_classification).strip().replace('\n', ' ').replace('\t', ' ')
    s = re.sub(r'\s+', ' ', s)
    return s


def build_specs(row_data, sheet_name, exclude_keys=None):
    """
    Build specifications list from row data.
    Exclude keys that are already in flat fields.
    """
    if exclude_keys is None:
        exclude_keys = set()

    specs = []
    for key, value in row_data.items():
        if key in exclude_keys or value is None or value == '':
            continue
        specs.append((key, str(value), ''))

    return specs


def parse_cables_sheet(ws):
    """Parse 10 Cables sheet."""
    components = []
    headers = None

    for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        if all(cell is None for cell in row):
            continue

        if row_idx == 1:
            headers = normalize_headers(row)
            continue

        row_dict = {headers[i]: row[i] for i in range(len(headers)) if headers[i]}

        part_number = row_dict.get('Stückliste (Parts List):')
        if not part_number:
            continue

        part_number = clean_text(part_number)

        item = {
            'part_number': part_number,
            'name': clean_text(row_dict.get('(Description):', '')),
            'category_l2_slug': 'cables',
            'classification': normalize_classification(row_dict.get('Classification', '')),
            'manufacturer': clean_text(row_dict.get('Manufacturer', '')),
            'manufacturer_part_number': clean_text(row_dict.get('Part Number (Manufacturer)', '')),
            'outer_diameter_mm': None,
            'shielded': clean_text(row_dict.get('Shielded', '')),
            'fit_options': [],
            'recommended_accessories_raw': clean_text(row_dict.get('Recommended Accessories', '')),
            'specs': [],
        }

        # Parse outer diameter
        od_text = clean_text(row_dict.get('Outer Diameter FI Ø (mm)', ''))
        if od_text:
            try:
                item['outer_diameter_mm'] = float(od_text)
            except (ValueError, TypeError):
                pass

        # Parse cable gland fits → fit_options
        fits_text = row_dict.get('Cable gland fits')
        if fits_text:
            item['fit_options'] = parse_cable_gland_fits(fits_text)

        # Build specs from everything else
        exclude = {
            'Stückliste (Parts List):', '(Description):', 'Classification', 'Manufacturer',
            'Part Number (Manufacturer)', 'Outer Diameter FI Ø (mm)', 'Shielded',
            'Cable gland fits', 'Recommended Accessories'
        }
        item['specs'] = build_specs(row_dict, 'Cables', exclude)

        components.append(item)

    return components


def parse_accessories_sheet(ws):
    """Parse 11 Accessories sheet."""
    components = []
    headers = None

    for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        if all(cell is None for cell in row):
            continue

        if row_idx == 1:
            headers = normalize_headers(row)
            continue

        row_dict = {headers[i]: row[i] for i in range(len(headers)) if headers[i]}

        part_number = row_dict.get('Stückliste (Parts List):')
        if not part_number:
            continue

        part_number = clean_text(part_number)

        item = {
            'part_number': part_number,
            'name': clean_text(row_dict.get('(Description):', '')),
            'category_l2_slug': 'accessories',
            'classification': normalize_classification(row_dict.get('Classification', '')),
            'manufacturer': clean_text(row_dict.get('Manufacturer', '')),
            'manufacturer_part_number': clean_text(row_dict.get('Part Number (Manufacturer)', '')),
            'specs': [],
        }

        exclude = {'Stückliste (Parts List):', '(Description):', 'Classification', 'Manufacturer', 'Part Number (Manufacturer)'}
        item['specs'] = build_specs(row_dict, 'Accessories', exclude)

        components.append(item)

    return components


def parse_sensors_devices_sheet(ws):
    """Parse 12 Sensors & Devices sheet."""
    components = []
    headers = None

    for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        if all(cell is None for cell in row):
            continue

        if row_idx == 1:
            headers = normalize_headers(row)
            continue

        row_dict = {headers[i]: row[i] for i in range(len(headers)) if headers[i]}

        part_number = row_dict.get('Stückliste (Parts List):')
        if not part_number:
            continue

        part_number = clean_text(part_number)

        item = {
            'part_number': part_number,
            'name': clean_text(row_dict.get('(Description):', '')),
            'category_l2_slug': 'sensors-devices',
            'classification': normalize_classification(row_dict.get('Classification', '')),
            'manufacturer': clean_text(row_dict.get('Manufacturer', '')),
            'manufacturer_part_number': clean_text(row_dict.get('Part Number (Manufacturer)', '')),
            'specs': [],
        }

        exclude = {'Stückliste (Parts List):', '(Description):', 'Classification', 'Manufacturer', 'Part Number (Manufacturer)'}
        item['specs'] = build_specs(row_dict, 'Sensors & Devices', exclude)

        components.append(item)

    return components


def parse_glands_caps_sheet(ws):
    """Parse 13 Cable Glands-Caps sheet."""
    components = []
    headers = None

    for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        if all(cell is None for cell in row):
            continue

        if row_idx == 1:
            headers = normalize_headers(row)
            continue

        row_dict = {headers[i]: row[i] for i in range(len(headers)) if headers[i]}

        part_number = row_dict.get('Stückliste (Parts List):')
        if not part_number:
            continue

        part_number = clean_text(part_number)

        item = {
            'part_number': part_number,
            'name': clean_text(row_dict.get('(Description):', '')),
            'category_l2_slug': 'cable-glands-caps',
            'classification': normalize_classification(row_dict.get('Classification', '')),
            'manufacturer': clean_text(row_dict.get('Manufacturer', '')),
            'manufacturer_part_number': clean_text(row_dict.get('Part Number (Manufacturer)', '')),
            'thread_size': None,
            'diameter_min_mm': None,
            'diameter_max_mm': None,
            'is_primary_fitting': True,
            'specs': [],
        }

        # Determine if primary fitting based on classification
        classification = item['classification'].lower()
        if any(x in classification for x in ['blind plug', 'protective cap', 'adaptor']):
            item['is_primary_fitting'] = False

        # Parse thread and range from (Description):
        desc = row_dict.get('(Description):', '')
        thread, dmin, dmax = parse_gland_description(desc)
        item['thread_size'] = thread
        item['diameter_min_mm'] = dmin
        item['diameter_max_mm'] = dmax

        # Also try to extract thread from Cable gland column
        if not thread:
            gland_thread = clean_text(row_dict.get('Cable gland', ''))
            if gland_thread:
                item['thread_size'] = gland_thread

        exclude = {
            'Stückliste (Parts List):', '(Description):', 'Classification', 'Manufacturer',
            'Part Number (Manufacturer)', 'Cable gland'
        }
        item['specs'] = build_specs(row_dict, 'Glands-Caps', exclude)

        components.append(item)

    return components


def parse_cable_protection_sheet(ws):
    """Parse 14 Cable Protection sheet (header is on row 3, not row 1)."""
    components = []
    headers = None

    for row_idx, row in enumerate(ws.iter_rows(values_only=True, min_row=3), start=3):
        if all(cell is None for cell in row):
            continue

        if row_idx == 3:
            headers = normalize_headers(row)
            continue

        row_dict = {headers[i]: row[i] for i in range(len(headers)) if headers[i]}

        part_number = row_dict.get('Stückliste (Parts List):')
        if not part_number:
            continue

        part_number = clean_text(part_number)

        item = {
            'part_number': part_number,
            'name': clean_text(row_dict.get('(Description):', '')),
            'category_l2_slug': 'cable-protection',
            'classification': normalize_classification(row_dict.get('Classification', '')),
            'manufacturer': clean_text(row_dict.get('Manufacturer', '')),
            'manufacturer_part_number': clean_text(row_dict.get('Part Number (Manufacturer)', '')),
            'thread_size': None,
            'diameter_min_mm': None,
            'diameter_max_mm': None,
            'specs': [],
        }

        # Parse thread and range
        metric = row_dict.get('Metric', '')
        cable_mm = row_dict.get('Cable (mm)', '')
        thread, dmin, dmax = parse_cable_protection_metric(metric, cable_mm)
        item['thread_size'] = thread
        item['diameter_min_mm'] = dmin
        item['diameter_max_mm'] = dmax

        exclude = {
            'Stückliste (Parts List):', '(Description):', 'Classification', 'Manufacturer',
            'Part Number (Manufacturer)', 'Metric', 'Cable (mm)'
        }
        item['specs'] = build_specs(row_dict, 'Cable Protection', exclude)

        components.append(item)

    return components


def parse_generic_sheet(ws, sheet_name, l2_slug):
    """Generic parser for sheets with standard structure."""
    components = []
    headers = None

    for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        if all(cell is None for cell in row):
            continue

        if row_idx == 1:
            headers = normalize_headers(row)
            continue

        row_dict = {headers[i]: row[i] for i in range(len(headers)) if headers[i]}

        part_number = row_dict.get('Stückliste (Parts List):')
        if not part_number:
            continue

        part_number = clean_text(part_number)

        item = {
            'part_number': part_number,
            'name': clean_text(row_dict.get('(Description):', '')),
            'category_l2_slug': l2_slug,
            'classification': normalize_classification(row_dict.get('Classification', '')),
            'manufacturer': clean_text(row_dict.get('Manufacturer', '')),
            'manufacturer_part_number': clean_text(row_dict.get('Part Number (Manufacturer)', '')),
            'specs': [],
        }

        exclude = {'Stückliste (Parts List):', '(Description):', 'Classification', 'Manufacturer', 'Part Number (Manufacturer)'}
        item['specs'] = build_specs(row_dict, sheet_name, exclude)

        components.append(item)

    return components


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Generate JSON from Electrical Components and Systems Catalogue.xlsx')
    parser.add_argument('--output', type=str, default=None,
                        help='Output JSON file (default: generated_electrical.json)')
    parser.add_argument('--input', type=str, default='Electrical Components and Systems Catalogue.xlsx',
                        help='Input Excel file')
    args = parser.parse_args()

    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = Path(__file__).parent.parent / 'generated_electrical.json'

    input_path = Path(args.input)
    if not input_path.exists():
        input_path = Path(__file__).parent.parent / args.input

    if not input_path.exists():
        print(f"ERROR: Could not find {args.input}")
        sys.exit(1)

    print(f"Reading {input_path}...")
    wb = openpyxl.load_workbook(input_path, data_only=True)

    # Sheet definitions: (sheet_name, L2 slug, parser_func)
    sheet_configs = [
        ('10 Cables', 'cables', parse_cables_sheet),
        ('11 Accessories', 'accessories', parse_accessories_sheet),
        ('12 Sensors & Devices', 'sensors-devices', parse_sensors_devices_sheet),
        ('13 Cable Glands-Caps', 'cable-glands-caps', parse_glands_caps_sheet),
        ('14 Cable Protection', 'cable-protection', parse_cable_protection_sheet),
        ('15 Enclosures-Cabinets', 'enclosures-cabinets', lambda ws: parse_generic_sheet(ws, 'Enclosures-Cabinets', 'enclosures-cabinets')),
        ('16 Power Units', 'power-units', lambda ws: parse_generic_sheet(ws, 'Power Units', 'power-units')),
        ('17 Motors', 'motors', lambda ws: parse_generic_sheet(ws, 'Motors', 'motors')),
        ('18 OVP Boxes', 'ovp-boxes', lambda ws: parse_generic_sheet(ws, 'OVP Boxes', 'ovp-boxes')),
        ('19 RRC System', 'rrc-system', lambda ws: parse_generic_sheet(ws, 'RRC System', 'rrc-system')),
        ('20 Spare Parts PF', 'spare-parts', lambda ws: parse_generic_sheet(ws, 'Spare Parts PF', 'spare-parts')),
        ('21 Transformers', 'transformers', lambda ws: parse_generic_sheet(ws, 'Transformers', 'transformers')),
    ]

    # Parse all sheets
    all_components = []
    all_classifications = defaultdict(set)  # L2 slug → set of classifications

    for sheet_name, l2_slug, parser_func in sheet_configs:
        if sheet_name not in wb.sheetnames:
            print(f"  WARNING: Sheet '{sheet_name}' not found, skipping")
            continue

        print(f"Parsing {sheet_name}...")
        ws = wb[sheet_name]
        components = parser_func(ws)
        print(f"  Found {len(components)} components")

        all_components.extend(components)

        # Collect classifications
        for comp in components:
            if comp.get('classification'):
                all_classifications[l2_slug].add(comp['classification'])

    # Build category tree: L1 (root), L2 (per-sheet), L3 (per-classification if > 1)
    categories = []

    # L1: root
    categories.append({
        'name': 'Electrical Components & Systems',
        'slug': 'electrical-components-systems',
        'parent_slug': None,
        'order': 4,
    })

    # L2 and L3
    order = 10
    for sheet_name, l2_slug, _ in sheet_configs:
        # L2
        categories.append({
            'name': sheet_name[3:],  # Remove "10 ", "11 ", etc.
            'slug': l2_slug,
            'parent_slug': 'electrical-components-systems',
            'order': order,
        })

        # L3: classifications (only if > 1)
        classifications = sorted(all_classifications.get(l2_slug, set()))
        if len(classifications) > 1:
            for idx, classification in enumerate(classifications):
                l3_slug = f"{l2_slug}--{re.sub(r'[^a-z0-9]+', '-', classification.lower()).strip('-')}"
                categories.append({
                    'name': classification,
                    'slug': l3_slug,
                    'parent_slug': l2_slug,
                    'order': 100 + idx,
                })

        order += 10

    # For each component with a classification, set its category_slug to the L3 slug (or L2 if no L3)
    for comp in all_components:
        l2_slug = comp['category_l2_slug']
        classification = comp.get('classification', '')

        if classification and len(all_classifications.get(l2_slug, set())) > 1:
            # Use L3
            l3_slug = f"{l2_slug}--{re.sub(r'[^a-z0-9]+', '-', classification.lower()).strip('-')}"
            comp['category_slug'] = l3_slug
        else:
            # Use L2
            comp['category_slug'] = l2_slug

        # Remove temporary fields
        del comp['category_l2_slug']
        del comp['classification']

    data = {
        'categories': categories,
        'components': all_components,
    }

    # Write JSON
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"\nWrote {output_path}")
    print(f"Total: {len(all_components)} components across {len(categories)} categories")


if __name__ == '__main__':
    main()
