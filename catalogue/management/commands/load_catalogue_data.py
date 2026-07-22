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
        # One-time slug/name fix: "SL00/GS80ii" was a typo
        Category.objects.filter(slug='sl00-gs80ii').update(slug='sl00-gs80', name='SL00/GS80')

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
        self.cats['sl00-gs80'] = _cat(
            'SL00/GS80', 'sl00-gs80', parent=rope, order=1,
            description=(
                'Magnetic sensor system, 16:1 backlash-free gearbox. '
                'Housing dimensions: □80mm. '
                'Compact plastic housing with MH-II-GS60 Encoder. '
                'Used for outrigger length measurement. SIL available.'
            ))
        self.cats['sl00-gs130'] = _cat(
            'SL00/GS130', 'sl00-gs130', parent=rope, order=2,
            description=(
                'Magnetic sensor system, 16:1 backlash-free gearbox. '
                'Housing dimensions: □130mm. '
                'Compact plastic housing with MH-II-GS60 Encoder. '
                'Used for outrigger length measurement. SIL available.'
            ))
        self.cats['sl00-gs160'] = _cat(
            'SL00/GS160', 'sl00-gs160', parent=rope, order=3,
            description=(
                'Magnetic sensor system, 32:1 backlash-free gearbox. '
                'Drum diameter: 160mm. '
                'Robust design, open drum with MH-II-GS60 Encoder. '
                'Used for extension length measurement. SIL available.'
            ))
        self.cats['sl00-gs210'] = _cat(
            'SL00/GS210', 'sl00-gs210', parent=rope, order=4,
            description=(
                'Magnetic sensor system, 32:1 backlash-free gearbox. '
                'Drum diameter: 206mm. '
                'Robust design, open drum with MH-II-GS60 Encoder. '
                'Used for extension length measurement. SIL available.'
            ))
        self.cats['sl30-gs86'] = _cat(
            'SL30/GS86', 'sl30-gs86', parent=rope, order=5,
            description=(
                'Magnetic sensor system, 64:1 backlash-free gearbox. '
                'Housing dimensions: □86mm. '
                'Robust design, high accuracy with MH-II-GS60 Encoder. '
                'Used for extension length measurement. SIL available.'
            ))
        self.cats['sl30-gs130'] = _cat(
            'SL30/GS130', 'sl30-gs130', parent=rope, order=6,
            description=(
                'Magnetic sensor system, 64:1 backlash-free gearbox. '
                'Housing dimensions: □130mm. '
                'Robust design, high accuracy with MH-II-GS60 Encoder. '
                'Used for extension length measurement. SIL available.'
            ))

        # ── L4: Cylinder HLT1100 type variants ───────────────────────
        self.cats['hlt1100-40mm'] = _cat(
            'HLT1100 – Ø56×L40mm', 'hlt1100-40mm', parent=cylinder, order=1,
            description=(
                'Magnetostriction sensor, Ø56mm × L = 40mm. '
                'Robust stainless-steel housing. '
                'Used for outrigger length measurement. SIL available.'
            ))
        self.cats['hlt1100-63mm'] = _cat(
            'HLT1100 – Ø56×L63mm', 'hlt1100-63mm', parent=cylinder, order=2,
            description=(
                'Magnetostriction sensor, Ø56mm × L = 63mm. '
                'Robust stainless-steel housing. '
                'Used for slewing angle measurement. SIL available.'
            ))
        self.cats['hlt1100-21mm'] = _cat(
            'HLT1100 – Ø48×L21mm', 'hlt1100-21mm', parent=cylinder, order=3,
            description=(
                'Magnetostriction sensor, Ø48mm × L = 21mm. '
                'For full cylinder integration. '
                'Used for boom angle measurement. SIL available.'
            ))

        # ── ITS-65 subcategory under Tank Sensor ─────────────────────
        self.cats['its-65'] = _cat(
            'ITS-65', 'its-65', parent=tank, order=1,
            description=(
                'Capacitive sensor system, flange diameter 65mm. '
                'Robust aluminium housing. Detects filling level and '
                'medium temperature in hydraulic tanks.'
            ))

        # ── L3: Object Detection — sensor groups ──────────────────────
        inductive_sensors = _cat(
            'Inductive Sensors', 'inductive-sensors',
            parent=obj_det, icon='bi-magnet', order=1,
            description=(
                'Inductive proximity sensors for detection of metallic objects. '
                'Available in cylindrical, rectangular, and pressure-resistant designs.'
            ))
        ultrasonic_sensors = _cat(
            'Ultrasonic Sensors', 'ultrasonic-sensors',
            parent=obj_det, icon='bi-soundwave', order=2,
            description=(
                'Ultrasonic proximity sensors using runtime measurement of '
                'high-frequency sound pulses for object detection.'
            ))

        # ── L4: Inductive design families ────────────────────────────
        cylindrical = _cat(
            'Cylindrical Design', 'cylindrical-design',
            parent=inductive_sensors, icon='bi-circle', order=1,
            description=(
                'Inductive sensor system. Cylindrical M18 housing. '
                'Flush mountable. Types: IFC, IG/IGC, XS1N. '
                'Detection of steel, stainless steel, brass, aluminium and copper.'
            ))
        rectangular = _cat(
            'Rectangular Design', 'rectangular-design',
            parent=inductive_sensors, icon='bi-grid-1x2', order=2,
            description=(
                'Inductive sensor system. Rectangular housing. '
                'Flush mountable. Detection of Fe-Metal. Types: XS7, IL.'
            ))
        pressure_resistant = _cat(
            'Pressure-Resistant Design', 'pressure-resistant-design',
            parent=inductive_sensors, icon='bi-shield-fill', order=3,
            description=(
                'Inductive sensor system. M12 × 1 / L = 64mm housing. '
                'Flush mountable. Pressure-resistant up to 500 bar. '
                'Precise detection of Fe-Metal. Types: KJD, BHS.'
            ))

        # ── L4: Ultrasonic type ───────────────────────────────────────
        self.cats['ub1000'] = _cat(
            'UB1000', 'ub1000', parent=ultrasonic_sensors, icon='bi-soundwave', order=1,
            description=(
                'Ultrasonic sensor system. '
                'Housing dimensions: M18 × 1 / L = 85mm. '
                'Robust nickel-plated brass housing. '
                'Used for object detection.'
            ))

        # ── L5: Cylindrical type variants ─────────────────────────────
        self.cats['ifc'] = _cat(
            'IFC', 'ifc', parent=cylindrical, order=1,
            description=(
                'Inductive sensor system. '
                'Housing dimensions: M18 × L. '
                'Flush mountable. '
                'Detection of steel, stainless steel, brass, aluminium and copper.'
            ))
        self.cats['ig-igc'] = _cat(
            'IG and IGC', 'ig-igc', parent=cylindrical, order=2,
            description=(
                'Inductive sensor system. '
                'Housing dimensions: M18 × 1 / L. '
                'Robust brass white bronze coated housing. '
                'Flush mountable. '
                'Detection of steel, stainless steel, brass, aluminium and copper.'
            ))
        self.cats['xs1n'] = _cat(
            'XS1N', 'xs1n', parent=cylindrical, order=3,
            description=(
                'Inductive sensor system. '
                'Housing dimensions: M18 × 1 / L. '
                'Robust nickel-plated brass housing. '
                'Flush mountable. SIL available.'
            ))

        # ── L5: Rectangular type variants ─────────────────────────────
        self.cats['xs7'] = _cat(
            'XS7', 'xs7', parent=rectangular, order=1,
            description=(
                'Inductive sensor system. '
                'Housing dimensions: 26×26×13mm (L×W×H). '
                'Robust PBT housing. Flush mountable. Detection of Fe-Metal.'
            ))
        self.cats['il'] = _cat(
            'IL', 'il', parent=rectangular, order=2,
            description=(
                'Inductive sensor system. '
                'Housing dimensions: 44×8×8mm (L×W×H). '
                'Robust brass white bronze coated housing. Flush mountable. Detection of Fe-Metal.'
            ))

        # ── L5: Pressure-Resistant type variants ──────────────────────
        self.cats['kjd'] = _cat(
            'KJD', 'kjd', parent=pressure_resistant, order=1,
            description=(
                'Inductive sensor system. '
                'Housing dimensions: M12 × 1 / L = 64mm. '
                'Flush mountable. Pressure-resistant up to 500 bar. Precise detection of Fe-Metal.'
            ))
        self.cats['bhs'] = _cat(
            'BHS', 'bhs', parent=pressure_resistant, order=2,
            description=(
                'Inductive sensor system. '
                'Housing dimensions: M12 × 1 / L = 64mm. '
                'Flush mountable. Pressure-resistant up to 500 bar. Precise detection of Fe-Metal.'
            ))

        self.cats['inductive-sensors'] = inductive_sensors
        self.cats['ultrasonic-sensors'] = ultrasonic_sensors
        self.cats['cylindrical-design'] = cylindrical
        self.cats['rectangular-design'] = rectangular
        self.cats['pressure-resistant-design'] = pressure_resistant

        # ── L3/L4/L5: Angle Measurement ───────────────────────────────
        rotary_encoder = _cat('Rotary Encoder', 'rotary-encoder',
                              parent=angle, icon='bi-arrow-clockwise', order=1)
        inclination_encoder = _cat('Inclination Encoder', 'inclination-encoder',
                                   parent=angle, icon='bi-bar-chart-line', order=2)
        tilt_switch = _cat('Tilt Switch', 'tilt-switch',
                           parent=angle, icon='bi-phone-landscape', order=3)

        self.cats['gs66'] = _cat(
            'GS66', 'gs66', parent=inclination_encoder, order=1,
            description=(
                'MEMS based system with Gyro sensor. '
                'Housing dimensions: □ 66mm. '
                'Robust anodized aluminium housing. '
                'Used for vehicle and platform angle measurement. SIL available.'
            ))
        self.cats['hg-free'] = _cat(
            'Hg-free', 'hg-free', parent=tilt_switch, order=1,
            description=(
                'Fluid based sensor system. Mercury-free tilt switch. '
                'Detection of angles of inclination.'
            ))
        self.cats['qg40n'] = _cat(
            'QG40N', 'qg40n', parent=tilt_switch, order=2,
            description=(
                'MEMS-Technology tilt switch. '
                'Housing dimensions: 50×40×25mm (L×W×H). '
                'Robust arnite housing. '
                'Detection of angles of inclination. SIL available.'
            ))

        single_turn = _cat('Single Turn', 'single-turn',
                           parent=rotary_encoder, icon='bi-arrow-repeat', order=1)
        multi_turn = _cat('Multi Turn', 'multi-turn',
                          parent=rotary_encoder, icon='bi-arrow-counterclockwise', order=2)

        self.cats['tbn25'] = _cat(
            'TBN25', 'tbn25', parent=single_turn, order=1,
            description=(
                'Magnetic sensor system. Flange diameter: 25mm, Palfinger-specific. '
                'Robust stainless-steel housing. Used for boom angle measurement. SIL available.'
            ))
        self.cats['tbn58'] = _cat(
            'TBN58', 'tbn58', parent=single_turn, order=2,
            description=(
                'Magnetic sensor system. Flange diameter: 58mm, Synchro flange. '
                'Robust aluminium housing. Used for slewing angle measurement. SIL available.'
            ))
        self.cats['mh-ii-gs60'] = _cat(
            'MH-II-GS60', 'mh-ii-gs60', parent=multi_turn, order=1,
            description=(
                'Magnetic sensor system, backlash-free gearbox. '
                'Flange diameter: 58mm, synchro flange. '
                'Robust anodized aluminium housing. '
                'Used for extension and rope length measurement. SIL available.'
            ))
        self.cats['trn58'] = _cat(
            'TRN58', 'trn58', parent=multi_turn, order=2,
            description=(
                'Magnetic sensor system. Flange diameter: 58mm, Clamping flange. '
                'Robust aluminium housing. Used for winch rope length measurement. SIL available.'
            ))

        # ── Leaf / reference categories ───────────────────────────────
        self.cats['tank-sensor'] = tank
        self.cats['object-detection'] = obj_det
        self.cats['angle-measurement'] = angle
        self.cats['pressure-measurement'] = pressure

        # ── L3: Pressure Transmitter ───────────────────────────────────
        pressure_transmitter = _cat(
            'Pressure Transmitter', 'pressure-transmitter',
            parent=pressure, icon='bi-speedometer2', order=1,
        )
        self.cats['pressure-transmitter'] = pressure_transmitter

        # ── L4: Transmitter types ──────────────────────────────────────
        self.cats['hpt1746'] = _cat(
            'HPT1746', 'hpt1746', parent=pressure_transmitter, order=1,
            description=(
                'Metal thin-film pressure transmitter. '
                'Mechanical connection: G1/4 A. '
                'Robust stainless-steel housing. '
                'Used for boom and stabilizer pressure measurement. SIL available.'
            ))
        self.cats['hda4746'] = _cat(
            'HDA4746', 'hda4746', parent=pressure_transmitter, order=2,
            description=(
                'Dual output metal thin-film pressure transmitter. '
                'Mechanical connection: G1/4 A. '
                'Robust stainless-steel housing. '
                'Used for boom and stabilizer pressure measurement. SIL available.'
            ))
        self.cats['mhs-1'] = _cat(
            'MHS-1', 'mhs-1', parent=pressure_transmitter, order=3,
            description=(
                'Dual output metal thin-film pressure transmitter. '
                'Mechanical connection: G1/4 A. '
                'Robust stainless-steel housing. '
                'Used for boom and stabilizer pressure measurement. SIL available.'
            ))
        self.cats['mh-2'] = _cat(
            'MH-2', 'mh-2', parent=pressure_transmitter, order=4,
            description=(
                'Metal thin-film pressure transmitter. '
                'Mechanical connection: G1/4 A. '
                'Fiberglass reinforced plastic housing. '
                'Used for boom pressure measurement.'
            ))

        # ── L2: Signal Devices ────────────────────────────────────────
        acoustical = _cat('Acoustical', 'acoustical',
                          parent=signal, icon='bi-volume-up', order=1)
        self.cats['acoustical'] = acoustical
        optical = _cat('Optical', 'optical', parent=signal, icon='bi-lamp', order=2)
        self.cats['optical'] = optical

        # ── L3: Optical device families ───────────────────────────────
        strobe_light = _cat(
            'Strobe Light', 'strobe-light', parent=optical, icon='bi-lightning-charge', order=1,
            description='Flashing LED signal lights for crane warning and status indication.')
        steady_light = _cat(
            'Steady Light', 'steady-light', parent=optical, icon='bi-circle-fill', order=2,
            description='Steady-on LED signal lights for continuous status indication.')
        working_light = _cat(
            'Working Light', 'working-light', parent=optical, icon='bi-lamp', order=3,
            description='High-intensity LED work lights for crane operation lighting.')
        tower_light = _cat(
            'Tower Light', 'tower-light', parent=optical, icon='bi-stack', order=4,
            description='Multi-segment LED tower lights for crane status indication.')

        # ── L4: Strobe Light types ─────────────────────────────────────
        self.cats['pdh'] = _cat(
            'PDH', 'pdh', parent=strobe_light, order=1,
            description='High design strobe light. Ø75mm × H101mm. Polycarbonate housing.')
        self.cats['pdl'] = _cat(
            'PDL', 'pdl', parent=strobe_light, order=2,
            description='Low design strobe light. Ø75mm × H55mm. Polycarbonate housing.')

        # ── L4: Tower Light type ───────────────────────────────────────
        self.cats['tl50'] = _cat(
            'TL50', 'tl50', parent=tower_light, order=1,
            description='TL50 multi-segment LED tower light. Ø45mm housing. BANNER Engineering.')

        self.cats['steady-light'] = steady_light
        self.cats['working-light'] = working_light

        # ── L4: Working Light types ────────────────────────────────────
        self.cats['go410'] = _cat(
            'GO410', 'go410', parent=working_light, order=1,
            description='NORDIC LIGHTS GO410. 1200 lm. Compact robust aluminium housing. 18W.')
        self.cats['go420'] = _cat(
            'GO420', 'go420', parent=working_light, order=2,
            description='NORDIC LIGHTS GO420. 2000 lm. Compact robust aluminium housing. 29W.')
        self.cats['go430'] = _cat(
            'GO430', 'go430', parent=working_light, order=3,
            description='NORDIC LIGHTS GO430. 3000 lm. Compact robust aluminium housing. 44W.')
        self.cats['n4402'] = _cat(
            'N4402', 'n4402', parent=working_light, order=4,
            description='NORDIC LIGHTS N4402. 4200 lm high-performance working light.')
        self.cats['pro330'] = _cat(
            'PRO330', 'pro330', parent=working_light, order=5,
            description='NORDIC LIGHTS PRO330. 3000 lm. Glass lens. 28W.')

        # ── L3: Acoustical tone families ──────────────────────────────
        continuous_tone = _cat(
            'Continuous Tone', 'continuous-tone',
            parent=acoustical, icon='bi-soundwave', order=1,
            description='Buzzer and horn devices emitting a continuous warning tone.')
        alternating_tone = _cat(
            'Alternating Tone', 'alternating-tone',
            parent=acoustical, icon='bi-arrow-repeat', order=2,
            description='Devices emitting pulsed or alternating warning tones.')

        # ── L4: Continuous Tone types ─────────────────────────────────
        self.cats['hu-ct'] = _cat(
            'HU', 'hu-ct', parent=continuous_tone, order=1,
            description='HU series continuous-tone buzzer. ABS housing, bracket mounting.')
        self.cats['bus-ct'] = _cat(
            'BUS', 'bus-ct', parent=continuous_tone, order=2,
            description='BUS series continuous-tone horn. PA66+15%GF housing.')

        # ── L4: Alternating Tone types ────────────────────────────────
        self.cats['hu-at'] = _cat(
            'HU', 'hu-at', parent=alternating_tone, order=1,
            description='HU series alternating/pulse-tone buzzer. Bracket mounting.')
        self.cats['bus-at'] = _cat(
            'BUS', 'bus-at', parent=alternating_tone, order=2,
            description='BUS series alternating/pulse-tone horn. PA66+15%GF housing.')

        # ── L2: General Information ───────────────────────────────────
        _cat('Terms and Abbreviations', 'terms-abbreviations',
             parent=general, icon='bi-book', order=1)
        _cat('Strategic Focus', 'strategic-focus',
             parent=general, icon='bi-lightning-charge', order=2)
        _cat('Contact Information', 'contact-information',
             parent=general, icon='bi-person-lines-fill', order=3)

        self.stdout.write(f'  {Category.objects.count()} categories ready.')

    # ------------------------------------------------------------------ #
    #  Components                                                          #
    # ------------------------------------------------------------------ #
    def _load_components(self):
        # Remove outdated / placeholder components
        Component.objects.filter(part_number__in=[
            'EEA11234', 'EEA11235', 'EEA15201', 'EEA13002',
            'EEA14100', 'EEA14101',  # replaced by structured TBN25/TBN58/MH-II-GS60 data
            'EEA13001',              # not a UB1000 product
            'EEA15200',              # replaced by structured HPT1746/HDA4746/MHS-1/MH-2 data
        ]).delete()

        rope_data = [
            # ── SL00/GS80 ──────────────────────────────────────────────
            ('sl00-gs80', 'EEA12091', 'CO-Safety', '1mm', '0.2m, M12 Plug', '0x21, 3500mm'),
            ('sl00-gs80', 'EEA10033', 'CO-Safety', '1mm', '5m, open end',   '3500mm'),
            ('sl00-gs80', 'EEA10029', '4...20mA',  '14 Bit/360°', '5m, open end', '3500mm'),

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

        _rope_overview_specs = {
            'sl00-gs80': [
                ('Sensor Type', 'Magnetic sensor system', ''),
                ('Gearbox', '16:1 backlash-free', ''),
                ('Housing', '□80mm, compact plastic', ''),
                ('Encoder', 'MH-II-GS60', ''),
                ('Application', 'Outrigger length measurement', ''),
                ('SIL', 'Available', ''),
            ],
            'sl00-gs130': [
                ('Sensor Type', 'Magnetic sensor system', ''),
                ('Gearbox', '16:1 backlash-free', ''),
                ('Housing', '□130mm, compact plastic', ''),
                ('Encoder', 'MH-II-GS60', ''),
                ('Application', 'Outrigger length measurement', ''),
                ('SIL', 'Available', ''),
            ],
            'sl00-gs160': [
                ('Sensor Type', 'Magnetic sensor system', ''),
                ('Gearbox', '32:1 backlash-free', ''),
                ('Drum Diameter', '160', 'mm'),
                ('Encoder', 'MH-II-GS60', ''),
                ('Application', 'Extension length measurement', ''),
                ('SIL', 'Available', ''),
            ],
            'sl00-gs210': [
                ('Sensor Type', 'Magnetic sensor system', ''),
                ('Gearbox', '32:1 backlash-free', ''),
                ('Drum Diameter', '206', 'mm'),
                ('Encoder', 'MH-II-GS60', ''),
                ('Application', 'Extension length measurement', ''),
                ('SIL', 'Available', ''),
            ],
            'sl30-gs86': [
                ('Sensor Type', 'Magnetic sensor system', ''),
                ('Gearbox', '64:1 backlash-free', ''),
                ('Encoder', 'MH-II-GS60 (high accuracy)', ''),
                ('Application', 'Extension length measurement', ''),
                ('SIL', 'Available', ''),
            ],
            'sl30-gs130': [
                ('Sensor Type', 'Magnetic sensor system', ''),
                ('Gearbox', '64:1 backlash-free', ''),
                ('Encoder', 'MH-II-GS60 (high accuracy)', ''),
                ('Application', 'Extension length measurement', ''),
                ('SIL', 'Available', ''),
            ],
        }

        for cat_slug, part_number, interface, resolution, connection, additional in rope_data:
            cable_length, connector_type = _parse_connection(connection)
            node_address, max_range = _parse_additional(additional, interface)
            category = self.cats[cat_slug]
            parent_type = category.name

            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': 'Linear Encoder – Rope',
                    'category': category,
                    'description': '',
                    'manufacturer': 'FSG',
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
            comp.specifications.all().delete()
            for order, (key, value, unit) in enumerate(_rope_overview_specs[cat_slug]):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} [{parent_type}] {interface}')

        # ── Other components ──────────────────────────────────────────
        _cyl_common = {
            'name': 'Linear Encoder – Cylinder',
            'manufacturer': 'Hydac',
            'housing_material': 'Stainless Steel',
            'voltage': '10–30 V DC',
            'protection_degree': 'IP67',
        }
        cylinder_components = [
            # ── HLT1100 Ø56mm × L=40mm — Outrigger length ────────────────────
            {
                'part_number': 'EEA12093',
                'category': self.cats['hlt1100-40mm'],
                'interface': 'CO-Safety', 'resolution': '1mm',
                'connector_type': 'M12 Plug', 'cable_length': '0.2m',
                'node_address': '0x21', 'max_range': '1435mm',
                'housing_dimensions': 'Ø56mm × L = 40mm',
            },
            {
                'part_number': 'EEA10035',
                'category': self.cats['hlt1100-40mm'],
                'interface': '4...20mA', 'resolution': '0.5% FS',
                'connector_type': 'Open end', 'cable_length': '5m',
                'max_range': '1435mm', 'housing_dimensions': 'Ø56mm × L = 40mm',
            },
            # ── HLT1100 Ø56mm × L=63mm — Slewing angle ───────────────────────
            {
                'part_number': 'EEA11803',
                'category': self.cats['hlt1100-63mm'],
                'interface': 'CO-Safety', 'resolution': '0.1mm',
                'connector_type': 'M12 Plug', 'cable_length': '0.2m',
                'node_address': '0x11', 'max_range': '631mm',
                'housing_dimensions': 'Ø56mm × L = 63mm',
            },
            {
                'part_number': 'EEA14711',
                'category': self.cats['hlt1100-63mm'],
                'interface': 'CO-Safety', 'resolution': '0.05mm',
                'connector_type': 'M12 Plug', 'cable_length': '0.2m',
                'node_address': '0x05', 'max_range': '631mm',
                'housing_dimensions': 'Ø56mm × L = 63mm',
            },
            # ── HLT1100 Ø48mm × L=21mm — Full cylinder, boom angle ───────────
            {
                'part_number': 'YE81750',
                'category': self.cats['hlt1100-21mm'],
                'interface': 'CO-Safety', 'resolution': '0.05mm',
                'connector_type': 'M12 Plug',
                'node_address': '0x09', 'max_range': '975mm',
                'housing_dimensions': 'Ø48mm × L = 21mm',
            },
        ]

        _cyl_overview_specs = {
            'hlt1100-40mm': [
                ('Sensor Type', 'HLT1100 Magnetostriction sensor', ''),
                ('Application', 'Outrigger length measurement', ''),
                ('SIL', 'Available', ''),
            ],
            'hlt1100-63mm': [
                ('Sensor Type', 'HLT1100 Magnetostriction sensor', ''),
                ('Application', 'Slewing angle measurement', ''),
                ('SIL', 'Available', ''),
            ],
            'hlt1100-21mm': [
                ('Sensor Type', 'HLT1100 Magnetostriction sensor', ''),
                ('Integration', 'Full cylinder integration', ''),
                ('Application', 'Boom angle measurement', ''),
                ('SIL', 'Available', ''),
            ],
        }

        for data in cylinder_components:
            cat = data['category']
            defaults = {**_cyl_common, **data, 'description': ''}
            comp, created = Component.objects.update_or_create(
                part_number=defaults.pop('part_number'),
                defaults=defaults,
            )
            comp.specifications.all().delete()
            for order, (key, value, unit) in enumerate(_cyl_overview_specs[cat.slug]):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {comp.part_number} – {comp.name}')

        _tank_overview = [
            ('Sensor Type', 'ITS-65 Capacitive sensor system', ''),
            ('Flange Diameter', '65', 'mm'),
            ('Application', 'Detects filling level and medium temperature in hydraulic tanks', ''),
        ]
        tank_components = [
            # ── ITS-65 Capacitive sensor system ──────────────────────────────
            {
                'part_number': 'EEA6328A',
                'specs': _tank_overview + [('Level Range', '20–500', 'mm'), ('Sensor Length', '510', 'mm')],
                'max_range': '500mm', 'cable_length': '3m', 'connector_type': 'M12 Plug',
                'housing_dimensions': 'Ø65mm flange × L = 510mm',
            },
            {
                'part_number': 'EEA6329A',
                'specs': _tank_overview + [('Level Range', '20–730', 'mm'), ('Sensor Length', '740', 'mm')],
                'max_range': '730mm', 'cable_length': '3m', 'connector_type': 'M12 Plug',
                'housing_dimensions': 'Ø65mm flange × L = 740mm',
            },
            {
                'part_number': 'EEA6330A',
                'specs': _tank_overview + [('Level Range', '20–950', 'mm'), ('Sensor Length', '960', 'mm')],
                'max_range': '950mm', 'cable_length': '3m', 'connector_type': 'M12 Plug',
                'housing_dimensions': 'Ø65mm flange × L = 960mm',
            },
            {
                'part_number': 'EEA6331A',
                'specs': _tank_overview + [('Level Range', '20–1045', 'mm'), ('Sensor Length', '1055', 'mm')],
                'max_range': '1045mm', 'cable_length': '3m', 'connector_type': 'M12 Plug',
                'housing_dimensions': 'Ø65mm flange × L = 1055mm',
            },
            {
                'part_number': 'EEA12592',
                'specs': _tank_overview + [('Level Range', '20–740', 'mm'), ('Sensor Length', '750', 'mm')],
                'max_range': '740mm', 'cable_length': '5m', 'connector_type': 'Open end',
                'housing_dimensions': 'Ø65mm flange × L = 750mm',
            },
            {
                'part_number': 'EEA10031A',
                'specs': _tank_overview + [('Level Range', '140–1045', 'mm'), ('Sensor Length', '1055', 'mm')],
                'max_range': '1045mm', 'cable_length': '3m', 'connector_type': 'M12 Plug',
                'housing_dimensions': 'Ø65mm flange × L = 1055mm',
            },
        ]

        _tank_common = {
            'name': 'Tank Sensor – ITS-65',
            'category': self.cats['its-65'],
            'description': '',
            'manufacturer': 'BEDIA Motorentechnik',
            'interface': '2 × 4...20mA',
            'temperature_range': '-40 to +100 °C',
            'housing_material': 'Aluminium',
            'protection_degree': 'IP67',
            'voltage': '10–30 V DC',
        }

        for data in tank_components:
            specs = data.pop('specs')
            part_number = data.pop('part_number')
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={**_tank_common, **data},
            )
            comp.specifications.all().delete()
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {comp.part_number} – {comp.name}')

        # ── Inductive sensors (Cylindrical Design) ───────────────────
        _ind_overview = {
            'IFC': [
                ('Sensor Type', 'IFC Inductive sensor system', ''),
                ('Housing', 'M18 × L, brass (white bronze coated), flush mountable', ''),
                ('Application', 'Detection of steel, stainless steel, brass, aluminium and copper', ''),
            ],
            'IG/IGC': [
                ('Sensor Type', 'IG / IGC Inductive sensor system', ''),
                ('Housing', 'M18 × 1 / L, robust brass white bronze coated, flush mountable', ''),
                ('Application', 'Detection of steel, stainless steel, brass, aluminium and copper', ''),
            ],
            'XS1N': [
                ('Sensor Type', 'XS1N Inductive sensor system', ''),
                ('Housing', 'M18 × 1 / L, nickel-plated brass, flush mountable', ''),
                ('SIL', 'Available', ''),
            ],
        }
        _housing_material = {
            'IFC':    'Brass (white bronze coated)',
            'IG/IGC': 'Brass (white bronze coated)',
            'XS1N':   'Nickel-plated brass',
        }
        inductive_data = [
            # sensor_type, part_number,  interface,    Sa,    length mm
            ('IFC',    'EEA3104',  'NC (PNP)',   '5.7', '50'),
            ('IFC',    'EEA4020',  'NO (PNP)',   '5.7', '50'),
            ('IG/IGC', 'EEA2411',  'NO or NC',   '6.5', '70'),
            ('IG/IGC', 'EEA3320',  'NC (PNP)',   '6.5', '46'),
            ('IG/IGC', 'EEA2813',  'NO (PNP)',   '6.5', '46'),
            ('XS1N',   'EEA12214', 'NO and NC',  '4',   '51'),
        ]

        _ind_cat = {
            'IFC':    self.cats['ifc'],
            'IG/IGC': self.cats['ig-igc'],
            'XS1N':   self.cats['xs1n'],
        }
        _ind_manufacturer = {
            'IFC':    'IFM',
            'IG/IGC': 'IFM',
            'XS1N':   'Telemecanique Sensors',
        }

        for sensor_type, part_number, interface, sa, length in inductive_data:
            category = _ind_cat[sensor_type]
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': f'{sensor_type} Inductive Sensor',
                    'category': category,
                    'description': '',
                    'manufacturer': _ind_manufacturer[sensor_type],
                    'interface': interface,
                    'resolution': f'{sa}mm',
                    'connector_type': 'M12 Plug',
                    'housing_dimensions': f'M18 × L = {length}mm',
                    'housing_material': _housing_material[sensor_type],
                    'voltage': '10–30 V DC',
                    'protection_degree': 'IP67',
                },
            )
            comp.specifications.all().delete()
            specs = _ind_overview[sensor_type] + [
                ('Sensing Distance (Sa)', sa, 'mm'),
                ('Sensor Length', length, 'mm'),
            ]
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – {sensor_type} Inductive Sensor [Cylindrical] {interface}')

        # ── Rectangular Design sensors ────────────────────────────────
        _rect_overview = {
            'XS7': [
                ('Sensor Type', 'XS7 Inductive sensor system', ''),
                ('Housing', '26×26×13mm (L×W×H), PBT, flush mountable', ''),
                ('Detection', 'Fe-Metal', ''),
                ('Sensing Distance (Sa)', '8.1', 'mm'),
            ],
            'IL': [
                ('Sensor Type', 'IL Inductive sensor system', ''),
                ('Housing', '44×8×8mm (L×W×H), brass white bronze coated, flush mountable', ''),
                ('Detection', 'Fe-Metal', ''),
                ('Sensing Distance (Sa)', '1.62', 'mm'),
            ],
        }
        _rect_housing = {
            'XS7': 'PBT',
            'IL':  'Brass (white bronze coated)',
        }
        _rect_sa   = {'XS7': '8.1mm',          'IL': '1.62mm'}
        _rect_dims = {'XS7': '26×26×13mm (L×W×H)', 'IL': '44×8×8mm (L×W×H)'}
        # sensor_type, part_number, interface, cable/connection string
        rect_data = [
            ('XS7', 'EEA10020', 'NC (PNP)', '4m, open end'),
            ('XS7', 'EEA10193', 'NO (PNP)', '3m, open end'),
            ('XS7', 'EEA11573', 'NC (PNP)', '0.2m, M12 Plug'),
            ('XS7', 'EEA11513', 'NO (PNP)', '0.2m, M12 Plug'),
            ('IL',  'EEA6379',  'NO (PNP)', '2m, open end'),
        ]

        _rect_manufacturer = {
            'XS7': 'Telemecanique Sensors',
            'IL':  'IFM',
        }

        for sensor_type, part_number, interface, connection in rect_data:
            cable_length, connector_type = _parse_connection(connection)
            category = self.cats[sensor_type.lower()]
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': f'{sensor_type} Inductive Sensor',
                    'category': category,
                    'description': '',
                    'manufacturer': _rect_manufacturer[sensor_type],
                    'interface': interface,
                    'resolution': _rect_sa[sensor_type],
                    'cable_length': cable_length,
                    'connector_type': connector_type,
                    'housing_dimensions': _rect_dims[sensor_type],
                    'housing_material': _rect_housing[sensor_type],
                    'voltage': '10–30 V DC',
                    'protection_degree': 'IP67',
                },
            )
            comp.specifications.all().delete()
            specs = _rect_overview[sensor_type] + [('Connection', connection, '')]
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – {sensor_type} Inductive Sensor [Rectangular] {interface}')

        # ── Pressure-Resistant Design sensors ────────────────────────
        _pr_base_specs = [
            ('Sensor Type', 'Inductive sensor system', ''),
            ('Housing', 'M12 × 1 / L = 64mm, flush mountable', ''),
            ('Pressure Resistance', '500', 'bar'),
            ('Detection', 'Fe-Metal', ''),
            ('Sensing Distance (Sa)', '2.0', 'mm'),
        ]
        # sensor_type, part_number, cable_length, additional_info
        pressure_resistant_data = [
            ('KJD', 'EEA20037', '0.19m', 'with fixed stop'),
            ('KJD', 'EEA20038', '0.19m', 'without fixed stop'),
            ('BHS', 'EEA6089',  '0.2m',  'with fixed stop'),
            ('BHS', 'EEA11606', '0.2m',  'without fixed stop'),
        ]

        _pr_manufacturer = {
            'KJD': 'Pulsotronic',
            'BHS': 'BALLUFF',
        }

        for sensor_type, part_number, cable_length, additional_info in pressure_resistant_data:
            category = self.cats[sensor_type.lower()]
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': f'{sensor_type} Inductive Sensor – Pressure-Resistant',
                    'category': category,
                    'description': '',
                    'manufacturer': _pr_manufacturer[sensor_type],
                    'interface': 'NO (PNP)',
                    'resolution': '2.0mm',
                    'connector_type': 'M12 Plug',
                    'cable_length': cable_length,
                    'housing_dimensions': 'M12 × 1 / L = 64mm',
                    'housing_material': 'Steel',
                    'voltage': '10–30 V DC',
                    'protection_degree': 'IP67',
                },
            )
            comp.specifications.all().delete()
            specs = _pr_base_specs + [
                ('Sensor Series', sensor_type, ''),
                ('Additional Info', additional_info, ''),
            ]
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – {sensor_type} Pressure-Resistant [{additional_info}]')

        # ── Ultrasonic sensors (UB1000) ───────────────────────────────
        comp, created = Component.objects.update_or_create(
            part_number='EEA6396',
            defaults={
                'name': 'Ultrasonic Sensor – UB1000',
                'category': self.cats['ub1000'],
                'description': '',
                'manufacturer': 'Pepperl+Fuchs',
                'interface': 'Switching (PNP)',
                'max_range': '70–1000mm',
                'voltage': '10–30 V DC',
                'connector_type': 'M12 Plug',
                'housing_dimensions': 'M18 × 1 / L = 85mm',
                'housing_material': 'Nickel-plated brass',
                'protection_degree': 'IP67',
            },
        )
        comp.specifications.all().delete()
        for order, (key, value, unit) in enumerate([
            ('Sensor Type', 'UB1000 Ultrasonic sensor system', ''),
            ('Principle', 'Runtime measurement of high-frequency sound pulses', ''),
            ('Housing', 'M18 × 1 / L = 85mm, robust nickel-plated brass', ''),
            ('Application', 'Object detection', ''),
            ('Detection Range', '70–1000', 'mm'),
            ('Supply Voltage', '10...30', 'V DC'),
        ]):
            Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
        action = 'Created' if created else 'Updated'
        self.stdout.write(f'  {action}: EEA6396 – Ultrasonic Sensor UB1000')

        # ── Single Turn Rotary Encoders (TWK) ─────────────────────────
        _tbn25_overview = [
            ('Sensor Type', 'Magnetic sensor system', ''),
            ('Flange Diameter', '25', 'mm'),
            ('Housing', 'Stainless steel, Palfinger-specific', ''),
            ('Application', 'Boom angle measurement', ''),
            ('SIL', 'Available', ''),
        ]
        _tbn58_overview = [
            ('Sensor Type', 'Magnetic sensor system', ''),
            ('Flange Diameter', '58', 'mm'),
            ('Housing', 'Aluminium, synchro flange', ''),
            ('Application', 'Slewing angle measurement', ''),
            ('SIL', 'Available', ''),
        ]
        # (cat_key, part_number, interface, resolution, cable_length, connector_type, node_address, v_signal)
        single_turn_data = [
            # TBN25
            ('tbn25', 'EEA11087',  'CO-Safety', '12 Bit/360°', '5m',   'Open end', '',     False),
            ('tbn25', 'EEA14709',  'CO-Safety', '14 Bit/360°', '1.1m', 'M12 Plug', '0x05', True),
            ('tbn25', 'YE81753',   'CO-Safety', '14 Bit/360°', '1.1m', 'M12 Plug', '0x09', True),
            ('tbn25', 'EEA9819A',  '4...20mA',  '12 Bit/360°', '5m',   'Open end', '',     False),
            # TBN58
            ('tbn58', 'EEA12097B', 'CO-Safety', '12 Bit/360°', '1.5m', 'M12 Plug', '0x11', False),
            ('tbn58', 'EEA11086A', 'CO-Safety', '12 Bit/360°', '5m',   'Open end', '',     False),
            ('tbn58', 'EEA11086',  'CO-Safety', '12 Bit/360°', '4m',   'Open end', '',     False),
            ('tbn58', 'EEA14710',  'CO-Safety', '14 Bit/360°', '1.5m', 'M12 Plug', '0x05', True),
            ('tbn58', 'EEA18563',  'CO-Safety', '14 Bit/360°', '1.5m', 'M12 Plug', '0x11', False),
        ]
        _st_overview = {'tbn25': _tbn25_overview, 'tbn58': _tbn58_overview}
        _st_housing = {'tbn25': 'Stainless Steel', 'tbn58': 'Aluminium'}

        for cat_key, part_number, interface, resolution, cable_length, connector_type, node_address, v_signal in single_turn_data:
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': f'Rotary Encoder – Single Turn',
                    'category': self.cats[cat_key],
                    'description': '',
                    'manufacturer': 'TWK',
                    'interface': interface,
                    'resolution': resolution,
                    'cable_length': cable_length,
                    'connector_type': connector_type,
                    'node_address': node_address,
                    'voltage': '10–30 V DC',
                    'protection_degree': 'IP67',
                    'housing_material': _st_housing[cat_key],
                },
            )
            comp.specifications.all().delete()
            specs = list(_st_overview[cat_key])
            if v_signal:
                specs.append(('Output', 'CO-Safety + velocity signal', ''))
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – {cat_key.upper()} Single Turn {interface}')

        # ── Multi Turn Rotary Encoders (FSG) ──────────────────────────
        _mhii_overview = [
            ('Sensor Type', 'Magnetic sensor system', ''),
            ('Gearbox', 'Backlash-free', ''),
            ('Flange Diameter', '58', 'mm'),
            ('Housing', 'Anodized aluminium, synchro flange', ''),
            ('Application', 'Extension and rope length measurement', ''),
            ('SIL', 'Available', ''),
        ]
        # (part_number, cable_length, connector_type, node_address, gear_ratio)
        multi_turn_data = [
            ('YE81715',  '0.2m', 'M12 Plug', '0x0B', '32:1'),
            ('EEA16790', '0.5m', 'M12 Plug', '0x21', '64:1'),
        ]
        for part_number, cable_length, connector_type, node_address, gear_ratio in multi_turn_data:
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': 'Rotary Encoder – Multi Turn',
                    'category': self.cats['mh-ii-gs60'],
                    'description': '',
                    'manufacturer': 'FSG',
                    'interface': 'CO-Safety',
                    'resolution': '14 Bit/360°',
                    'cable_length': cable_length,
                    'connector_type': connector_type,
                    'node_address': node_address,
                    'voltage': '10–30 V DC',
                    'protection_degree': 'IP67',
                    'housing_material': 'Aluminium',
                },
            )
            comp.specifications.all().delete()
            specs = list(_mhii_overview) + [('Gear Ratio', gear_ratio, '')]
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – MH-II-GS60 Multi Turn {gear_ratio}')

        # ── Inclination Encoder (GS66) ────────────────────────────────
        _gs66_overview = [
            ('Sensor Type', 'MEMS based system with Gyro sensor', ''),
            ('Housing Dimensions', '□ 66mm', ''),
            ('Housing', 'Robust anodized aluminium', ''),
            ('Application', 'Vehicle and platform angle measurement', ''),
            ('Measurement Axes', 'x/y', ''),
            ('SIL', 'Available', ''),
        ]
        # (part_number, cable_length, connector_type, node_address)
        inclination_data = [
            ('EEA14957', '0.2m', 'M12 Plug', '0x31'),
            ('EEA13147', '4m',   'Open end', ''),
            ('EEA13148', '10m',  'Open end', ''),
        ]
        for part_number, cable_length, connector_type, node_address in inclination_data:
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': 'Inclination Encoder – GS66',
                    'category': self.cats['gs66'],
                    'description': '',
                    'manufacturer': 'FSG',
                    'interface': 'CO-Safety',
                    'resolution': '0.01°',
                    'cable_length': cable_length,
                    'connector_type': connector_type,
                    'node_address': node_address,
                    'max_range': '±15°',
                    'voltage': '10–30 V DC',
                    'protection_degree': 'IP67',
                    'housing_material': 'Aluminium',
                },
            )
            comp.specifications.all().delete()
            for order, (key, value, unit) in enumerate(_gs66_overview):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – Inclination Encoder GS66')

        # ── Tilt Switch (Hg-free) ─────────────────────────────────────
        # (part_number, additional_info, housing_dims, housing_mat)
        hg_free_data = [
            ('EEA15297', 'Without mounting plate', '63.5 × 45 × 33.5mm (L×W×H)', 'Aluminium'),
            ('EEA15298', 'With mounting plate',    '63.5 × 45 × 33.5mm (L×W×H)', 'Aluminium'),
            ('EEA12409', 'With mounting plate',    '50 × 50 × 24mm (L×W×H)',      'Polyamid'),
        ]
        for part_number, additional_info, housing_dims, housing_mat in hg_free_data:
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': 'Tilt Switch – Hg-free',
                    'category': self.cats['hg-free'],
                    'description': '',
                    'manufacturer': 'HERMETIKO Bauteile GmbH',
                    'interface': 'NO "PNP"',
                    'max_range': '0° to +180°',
                    'connector_type': 'M12 Plug',
                    'housing_dimensions': housing_dims,
                    'housing_material': housing_mat,
                    'voltage': '10–30 V DC',
                    'protection_degree': 'IP67',
                },
            )
            comp.specifications.all().delete()
            specs = [
                ('Sensor Type', 'Fluid based sensor system', ''),
                ('Housing Dimensions', housing_dims, ''),
                ('Housing', f'Robust {housing_mat.lower()} housing', ''),
                ('Mounting', additional_info, ''),
                ('Application', 'Detection of angles of inclination', ''),
            ]
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – Tilt Switch Hg-free [{additional_info}]')

        # ── Tilt Switch (QG40N) ───────────────────────────────────────
        _qg40n_overview = [
            ('Sensor Type', 'MEMS-Technology tilt switch', ''),
            ('Housing Dimensions', '50×40×25mm (L×W×H)', ''),
            ('Housing', 'Robust arnite', ''),
            ('Mounting', 'Mounting plate', ''),
            ('Application', 'Detection of angles of inclination', ''),
            ('SIL', 'Available', ''),
        ]
        # (part_number, max_range)
        qg40n_data = [
            ('EEA14003', '0 to +230°, -50 to +235°'),
            ('EEA16042', '-60 to +245°, -7 to +7°'),
        ]
        for part_number, max_range in qg40n_data:
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': 'Tilt Switch – QG40N',
                    'category': self.cats['qg40n'],
                    'description': '',
                    'manufacturer': 'DIS sensors',
                    'interface': '2x NO "PNP"',
                    'max_range': max_range,
                    'connector_type': 'M12 Plug',
                    'housing_dimensions': '50×40×25mm (L×W×H)',
                    'housing_material': 'Arnite',
                    'voltage': '10–30 V DC',
                    'protection_degree': 'IP67',
                },
            )
            comp.specifications.all().delete()
            for order, (key, value, unit) in enumerate(_qg40n_overview):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – Tilt Switch QG40N [{max_range}]')

        # ── Pressure Transmitters – HPT1746 (HYDAC) ──────────────────
        _hpt1746_overview = [
            ('Sensor Type', 'Metal thin-film sensor', ''),
            ('Mechanical Connection', 'G1/4 A', ''),
            ('Housing', 'Robust stainless-steel', ''),
            ('Application', 'Boom and stabilizer pressure measurement', ''),
            ('SIL', 'Available', ''),
        ]
        for part_number, max_range in [
            ('EEA18777', '0...250bar'),
            ('EEA18778', '0...400bar'),
            ('EEA18779', '0...600bar'),
        ]:
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': 'Pressure Transmitter – HPT1746',
                    'category': self.cats['hpt1746'],
                    'description': '',
                    'manufacturer': 'Hydac',
                    'interface': '4...20mA & 20...4mA',
                    'max_range': max_range,
                    'connector_type': 'M12 Plug',
                    'housing_material': 'Stainless Steel',
                    'voltage': '10–30 V DC',
                    'protection_degree': 'IP67',
                },
            )
            comp.specifications.all().delete()
            for order, (key, value, unit) in enumerate(_hpt1746_overview):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – HPT1746 [{max_range}]')

        # ── Pressure Transmitters – HDA4746 (HYDAC) ──────────────────
        _hda4746_overview = [
            ('Sensor Type', 'Metal thin-film sensor', ''),
            ('Mechanical Connection', 'G1/4 A', ''),
            ('Housing', 'Robust stainless-steel', ''),
            ('Application', 'Boom and stabilizer pressure measurement', ''),
            ('SIL', 'Available', ''),
        ]
        for part_number, max_range, pressure_ratings in [
            ('EEA5762',     '0...600bar', '600/1000bar'),
            ('EEA13547',    '0...600bar', '600/600bar'),
            ('B-W730-09-00', '0...250bar', '250/250bar'),
        ]:
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': 'Pressure Transmitter – HDA4746',
                    'category': self.cats['hda4746'],
                    'description': '',
                    'manufacturer': 'Hydac',
                    'interface': '2 x 4...20mA',
                    'max_range': max_range,
                    'connector_type': 'M12 Plug',
                    'housing_material': 'Stainless Steel',
                    'voltage': '10–30 V DC',
                    'protection_degree': 'IP67',
                },
            )
            comp.specifications.all().delete()
            specs = list(_hda4746_overview) + [('Pressure Ratings', pressure_ratings, '')]
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – HDA4746 [{pressure_ratings}]')

        # ── Pressure Transmitters – MHS-1 (WIKA) ─────────────────────
        _mhs1_overview = [
            ('Sensor Type', 'Metal thin-film sensor', ''),
            ('Mechanical Connection', 'G1/4 A', ''),
            ('Housing', 'Robust stainless-steel', ''),
            ('Application', 'Boom and stabilizer pressure measurement', ''),
            ('SIL', 'Available', ''),
        ]
        comp, created = Component.objects.update_or_create(
            part_number='EEA5763',
            defaults={
                'name': 'Pressure Transmitter – MHS-1',
                'category': self.cats['mhs-1'],
                'description': '',
                'manufacturer': 'WIKA',
                'interface': '2 x 4...20mA',
                'max_range': '0...600bar',
                'connector_type': 'M12 Plug',
                'housing_material': 'Stainless Steel',
                'voltage': '10–30 V DC',
                'protection_degree': 'IP67',
            },
        )
        comp.specifications.all().delete()
        specs = list(_mhs1_overview) + [('Pressure Ratings', '600/1000bar', '')]
        for order, (key, value, unit) in enumerate(specs):
            Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
        action = 'Created' if created else 'Updated'
        self.stdout.write(f'  {action}: EEA5763 – MHS-1')

        # ── Pressure Transmitters – MH-2 (WIKA) ──────────────────────
        _mh2_overview = [
            ('Sensor Type', 'Metal thin-film sensor', ''),
            ('Mechanical Connection', 'G1/4 A', ''),
            ('Housing', 'Fiberglass reinforced plastic', ''),
            ('Application', 'Boom pressure measurement', ''),
            ('Notes', 'Attractive price-performance ratio', ''),
        ]
        for part_number, max_range in [
            ('EEA4165',  '0...600bar'),
            ('YE63041',  '0...400bar'),
            ('MW013205', '0...250bar'),
        ]:
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': 'Pressure Transmitter – MH-2',
                    'category': self.cats['mh-2'],
                    'description': '',
                    'manufacturer': 'WIKA',
                    'interface': '4...20mA',
                    'max_range': max_range,
                    'connector_type': 'M12 Plug',
                    'housing_material': 'Fiberglass reinforced plastic',
                    'voltage': '10–30 V DC',
                    'protection_degree': 'IP67',
                },
            )
            comp.specifications.all().delete()
            specs = list(_mh2_overview) + [('Connection Type', '2-wire', '')]
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – MH-2 [{max_range}]')

        # ── Acoustical Devices – GREWUS ───────────────────────────────
        # column mapping: voltage=voltage, resolution=SPL, cable_length+connector_type=connection,
        # max_range=additional info
        grewus_data = [
            # (cat_key, part_number, voltage, spl, cable_length, connector_type, additional_info, specs)
            ('hu-ct', 'EEA6193', '10...100V DC', '90dB', '2m', 'Open end', '', [
                ('Tone Type', 'Continuous', ''),
                ('Tone Frequency', '2000 to 3000', 'Hz'),
                ('Housing Dimensions', 'Ø = 63mm, H = 38mm', ''),
                ('Housing Material', 'ABS', ''),
                ('Mounting', 'With bracket', ''),
                ('Application', 'Maximum load warning', ''),
            ]),
            ('hu-ct', 'EEA11459', '10...100V DC', '90dB', '4m', 'Open end', '', [
                ('Tone Type', 'Continuous', ''),
                ('Tone Frequency', '2000 to 3000', 'Hz'),
                ('Housing Dimensions', 'Ø = 63mm, H = 38mm', ''),
                ('Housing Material', 'ABS', ''),
                ('Mounting', 'With bracket', ''),
                ('Application', 'Maximum load warning', ''),
            ]),
            ('bus-ct', 'EEA6194', '9...30V DC', '98...106dB', '1.2m', 'Open end', 'H6-Horn', [
                ('Tone Type', 'Continuous', ''),
                ('Tone Frequency', '1200 to 1600', 'Hz'),
                ('Housing Dimensions', '98 × 36 × 73mm (L×W×H)', ''),
                ('Housing Material', 'PA66 + 15% GF', ''),
                ('Mounting', 'With housing', ''),
                ('Application', 'Additional warning', ''),
            ]),
            ('hu-at', 'EEA6192', '10...100V DC', '90dB', '2m', 'Open end', '', [
                ('Tone Type', 'Pulse', ''),
                ('Tone Frequency', '2600 to 3000', 'Hz'),
                ('Housing Dimensions', 'Ø = 63mm, H = 38mm', ''),
                ('Housing Material', 'ABS', ''),
                ('Mounting', 'With bracket', ''),
            ]),
            ('hu-at', 'EEA11541', '9...35V DC', '90dB', '1m', 'Open end',
             '60 ON/OFF cycles/min or constant', [
                ('Tone Type', 'Pulse and constant', ''),
                ('Tone Frequency', '2300 to 3300', 'Hz'),
                ('Housing Dimensions', 'Ø = 63mm, H = 38mm', ''),
                ('Housing Material', 'PA66 + 15% GF', ''),
                ('Mounting', 'With bracket', ''),
            ]),
            ('bus-at', 'EEA18599', '10...32V DC', '85dB', '1m', 'Open end', 'White Noise', [
                ('Tone Type', 'Pulse', ''),
                ('Tone Frequency', 'White Noise', ''),
                ('Housing Dimensions', '98 × 43 × 73mm (L×W×H)', ''),
                ('Housing Material', 'PA66 + 15% GF', ''),
                ('Mounting', 'With bracket', ''),
            ]),
        ]
        _cat_name = {
            'hu-ct': 'Continuous Tone – HU',
            'bus-ct': 'Continuous Tone – BUS',
            'hu-at': 'Alternating Tone – HU',
            'bus-at': 'Alternating Tone – BUS',
        }
        for cat_key, part_number, voltage, spl, cable_length, connector_type, additional_info, specs in grewus_data:
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': f'Acoustic Device – {_cat_name[cat_key]}',
                    'category': self.cats[cat_key],
                    'description': '',
                    'manufacturer': 'GREWUS',
                    'voltage': voltage,
                    'resolution': spl,
                    'cable_length': cable_length,
                    'connector_type': connector_type,
                    'max_range': additional_info,
                    'protection_degree': 'IP54',
                },
            )
            comp.specifications.all().delete()
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – {_cat_name[cat_key]} [{voltage}, {spl}]')

        # ── Working Lights – NORDIC LIGHTS ───────────────────────────────
        # resolution = lumen value (used as "Lumen" column in category table)
        # max_range  = additional info codes from catalogue legend
        _nl_base_specs = [
            ('Light Source', 'LED', ''),
            ('Housing', 'Robust aluminium', ''),
            ('Colour Temperature', '5000', 'K'),
        ]
        nordic_lights_data = [
            # (cat_key, part_number, lumen, power_w, connector, additional_info, extra_specs)
            ('go410', 'EEA15761', '1200', '18', 'DT-2 (2-pin)', '(6), (7)', []),
            ('go410', 'EEA18613', '1200', '18', 'DT-2 (2-pin)', '(6), (8)', []),
            ('go420', 'EEA15835', '2000', '29', 'DT-2 (2-pin)', '(1), (8)', []),
            ('go420', 'EEA14958', '2000', '29', 'DT-2 (2-pin)', '(1), (7)', []),
            ('go430', 'EEA19970', '3000', '44', 'DT-2 (2-pin)', '(1), (7)', []),
            ('n4402', 'EEA11854', '4200', '',   'DT-2 (2-pin)', '(4), (7)', []),
            ('n4402', 'EEA17513', '4200', '',   'DT-2 (2-pin)', '(3), (7)', []),
            ('pro330', 'YE80410', '3000', '28', 'DT-1 (2-pin)', '(2), (7)', [('Lens', 'Glass', '')]),
        ]
        _nl_type_name = {
            'go410': 'GO410', 'go420': 'GO420', 'go430': 'GO430',
            'n4402': 'N4402', 'pro330': 'PRO330',
        }
        for cat_key, part_number, lumen, power_w, connector, additional_info, extra_specs in nordic_lights_data:
            defaults = {
                'name': f'Working Light – {_nl_type_name[cat_key]}',
                'category': self.cats[cat_key],
                'description': '',
                'manufacturer': 'NORDIC LIGHTS',
                'voltage': '9...32V DC',
                'resolution': lumen,
                'interface': '',
                'connector_type': connector,
                'max_range': additional_info,
                'housing_material': 'Aluminium',
                'protection_degree': 'IP67',
                'temperature_range': '-40 °C to +85 °C',
            }
            if power_w:
                defaults['power'] = f'{power_w}W'
            comp, created = Component.objects.update_or_create(
                part_number=part_number, defaults=defaults)
            comp.specifications.all().delete()
            specs = list(_nl_base_specs)
            if power_w:
                specs.append(('Power Consumption', power_w, 'W'))
            specs.append(('Lumen', lumen, 'lm'))
            specs.append(('Additional Info', additional_info, ''))
            specs.extend(extra_specs)
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – Working Light {_nl_type_name[cat_key]} [{lumen} lm]')

        # ── Optical Devices – AUER Signal (Strobe / Steady) ──────────────
        _auer_pdh_overview = [
            ('Sensor Type', 'PDH LED strobe light', ''),
            ('Design', 'High Design', ''),
            ('Housing Dimensions', 'Ø75mm × H101mm', ''),
            ('Housing Material', 'Polycarbonate', ''),
            ('Light Source', 'White LEDs', ''),
            ('Flash Frequency', '1', 'Hz'),
            ('Application', 'Crane warning and status indication', ''),
        ]
        pdh_data = [
            ('EEA15937', 'Green'),
            ('EEA17496', 'Blue'),
            ('EEA17497', 'Orange'),
            ('EEA17498', 'White'),
            ('EEA17499', 'Red'),
        ]
        for part_number, color in pdh_data:
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': 'Strobe Light – PDH',
                    'category': self.cats['pdh'],
                    'description': '',
                    'manufacturer': 'AUER Signal',
                    'interface': color,
                    'voltage': '9...36V DC',
                    'connector_type': 'M12 Plug',
                    'housing_dimensions': 'Ø75mm × H101mm',
                    'housing_material': 'Polycarbonate',
                    'protection_degree': 'IP65',
                },
            )
            comp.specifications.all().delete()
            for order, (key, value, unit) in enumerate(_auer_pdh_overview):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – Strobe PDH [{color}]')

        _auer_pdl_overview = [
            ('Sensor Type', 'PDL LED strobe light', ''),
            ('Design', 'Low Design', ''),
            ('Housing Dimensions', 'Ø75mm × H55mm', ''),
            ('Housing Material', 'Polycarbonate', ''),
            ('Light Source', 'White LEDs', ''),
            ('Flash Frequency', '1', 'Hz'),
            ('Application', 'Crane warning and status indication', ''),
        ]
        comp, created = Component.objects.update_or_create(
            part_number='EEA5443',
            defaults={
                'name': 'Strobe Light – PDL',
                'category': self.cats['pdl'],
                'description': '',
                'manufacturer': 'AUER Signal',
                'interface': 'Orange',
                'voltage': '9...35V DC',
                'cable_length': '2.65m',
                'connector_type': 'Open end',
                'housing_dimensions': 'Ø75mm × H55mm',
                'housing_material': 'Polycarbonate',
                'protection_degree': 'IP65',
            },
        )
        comp.specifications.all().delete()
        for order, (key, value, unit) in enumerate(_auer_pdl_overview):
            Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
        action = 'Created' if created else 'Updated'
        self.stdout.write(f'  {action}: EEA5443 – Strobe PDL [Orange]')

        _auer_steady_overview = [
            ('Sensor Type', 'LED steady light', ''),
            ('Design', 'Low Design', ''),
            ('Housing Dimensions', 'Ø75mm × H55mm', ''),
            ('Housing Material', 'Polycarbonate', ''),
            ('Light Source', 'High-brightness LEDs', ''),
            ('Application', 'Crane status indication', ''),
        ]
        comp, created = Component.objects.update_or_create(
            part_number='EEA17039',
            defaults={
                'name': 'Steady Light',
                'category': self.cats['steady-light'],
                'description': '',
                'manufacturer': 'AUER Signal',
                'interface': 'Orange',
                'voltage': '20...30V DC',
                'cable_length': '0.15m',
                'connector_type': 'M12 Plug',
                'housing_dimensions': 'Ø75mm × H55mm',
                'housing_material': 'Polycarbonate',
                'protection_degree': 'IP65',
            },
        )
        comp.specifications.all().delete()
        for order, (key, value, unit) in enumerate(_auer_steady_overview):
            Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
        action = 'Created' if created else 'Updated'
        self.stdout.write(f'  {action}: EEA17039 – Steady Light [Orange]')

        # ── Optical Devices – BANNER Engineering (TL50 Tower Light) ──────
        _tl50_overview = [
            ('Sensor Type', 'LED Tower Light', ''),
            ('Application', 'Crane status indication', ''),
            ('Light Source', 'LED', ''),
            ('Light Segment Material', 'Polycarbonate', ''),
            ('Number of Segments', '3', ''),
            ('Flash Frequency', '1', 'Hz'),
        ]
        tl50_data = [
            ('EEA12875', 'Red, Yellow and Green', 'Ø45mm × 97.8mm', '12–30 V DC'),
            ('EEA14941', 'Red, Yellow and Green', 'Ø45mm × 97.8mm', '12–30 V DC'),
        ]
        for part_number, colors, dims, voltage in tl50_data:
            comp, created = Component.objects.update_or_create(
                part_number=part_number,
                defaults={
                    'name': 'Tower Light – TL50',
                    'category': self.cats['tl50'],
                    'description': '',
                    'manufacturer': 'BANNER Engineering',
                    'interface': colors,
                    'voltage': voltage,
                    'connector_type': 'M12 Plug',
                    'housing_material': 'ABS',
                    'housing_dimensions': dims,
                    'protection_degree': 'IP67',
                    'temperature_range': '-25 °C to +70 °C',
                },
            )
            comp.specifications.all().delete()
            for order, (key, value, unit) in enumerate(_tl50_overview):
                Specification.objects.create(component=comp, key=key, value=value, unit=unit, order=order)
            action = 'Created' if created else 'Updated'
            self.stdout.write(f'  {action}: {part_number} – TL50 Tower Light [{colors}]')

        other_components = [
            {
                'part_number': 'EEA12876',
                'name': 'Buzzer',
                'category': self.cats['acoustical'],
                'description': '',
                'voltage': '12–24 V DC',
                'connector_type': 'Flying leads',
                'housing_material': 'ABS',
                'housing_dimensions': 'Ø35 × 25 mm',
                'protection_degree': 'IP55',
                'temperature_range': '-20 °C to +60 °C',
                'specifications': [
                    ('Sensor Type', 'Piezoelectric buzzer', ''),
                    ('Application', 'Alarm and warning signals on crane control panels', ''),
                    ('Sound pressure level', '85', 'dB(A) at 1m'),
                    ('Frequency', '2300', 'Hz'),
                    ('Current consumption', '< 30', 'mA'),
                ],
            },
            {
                'part_number': 'EEA12877',
                'name': 'Signal Lamp',
                'category': self.cats['optical'],
                'description': '',
                'voltage': '12–30 V DC',
                'connector_type': 'Screw terminals',
                'housing_material': 'Polycarbonate',
                'housing_dimensions': 'Ø22 × 45 mm',
                'colors': 'Red, Green, Yellow, Blue, White',
                'protection_degree': 'IP67',
                'temperature_range': '-25 °C to +70 °C',
                'specifications': [
                    ('Sensor Type', 'LED signal lamp (panel-mount)', ''),
                    ('Application', 'Crane status and warning indication', ''),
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

