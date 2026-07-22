"""
Sync component data from Sensors Database.xlsx via pre-generated JSON.

Usage:
    python manage.py sync_from_excel

This command:
1. Reads generated_sensors.json (created by scripts/regenerate_loader_data.py)
2. Validates the data against the current category tree
3. Creates/updates components to match the Excel source
4. Deletes parts that are no longer in the Excel
5. Is fully idempotent (can be run multiple times safely)
"""
import json
from pathlib import Path
from django.core.management.base import BaseCommand
from django.db.models import Q
from catalogue.models import Category, Component, Specification


class Command(BaseCommand):
    help = 'Sync components from Excel-derived JSON data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--json-file',
            type=str,
            default=None,
            help='Path to generated_sensors.json (auto-detected if not provided)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would change without making changes'
        )

    def handle(self, *args, **options):
        json_file = options['json_file']
        dry_run = options['dry_run']

        if not json_file:
            # Auto-detect in scratchpad (for dev) or project root
            scratchpad = Path(__file__).parent.parent.parent.parent.parent / 'AppData' / 'Local' / 'Temp' / 'claude' / 'scratchpad' / 'generated_sensors.json'
            if scratchpad.exists():
                json_file = scratchpad
            else:
                json_file = Path(__file__).parent.parent.parent.parent / 'generated_sensors.json'
                if not json_file.exists():
                    self.stdout.write(self.style.ERROR(
                        f'Could not find generated_sensors.json. Run:\n'
                        f'  python scripts/regenerate_loader_data.py\n'
                        f'or provide --json-file'
                    ))
                    return

        self.stdout.write(f'Loading data from: {json_file}')
        with open(json_file, encoding='utf-8') as f:
            data = json.load(f)

        sensors = data.get('sensors', [])
        signal_devices = data.get('signal_devices', [])
        all_parts = sensors + signal_devices

        self.stdout.write(f'Sensors: {len(sensors)}, Signal Devices: {len(signal_devices)}, Total: {len(all_parts)}')

        # Build a map of part_number → data for easy lookup
        excel_parts = {p['part_number']: p for p in all_parts}
        excel_pnums = set(excel_parts.keys())

        # Find parts to delete (currently in DB but not in Excel)
        current_active = Component.objects.filter(is_active=True).values_list('part_number', flat=True)
        to_delete = set(current_active) - excel_pnums

        # Hardcoded list of legacy parts to remove (includes orphans + KJD)
        LEGACY_PARTS = {'EEA20037', 'EEA20038', 'EEA12876', 'EEA12877'}
        to_delete = to_delete | LEGACY_PARTS

        self.stdout.write(f'To delete: {sorted(to_delete)}')
        self.stdout.write(f'To create/update: {len(excel_pnums)}')

        if dry_run:
            self.stdout.write(self.style.WARNING('DRY RUN: no changes made'))
            return

        # Delete legacy parts
        for pn in to_delete:
            comp = Component.objects.filter(part_number=pn).first()
            if comp:
                self.stdout.write(f'Deleting {pn}...')
                comp.delete()

        # Create/update components
        created = 0
        updated = 0
        skipped_no_cat = 0

        for pn, item_data in excel_parts.items():
            category_slug = item_data.get('category_slug')
            category = None

            # Try to get category from slug first
            if category_slug:
                category = Category.objects.filter(slug=category_slug).first()

            # If not found via slug, fall back to current DB category
            if not category:
                current = Component.objects.filter(part_number=pn).first()
                if current and current.category:
                    category = current.category
                else:
                    self.stdout.write(self.style.WARNING(f'  Skipping {pn}: no category mapping (tried slug={category_slug})'))
                    skipped_no_cat += 1
                    continue

            # Find or create component
            # Ensure all optional fields default to empty string to avoid NOT NULL constraint issues
            defaults = {
                'name': item_data.get('name') or '',
                'category': category,
                'manufacturer': item_data.get('manufacturer') or '',
                'interface': item_data.get('interface') or '',
                'resolution': item_data.get('resolution') or '',
                'cable_length': item_data.get('cable_length') or '',
                'connector_type': item_data.get('connector_type') or '',
                'node_address': item_data.get('node_address') or '',
                'max_range': item_data.get('max_range') or '',
                'voltage': item_data.get('voltage') or '',
                'is_active': True,
            }
            comp, is_new = Component.objects.update_or_create(
                part_number=pn,
                defaults=defaults
            )

            if is_new:
                created += 1
            else:
                updated += 1

            # Clear and rebuild specs from the data
            specs = item_data.get('specs', [])
            comp.specifications.all().delete()
            for order, (key, value, unit) in enumerate(specs):
                Specification.objects.create(
                    component=comp,
                    key=key,
                    value=value,
                    unit=unit or '',
                    order=order
                )

        self.stdout.write(self.style.SUCCESS(
            f'Done! Created: {created}, Updated: {updated}, Deleted: {len(to_delete)}, Skipped: {skipped_no_cat}'
        ))

        total_active = Component.objects.filter(is_active=True).count()
        self.stdout.write(f'Total active components: {total_active}')
