from django.core.management.base import BaseCommand
from catalogue.models import Category, Component, Specification


CATEGORIES = [
    {'name': 'Sensors', 'slug': 'sensors', 'icon': 'bi-cpu', 'order': 1, 'children': [
        {'name': 'Position and Distance Measurement', 'slug': 'position-distance', 'icon': 'bi-rulers', 'order': 1},
        {'name': 'Object Detection', 'slug': 'object-detection', 'icon': 'bi-eye', 'order': 2},
        {'name': 'Angle Measurement', 'slug': 'angle-measurement', 'icon': 'bi-arrow-left-right', 'order': 3},
        {'name': 'Pressure Measurement', 'slug': 'pressure-measurement', 'icon': 'bi-thermometer-half', 'order': 4},
    ]},
    {'name': 'Signal Devices', 'slug': 'signal-devices', 'icon': 'bi-lightbulb', 'order': 2, 'children': [
        {'name': 'Acoustical', 'slug': 'acoustical', 'icon': 'bi-volume-up', 'order': 1},
        {'name': 'Optical', 'slug': 'optical', 'icon': 'bi-lamp', 'order': 2},
    ]},
    {'name': 'General Information', 'slug': 'general-information', 'icon': 'bi-info-circle', 'order': 3, 'children': [
        {'name': 'Terms and Abbreviations', 'slug': 'terms-abbreviations', 'icon': 'bi-book', 'order': 1},
        {'name': 'Strategic Focus', 'slug': 'strategic-focus', 'icon': 'bi-bullseye', 'order': 2},
        {'name': 'Contact Information', 'slug': 'contact-information', 'icon': 'bi-person-lines-fill', 'order': 3},
    ]},
]

