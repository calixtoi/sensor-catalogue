#!/usr/bin/env python
"""
Parse Sensors Database.xlsx and generate generated_sensors.json for sync_from_excel.py.

Usage:
    python scripts/regenerate_loader_data.py [--output path/to/output.json]

Parses both Sensors and Signal Devices sheets, maps to component model fields,
and outputs JSON that sync_from_excel.py can consume.
"""
import json
import sys
from pathlib import Path

try:
    import openpyxl
except ImportError:
    print("ERROR: openpyxl not installed. Run: pip install openpyxl")
    sys.exit(1)


def parse_connection(connection_str):
    """
    Parse connection string.
    Examples:
    - '0.2m, M12 Plug' → ('0.2m', 'M12 Plug')
    - 'M12 Plug' → ('', 'M12 Plug')
    - '2.65m, open end' → ('2.65m', 'open end')
    - 'DT-2 (2-pin)' → ('', 'DT-2 (2-pin)')
    """
    if not connection_str:
        return '', ''

    parts = [p.strip() for p in connection_str.split(',')]

    if len(parts) == 1:
        # Single part: determine if it's cable length or connector type
        single_part = parts[0]
        # If it matches cable length pattern (number + m/mm), it's cable length
        # Examples: "0.2m", "2.65m", "0.15m" or "50mm"
        import re
        if re.search(r'\d+\.?\d*\s*m(m)?', single_part, re.IGNORECASE):
            return single_part, ''
        # Otherwise it's a connector type
        else:
            return '', single_part
    else:
        # Multiple parts: first is cable length, rest is connector type
        cable_length = parts[0]
        connector_type = parts[1] if len(parts) > 1 else ''
        return cable_length, connector_type


def parse_additional_info(additional_info, interface=''):
    """Parse additional info like '0x21, 3500mm' → (node_address, max_range)."""
    if not additional_info:
        return '', ''
    parts = [p.strip() for p in additional_info.split(',')]
    node_address = parts[0] if len(parts) > 0 else ''
    max_range = parts[1] if len(parts) > 1 else ''
    return node_address, max_range


def categorize_sensor(group, subgroup, design_turn):
    """Map Excel group/subgroup/design to category slug."""
    # Sensors sheet categories
    if group == 'Position and Distance Measurement':
        if subgroup == 'Linear Encoder - Rope':
            return 'linear-encoder-rope'
        elif subgroup == 'Linear Encoder - Cylinder':
            return 'linear-encoder-cylinder'
        elif subgroup == 'Tank Sensor':
            return 'tank-sensor'
    elif group == 'Object Detection':
        if subgroup == 'Inductive Sensors':
            # Map by design column
            if design_turn == 'Cylindrical Design':
                return 'cylindrical-design'
            elif design_turn == 'Rectangular Design':
                return 'rectangular-design'
            elif design_turn == 'Pressure-Resistant Design':
                return 'pressure-resistant-design'
        elif subgroup == 'Ultrasonic Sensors':
            return 'ub1000'
    elif group == 'Angle Measurement':
        if subgroup == 'Rotary Encoder':
            if design_turn == 'Single Turn':
                # Will be determined by product_type
                pass
            elif design_turn == 'Multi Turn':
                return 'mh-ii-gs60'
        elif subgroup == 'Inclination Encoder':
            return 'inclination-encoder'
        elif subgroup == 'Tilt Switch':
            return 'tilt-switch'
    elif group == 'Pressure Measurement':
        return 'pressure-measurement'

    return None


def categorize_rotary_encoder(product_type):
    """Map rotary encoder product type to category slug."""
    if 'TBN25' in product_type:
        return 'tbn25'
    elif 'TBN58' in product_type:
        return 'tbn58'
    elif 'TRN58' in product_type:
        return 'trn58'
    elif 'MH-II-GS60' in product_type or 'MH II GS60' in product_type:
        return 'mh-ii-gs60'
    return None


