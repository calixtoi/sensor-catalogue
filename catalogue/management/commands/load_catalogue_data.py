from django.core.management.base import BaseCommand
from catalogue.models import Category, Component, Specification


def _cat(name, slug, parent=None, icon='', order=0, description=''):
    obj, _ = Category.objects.update_or_create(
        slug=slug,
        defaults={'name': name, 'parent': parent, 'icon': icon, 'order': order, 'description': description},
    )
    return obj


def _parse_connection(connection_str):
    """'0.2m, M12 Plug' → ('0.2m', 'M12 Plug')  |  '5m, open end' → ('5m', 'Open end')"""
    parts = [p.strip() for p in connection_str.split(',', 1)]
    cable = parts[0] if len(parts) > 0 else ''
    connector = parts[1].strip().title() if len(parts) > 1 else ''
    return cable, connector


def _parse_additional(info_str, interface):
    """'0x21, 3500mm' → ('0x21', '3500mm')  |  '3500mm' → ('', '3500mm')"""
    parts = [p.strip() for p in info_str.split(',')]
    if len(parts) == 2 and parts[0].startswith('0x'):
        return parts[0], parts[1]
    return '', parts[0]


class Command(BaseCommand):
    help = 'Load / reload Palfinger Sensor Catalogue data'

    def handle(self, *args, **options):
        self.stdout.write('Building category tree...')
        self._build_categories()
        self.stdout.write('Loading components...')
        self._load_components()
        total_cats = Category.objects.count()
        total_comps = Component.objects.filter(is_active=True).count()
        self.stdout.write(self.style.SUCCESS(
            f'\nDone! {total_comps} components in {total_cats} categories.'
        ))

    # ------------------------------------------------------------------ #
    #  Category tree                                                       #
    # ------------------------------------------------------------------ #
    def _build_categories(self):
        # ── L1 roots ──────────────────────────────────────────────────
        sensors = _cat('Sensors', 'sensors', icon='bi-cpu', order=1)
        signal = _cat('Signal Devices', 'signal-devices', icon='bi-lightbulb', order=2)
        general = _cat('General Information', 'general-information', icon='bi-info-circle', order=3)
        self.cats = {}

        # ── L2: Sensors ───────────────────────────────────────────────
        pos_dist = _cat('Position and Distance Measurement', 'position-distance',
                        parent=sensors, icon='bi-rulers', order=1)
        obj_det = _cat('Object Detection', 'object-detection',
                       parent=sensors, icon='bi-eye', order=2)
        angle = _cat('Angle Measurement', 'angle-measurement',
                     parent=sensors, icon='bi-arrow-left-right', order=3)
        pressure = _cat('Pressure Measurement', 'pressure-measurement',
                        parent=sensors, icon='bi-thermometer-half', order=4)

        # ── L3: Position and Distance ─────────────────────────────────
        rope = _cat('Linear Encoder - Rope', 'linear-encoder-rope',
                    parent=pos_dist, icon='bi-diagram-2', order=1)
        cylinder = _cat('Linear Encoder - Cylinder', 'linear-encoder-cylinder',
                        parent=pos_dist, icon='bi-layout-three-columns', order=2)
        tank = _cat('Tank Sensor', 'tank-sensor',
                    parent=pos_dist, icon='bi-droplet-half', order=3)

        # ── L4: Rope encoder type variants ───────────────────────────
        self.cats['sl00-gs80ii'] = _cat('SL00/GS80ii', 'sl00-gs80ii', parent=rope, order=1)
        self.cats['sl00-gs130'] = _cat('SL00/GS130', 'sl00-gs130', parent=rope, order=2)
        self.cats['sl00-gs160'] = _cat('SL00/GS160', 'sl00-gs160', parent=rope, order=3)
        self.cats['sl00-gs210'] = _cat('SL00/GS210', 'sl00-gs210', parent=rope, order=4)
        self.cats['sl30-gs86'] = _cat('SL30/GS86', 'sl30-gs86', parent=rope, order=5)
        self.cats['sl30-gs130'] = _cat('SL30/GS130', 'sl30-gs130', parent=rope, order=6)

        # ── Leaf categories (L3 or L2 directly used by components) ───
        self.cats['linear-encoder-cylinder'] = cylinder
        self.cats['tank-sensor'] = tank
        self.cats['object-detection'] = obj_det
        self.cats['angle-measurement'] = angle
        self.cats['pressure-measurement'] = pressure

        # ── L2: Signal Devices ────────────────────────────────────────
        self.cats['acoustical'] = _cat('Acoustical', 'acoustical',
                                       parent=signal, icon='bi-volume-up', order=1)
        self.cats['optical'] = _cat('Optical', 'optical',
                                    parent=signal, icon='bi-lamp', order=2)

        # ── L2: General Information ───────────────────────────────────
        _cat('Terms and Abbreviations', 'terms-abbreviations',
             parent=general, icon='bi-book', order=1)
        _cat('Strategic Focus', 'strategic-focus',
             parent=general, icon='bi-bullseye', order=2)
        _cat('Contact Information', 'contact-information',
             parent=general, icon='bi-person-lines-fill', order=3)

        self.stdout.write(f'  {Category.objects.count()} categories ready.')

    # ------------------------------------------------------------------ #
    #  Components                                                          #
    # ------------------------------------------------------------------ #
    def _load_components(self):
        # Remove old placeholder rope encoders that are now superseded
        Component.objects.filter(part_number__in=['EEA11234', 'EEA11235']).delete()

        rope_data = [
            # ── SL00/GS80ii ────────────────────────────────────────────
            ('sl00-gs80ii', 'EEA12091', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x21, 3500mm'),
            ('sl00-gs80ii', 'EEA10033', 'CO-Safety', '1mm', '5m, open end',   '3500mm'),
            ('sl00-gs80ii', 'EEA10029', '4...20mA',  '14 Bit/360°', '5m, open end', '3500mm'),

            # ── SL00/GS130 ─────────────────────────────────────────────
            ('sl00-gs130', 'EEA12092', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x21, 4800mm'),
            ('sl00-gs130', 'EEA10034', 'CO-Safety', '1mm', '5m, open end',   '4800mm'),
            ('sl00-gs130', 'EEA10030', '4...20mA',  '14 Bit/360°', '5m, open end', '3800mm'),

            # ── SL00/GS160 ─────────────────────────────────────────────
            ('sl00-gs160', 'EEA11807', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x17, 13500mm'),
            ('sl00-gs160', 'EEA11808', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x1B, 13500mm'),
            ('sl00-gs160', 'EEA14967', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x21, 13500mm'),

            # ── SL00/GS210 ─────────────────────────────────────────────
            ('sl00-gs210', 'EEA11809', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x17, 18000mm'),
            ('sl00-gs210', 'EEA11810', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x1B, 18000mm'),
            ('sl00-gs210', 'EEA14968', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x21, 18000mm'),
            ('sl00-gs210', 'EEA17356', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x1D, 18000mm'),

            # ── SL30/GS86 ──────────────────────────────────────────────
            ('sl30-gs86', 'EEA15324', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x21, 9500mm'),
            ('sl30-gs86', 'EEA18536', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x21, 6000mm'),

            # ── SL30/GS130 ─────────────────────────────────────────────
            ('sl30-gs130', 'EEA15326', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x21, 10000mm'),
            ('sl30-gs130', 'EEA15327', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x21, 16000mm'),
            ('sl30-gs130', 'EEA15328', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x21, 21300mm'),
        ]

        for cat_slug, part_number, interface, resolution, connection, additional in rope_data:
            cable_length, connector_type = _parse_connection(connection)
            node_address, max_range = _parse_additional(additional, interface)
            category = self.cats[cat_slug]
            parent_type = category.name  # e.g. SL00/GS80ii

            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': 'Linear Encoder – Rope',
                    'category': category,
                    'description': (
                        f'Rope-pull linear position encoder, type {parent_type}. '
                        f'Interface: {interface}. '
                        f'For Palfinger crane boom length measurement.'
                    ),
                    'interface': interface,
                    'resolution': resolution,
                    'connector_type': connector_type,
                    'cable_length': cable_length,
                    'node_address': node_address,
                    'max_range': max_range,
                    'voltage': '10–30 V DC',
                    'protection_degree': 'IP65',
                    'temperature_range': '-30 °C to +85 °C',
                    'housing_material': 'Stainless Steel',
                },
            )
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} [{parent_type}] {interface}')

        # ── Other components ──────────────────────────────────────────
        other_components = [
            {
                'part_number': 'EEA12875',
                'name': 'Tower Light',
                'category': self.cats['optical'],
                'description': 'Compact LED tower light for crane status indication. Robust ABS housing with polycarbonate light segments.',
                'voltage': '12–30 V DC',
                'connector_type': 'M12 Plug',
                'housing_material': 'ABS',
                'housing_dimensions': 'Ø45 mm × 97.8 mm',
                'colors': 'Red, Yellow, Green',
                'protection_degree': 'IP67',
                'temperature_range': '-25 °C to +70 °C',
                'pin_configuration': 'Pin 1: Red | Pin 2: Yellow and Green',
                'specifications': [
                    ('Light source', 'LED', ''),
                    ('Light segment material', 'Polycarbonate', ''),
                    ('Number of segments', '3', ''),
                    ('Flash frequency', '1', 'Hz'),
                ],
            },
            {
                'part_number': 'EEA13001',
                'name': 'Ultrasonic Sensor',
                'category': self.cats['object-detection'],
                'description': 'Ultrasonic proximity sensor for object detection in crane and industrial applications.',
                'voltage': '15–30 V DC',
                'current': '≤ 60 mA',
                'connector_type': 'M12 (4-pin)',
                'housing_material': 'PBT',
                'housing_dimensions': 'Ø30 × 75 mm',
                'protection_degree': 'IP67',
                'temperature_range': '-25 °C to +70 °C',
                'specifications': [
                    ('Detection range', '0.2–4', 'm'),
                    ('Beam angle', '10', '°'),
                    ('Output', 'NPN/PNP switching', ''),
                    ('Response time', '< 40', 'ms'),
                ],
            },
            {
                'part_number': 'EEA13002',
                'name': 'Inductive Sensor',
                'category': self.cats['object-detection'],
                'description': 'Flush-mountable inductive proximity sensor for metal object detection.',
                'voltage': '10–30 V DC',
                'current': '≤ 10 mA',
                'connector_type': 'M8 (3-pin)',
                'housing_material': 'Stainless Steel',
                'housing_dimensions': 'Ø8 × 50 mm',
                'protection_degree': 'IP68',
                'temperature_range': '-25 °C to +85 °C',
                'specifications': [
                    ('Sensing distance', '2', 'mm'),
                    ('Output', 'PNP NO', ''),
                    ('Switching frequency', '500', 'Hz'),
                ],
            },
            {
                'part_number': 'EEA14100',
                'name': 'Rotary Encoder – Single Turn',
                'category': self.cats['angle-measurement'],
                'description': 'Absolute single-turn rotary encoder for angle measurement on crane slewing rings.',
                'voltage': '10–30 V DC',
                'connector_type': 'M12 (8-pin)',
                'housing_material': 'Aluminium',
                'housing_dimensions': 'Ø58 × 46 mm',
                'protection_degree': 'IP67',
                'temperature_range': '-40 °C to +85 °C',
                'interface': 'SSI / CANopen',
                'resolution': '13 bit',
                'specifications': [
                    ('Steps per revolution', '8192', ''),
                    ('Max shaft speed', '6000', 'rpm'),
                    ('Shaft diameter', '10', 'mm'),
                ],
            },
            {
                'part_number': 'EEA14101',
                'name': 'Rotary Encoder – Multi Turn',
                'category': self.cats['angle-measurement'],
                'description': 'Absolute multi-turn rotary encoder with gear-based revolution counting, no battery required.',
                'voltage': '10–30 V DC',
                'connector_type': 'M12 (8-pin)',
                'housing_material': 'Aluminium',
                'housing_dimensions': 'Ø58 × 60 mm',
                'protection_degree': 'IP67',
                'temperature_range': '-40 °C to +85 °C',
                'interface': 'SSI / CANopen',
                'resolution': '25 bit total',
                'specifications': [
                    ('Single turn resolution', '13', 'bit'),
                    ('Multi turn revolutions', '4096', ''),
                    ('Shock resistance', '300', 'g'),
                ],
            },
            {
                'part_number': 'EEA15200',
                'name': 'Pressure Transmitter',
                'category': self.cats['pressure-measurement'],
                'description': 'Ceramic capacitive pressure transmitter for hydraulic circuit monitoring.',
                'voltage': '10–30 V DC',
                'current': '4–20 mA (2-wire)',
                'connector_type': 'DIN 43650 / M12',
                'housing_material': 'Stainless Steel 316L',
                'housing_dimensions': 'Ø30 × 80 mm',
                'protection_degree': 'IP67',
                'temperature_range': '-40 °C to +125 °C',
                'interface': '4...20mA',
                'specifications': [
                    ('Pressure range', '0–400', 'bar'),
                    ('Accuracy', '±0.5 %', 'FS'),
                    ('Overload pressure', '600', 'bar'),
                    ('Process connection', 'G1/4 male', ''),
                ],
            },
            {
                'part_number': 'EEA15201',
                'name': 'Tank Sensor',
                'category': self.cats['tank-sensor'],
                'description': 'Hydraulic oil level sensor for monitoring tank fill level in Palfinger crane hydraulic systems.',
                'voltage': '10–36 V DC',
                'connector_type': 'M12 (4-pin)',
                'housing_material': 'Stainless Steel',
                'housing_dimensions': 'Ø22 × 250 mm',
                'protection_degree': 'IP67',
                'temperature_range': '-20 °C to +80 °C',
                'interface': '4...20mA',
                'resolution': '2mm',
                'max_range': '500mm',
                'specifications': [
                    ('Measurement range', '0–500', 'mm'),
                    ('Accuracy', '±2', 'mm'),
                    ('Media compatibility', 'Hydraulic oil', ''),
                ],
            },
            {
                'part_number': 'EEA12876',
                'name': 'Buzzer',
                'category': self.cats['acoustical'],
                'description': 'Compact piezoelectric buzzer for alarm and warning signals on crane control panels.',
                'voltage': '12–24 V DC',
                'connector_type': 'Flying leads',
                'housing_material': 'ABS',
                'housing_dimensions': 'Ø35 × 25 mm',
                'protection_degree': 'IP55',
                'temperature_range': '-20 °C to +60 °C',
                'specifications': [
                    ('Sound pressure level', '85', 'dB(A) at 1m'),
                    ('Frequency', '2300', 'Hz'),
                    ('Current consumption', '< 30', 'mA'),
                ],
            },
            {
                'part_number': 'EEA12877',
                'name': 'Signal Lamp',
                'category': self.cats['optical'],
                'description': 'LED signal lamp for crane status and warning indication, panel-mount design.',
                'voltage': '12–30 V DC',
                'connector_type': 'Screw terminals',
                'housing_material': 'Polycarbonate',
                'housing_dimensions': 'Ø22 × 45 mm',
                'colors': 'Red, Green, Yellow, Blue, White',
                'protection_degree': 'IP67',
                'temperature_range': '-25 °C to +70 °C',
                'specifications': [
                    ('Light source', 'LED', ''),
                    ('Luminous flux', '50', 'lm'),
                    ('Service life', '50000', 'h'),
                    ('Panel cutout', 'Ø22', 'mm'),
                ],
            },
        ]

        for data in other_components:
            specs = data.pop('specifications', [])
            comp, created = Component.objects.update_or_create(
                part_number=data['part_number'],
                defaults=data,
            )
            action = 'Created' if created else 'Updated'
            comp.specifications.all().delete()
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(
                    component=comp, key=key, value=value, unit=unit, order=order
                )
            self.stdout.write(f'  {action}: {comp.part_number} – {comp.name}')