COMPONENTS = [
    {
        'part_number': 'EEA12875',
        'name': 'Tower Light',
        'category_slug': 'optical',
        'description': 'Compact LED tower light for crane status indication. Robust ABS housing with polycarbonate light segments. Suitable for outdoor crane applications.',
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
            ('Housing', 'Robust ABS', ''),
            ('Number of segments', '3', ''),
            ('Flash frequency', '1', 'Hz'),
            ('Luminous intensity', '200', 'mcd'),
        ],
    },
    {
        'part_number': 'EEA11234',
        'name': 'Linear Encoder – Rope',
        'category_slug': 'position-distance',
        'description': 'Rope-pull position sensor for linear distance measurement on crane booms and cylinders. High precision with robust stainless steel housing.',
        'voltage': '10–30 V DC',
        'current': '≤ 50 mA',
        'connector_type': 'M12 × 1 (4-pin)',
        'housing_material': 'Stainless Steel',
        'housing_dimensions': '65 × 55 × 30 mm',
        'protection_degree': 'IP65',
        'temperature_range': '-30 °C to +85 °C',
        'pin_configuration': 'Pin 1: +UB | Pin 3: GND | Pin 4: Output',
        'specifications': [
            ('Measurement range', '0–5000', 'mm'),
            ('Output signal', '4–20 mA / 0–10 V', ''),
            ('Resolution', '0.1', 'mm'),
            ('Rope material', 'Stainless steel', ''),
            ('Rope diameter', '0.5', 'mm'),
            ('Repeat accuracy', '±0.1', 'mm'),
        ],
    },
    {
        'part_number': 'EEA11235',
        'name': 'Linear Encoder – Cylinder',
        'category_slug': 'position-distance',
        'description': 'Magnetostrictive linear position sensor for hydraulic cylinder stroke measurement.',
        'voltage': '18–30 V DC',
        'connector_type': 'M12 × 1 (5-pin)',
        'housing_material': 'Aluminium',
        'housing_dimensions': 'Stroke + 100 mm',
        'protection_degree': 'IP67',
        'temperature_range': '-40 °C to +85 °C',
        'specifications': [
            ('Measurement range', '100–4000', 'mm'),
            ('Output signal', 'SSI / Analog 4–20 mA', ''),
            ('Resolution', '0.01', 'mm'),
            ('Linearity', '±0.05 %', 'FS'),
            ('Shock resistance', '100', 'g'),
        ],
    },
    {
        'part_number': 'EEA13001',
        'name': 'Ultrasonic Sensor',
        'category_slug': 'object-detection',
        'description': 'Ultrasonic proximity sensor for object detection and distance measurement in crane and industrial applications.',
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
            ('Blind zone', '< 200', 'mm'),
        ],
    },
    {
        'part_number': 'EEA13002',
        'name': 'Inductive Sensor',
        'category_slug': 'object-detection',
        'description': 'Flush-mountable inductive proximity sensor for metal object detection in harsh environments.',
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
            ('Hysteresis', '< 15 %', ''),
        ],
    },
    {
        'part_number': 'EEA14100',
        'name': 'Rotary Encoder – Single Turn',
        'category_slug': 'angle-measurement',
        'description': 'Absolute single-turn rotary encoder for angle measurement on crane slewing rings and winches.',
        'voltage': '10–30 V DC',
        'connector_type': 'M12 (8-pin)',
        'housing_material': 'Aluminium',
        'housing_dimensions': 'Ø58 × 46 mm',
        'protection_degree': 'IP67',
        'temperature_range': '-40 °C to +85 °C',
        'specifications': [
            ('Resolution', '13', 'bit'),
            ('Steps per revolution', '8192', ''),
            ('Output interface', 'SSI / CANopen', ''),
            ('Max shaft speed', '6000', 'rpm'),
            ('Shaft diameter', '10', 'mm'),
        ],
    },
    {
        'part_number': 'EEA14101',
        'name': 'Rotary Encoder – Multi Turn',
        'category_slug': 'angle-measurement',
        'description': 'Absolute multi-turn rotary encoder with gear-based revolution counting, no battery required.',
        'voltage': '10–30 V DC',
        'connector_type': 'M12 (8-pin)',
        'housing_material': 'Aluminium',
        'housing_dimensions': 'Ø58 × 60 mm',
        'protection_degree': 'IP67',
        'temperature_range': '-40 °C to +85 °C',
        'specifications': [
            ('Single turn resolution', '13', 'bit'),
            ('Multi turn revolutions', '4096', ''),
            ('Total resolution', '25', 'bit'),
            ('Output interface', 'SSI / CANopen', ''),
            ('Shock resistance', '300', 'g'),
        ],
    },
    {
        'part_number': 'EEA15200',
        'name': 'Pressure Transmitter',
        'category_slug': 'pressure-measurement',
        'description': 'Ceramic capacitive pressure transmitter for hydraulic circuit monitoring on Palfinger cranes.',
        'voltage': '10–30 V DC',
        'current': '4–20 mA (2-wire)',
        'connector_type': 'DIN 43650 / M12',
        'housing_material': 'Stainless Steel 316L',
        'housing_dimensions': 'Ø30 × 80 mm',
        'protection_degree': 'IP67',
        'temperature_range': '-40 °C to +125 °C',
        'specifications': [
            ('Pressure range', '0–400', 'bar'),
            ('Accuracy', '±0.5 %', 'FS'),
            ('Overload pressure', '600', 'bar'),
            ('Burst pressure', '1200', 'bar'),
            ('Process connection', 'G1/4 male', ''),
        ],
    },
    {
        'part_number': 'EEA15201',
        'name': 'Tank Sensor',
        'category_slug': 'position-distance',
        'description': 'Hydraulic oil level sensor for monitoring tank fill level in Palfinger crane hydraulic systems.',
        'voltage': '10–36 V DC',
        'connector_type': 'M12 (4-pin)',
        'housing_material': 'Stainless Steel',
        'housing_dimensions': 'Ø22 × 250 mm',
        'protection_degree': 'IP67',
        'temperature_range': '-20 °C to +80 °C',
        'specifications': [
            ('Measurement range', '0–500', 'mm'),
            ('Output signal', '4–20 mA', ''),
            ('Accuracy', '±2', 'mm'),
            ('Media compatibility', 'Hydraulic oil', ''),
        ],
    },
    {
        'part_number': 'EEA12876',
        'name': 'Buzzer',
        'category_slug': 'acoustical',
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
            ('Tone type', 'Continuous / Intermittent', ''),
        ],
    },
    {
        'part_number': 'EEA12877',
        'name': 'Signal Lamp',
        'category_slug': 'optical',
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


class Command(BaseCommand):
    help = 'Load initial Palfinger Sensor Catalogue data'

    def handle(self, *args, **options):
        self.stdout.write('Loading categories...')
        cat_map = {}

        for root_data in CATEGORIES:
            children = root_data.pop('children', [])
            root, _ = Category.objects.update_or_create(
                slug=root_data['slug'],
                defaults={**root_data, 'parent': None},
            )
            cat_map[root.slug] = root
            self.stdout.write(f'  Category: {root.name}')

            for child_data in children:
                child, _ = Category.objects.update_or_create(
                    slug=child_data['slug'],
                    defaults={**child_data, 'parent': root},
                )
                cat_map[child.slug] = child
                self.stdout.write(f'    Subcategory: {child.name}')

        self.stdout.write('Loading components...')
        for data in COMPONENTS:
            specs = data.pop('specifications', [])
            category_slug = data.pop('category_slug')
            category = cat_map[category_slug]

            component, created = Component.objects.update_or_create(
                part_number=data['part_number'],
                defaults={**data, 'category': category},
            )
            action = 'Created' if created else 'Updated'

            component.specifications.all().delete()
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(
                    component=component, key=key, value=value, unit=unit, order=order
                )

            self.stdout.write(f'  {action}: {component.part_number} – {component.name}')

        self.stdout.write(self.style.SUCCESS(
            f'\nDone! Loaded {len(COMPONENTS)} components across {Category.objects.count()} categories.'
        ))