def categorize_signal_device(group, subgroup):
    """Map signal device group/subgroup to category slug (L3)."""
    if group == 'Acoustical':
        if subgroup == 'Continuous Tone':
            return 'continuous-tone'
        elif subgroup == 'Alternating Tone':
            return 'alternating-tone'
    elif group == 'Optical':
        if subgroup == 'Strobe Light':
            return 'strobe-light'
        elif subgroup == 'Steady Light':
            return 'steady-light'
        elif subgroup == 'Working Light':
            return 'working-light'
        elif subgroup == 'Tower Light':
            return 'tower-light'
    return None


def build_specs(row_data, sheet_name):
    """Build specifications list from row data."""
    specs = []

    if sheet_name == 'Sensors':
        # Sensors specs - include all available data
        if row_data.get('interface'):
            specs.append(('Interface / Voltage', row_data['interface'], ''))
        if row_data.get('key_spec'):
            specs.append(('Key Specification', row_data['key_spec'], ''))
        if row_data.get('connection'):
            specs.append(('Connection', row_data['connection'], ''))
        if row_data.get('additional_info'):
            specs.append(('Additional Info', row_data['additional_info'], ''))
        if row_data.get('sensing_principle'):
            specs.append(('Sensing Principle', row_data['sensing_principle'], ''))
        if row_data.get('housing_dimensions'):
            specs.append(('Housing / Dimensions', row_data['housing_dimensions'], ''))
        if row_data.get('application'):
            specs.append(('Application', row_data['application'], ''))
        if row_data.get('sil_available'):
            specs.append(('SIL Available', row_data['sil_available'], ''))

    elif sheet_name == 'Signal Devices':
        # Signal Device specs - include all available data
        if row_data.get('voltage'):
            specs.append(('Voltage', row_data['voltage'], ''))
        if row_data.get('key_spec'):
            specs.append(('Key Specification', row_data['key_spec'], ''))
        if row_data.get('connection'):
            specs.append(('Connection', row_data['connection'], ''))
        if row_data.get('additional_info'):
            specs.append(('Additional Info', row_data['additional_info'], ''))
        if row_data.get('tone_light_source'):
            specs.append(('Tone / Light Source', row_data['tone_light_source'], ''))
        if row_data.get('housing_dimensions'):
            specs.append(('Housing / Dimensions', row_data['housing_dimensions'], ''))
        if row_data.get('notes'):
            specs.append(('Notes', row_data['notes'], ''))

    return specs


def parse_sensors_sheet(ws):
    """Parse Sensors sheet."""
    sensors = []
    headers = None

    for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        # Skip empty rows
        if all(cell is None for cell in row):
            continue

        # First row is headers
        if row_idx == 1:
            headers = row
            continue

        # Map to dict using headers
        row_dict = {headers[i]: row[i] for i in range(len(headers))}

        part_number = row_dict.get('Palfinger No.')
        if not part_number:
            continue

        group = row_dict.get('Group')
        subgroup = row_dict.get('Subgroup')
        design_turn = row_dict.get('Design / Turn')
        product_type = row_dict.get('Product Type')
        interface = row_dict.get('Interface / Voltage', '')
        connection = row_dict.get('Connection')
        additional_info = row_dict.get('Additional Info')

        # Parse connection
        cable_length, connector_type = parse_connection(connection)

        # Parse additional info
        node_address, max_range = parse_additional_info(additional_info, interface)

        # Determine category
        if subgroup == 'Rotary Encoder':
            # Rotary encoders are determined by product type (TBN25, TBN58, MH-II-GS60)
            category_slug = categorize_rotary_encoder(product_type)
        else:
            category_slug = categorize_sensor(group, subgroup, design_turn)

        if not category_slug:
            print(f"WARNING: Could not categorize {part_number} ({group}/{subgroup}/{design_turn})")
            continue

        item = {
            'part_number': part_number,
            'name': product_type or '',
            'category_slug': category_slug,
            'manufacturer': '',  # Not in Excel
            'interface': interface.strip() if interface else '',
            'cable_length': cable_length,
            'connector_type': connector_type,
            'node_address': node_address,
            'max_range': max_range,
            'resolution': row_dict.get('Key Spec (Resolution/Range/Sa)', ''),
            'voltage': '',
            'specs': build_specs({
                'interface': interface.strip() if interface else '',
                'key_spec': row_dict.get('Key Spec (Resolution/Range/Sa)', ''),
                'connection': row_dict.get('Connection', ''),
                'additional_info': row_dict.get('Additional Info', ''),
                'sensing_principle': row_dict.get('Sensing Principle'),
                'housing_dimensions': row_dict.get('Housing / Dimensions'),
                'application': row_dict.get('Application'),
                'sil_available': row_dict.get('SIL Available', ''),
            }, 'Sensors'),
        }
        sensors.append(item)

    return sensors


def parse_signal_devices_sheet(ws):
    """Parse Signal Devices sheet."""
    devices = []
    headers = None

    for row_idx, row in enumerate(ws.iter_rows(values_only=True), start=1):
        # Skip empty rows
        if all(cell is None for cell in row):
            continue

        # First row is headers
        if row_idx == 1:
            headers = row
            continue

        # Map to dict using headers
        row_dict = {headers[i]: row[i] for i in range(len(headers))}

        part_number = row_dict.get('Palfinger No.')
        if not part_number:
            continue

        group = row_dict.get('Group')
        subgroup = row_dict.get('Subgroup')
        product_type = row_dict.get('Product Type')
        connection = row_dict.get('Connection')
        category_slug = categorize_signal_device(group, subgroup)

        if not category_slug:
            print(f"WARNING: Could not categorize signal device {part_number} ({group}/{subgroup})")
            continue

        # Parse connection into cable_length and connector_type
        cable_length, connector_type = parse_connection(connection)

        item = {
            'part_number': part_number,
            'name': product_type or '',
            'category_slug': category_slug,
            'manufacturer': '',  # Not in Excel
            'voltage': row_dict.get('Voltage', ''),
            'cable_length': cable_length,
            'connector_type': connector_type,
            'specs': build_specs({
                'voltage': row_dict.get('Voltage', ''),
                'key_spec': row_dict.get('Key Spec (SPL/Color/Lumen)', ''),
                'connection': row_dict.get('Connection', ''),
                'additional_info': row_dict.get('Additional Info', ''),
                'tone_light_source': row_dict.get('Tone / Light Source'),
                'housing_dimensions': row_dict.get('Housing / Dimensions'),
                'notes': row_dict.get('Notes'),
            }, 'Signal Devices'),
        }
        devices.append(item)

    return devices


def main():
    import argparse

    parser = argparse.ArgumentParser(description='Generate JSON from Sensors Database.xlsx')
    parser.add_argument('--output', type=str, default=None,
                        help='Output JSON file (default: scratchpad/generated_sensors.json)')
    parser.add_argument('--input', type=str, default='Sensors Database.xlsx',
                        help='Input Excel file (default: Sensors Database.xlsx)')
    args = parser.parse_args()

    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        # Default to scratchpad
        output_path = Path(__file__).parent.parent / 'generated_sensors.json'

    input_path = Path(args.input)
    if not input_path.exists():
        # Try relative to project root
        input_path = Path(__file__).parent.parent / args.input

    if not input_path.exists():
        print(f"ERROR: Could not find {args.input}")
        sys.exit(1)

    print(f"Reading {input_path}...")
    wb = openpyxl.load_workbook(input_path, data_only=True)

    print("Parsing Sensors sheet...")
    sensors = parse_sensors_sheet(wb['Sensors'])
    print(f"  Found {len(sensors)} sensors")

    print("Parsing Signal Devices sheet...")
    signal_devices = parse_signal_devices_sheet(wb['Signal Devices'])
    print(f"  Found {len(signal_devices)} signal devices")

    data = {
        'sensors': sensors,
        'signal_devices': signal_devices,
    }

    # Write JSON
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    print(f"\nWrote {output_path}")
    print(f"Total: {len(sensors) + len(signal_devices)} components")


if __name__ == '__main__':
    main()
