"""
Sync electrical components from generated_electrical.json into the database.

Usage:
    python manage.py sync_electrical_from_excel [--json-file path] [--dry-run]

Reads generated_electrical.json (output from regenerate_electrical_loader_data.py),
creates/updates Category and Component rows, and rebuilds Specification/ComponentFitOption
for each component.

Collision guard: skips components with part_number already existing under a different
category root, logging an error rather than overwriting.

Scoped deletion: only deletes stale components under the electrical-components-systems
root and its descendants, never touching sensor data.
"""
import json
import re
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q

from catalogue.models import Category, Component, Specification, ComponentFitOption, ComponentAccessoryLink


class Command(BaseCommand):
    help = 'Sync electrical components from generated_electrical.json'

    def add_arguments(self, parser):
        parser.add_argument(
            '--json-file',
            type=str,
            default='generated_electrical.json',
            help='Path to generated_electrical.json (default: generated_electrical.json)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be synced without writing to database',
        )

    def handle(self, *args, **options):
        json_file = options['json_file']
        dry_run = options['dry_run']

        # Load JSON
        json_path = Path(json_file)
        if not json_path.exists():
            # Try relative to project root
            json_path = Path(__file__).parent.parent.parent.parent / json_file
        if not json_path.exists():
            raise CommandError(f"Could not find {json_file}")

        self.stdout.write(f"Loading {json_path}...")
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        categories_data = data.get('categories', [])
        components_data = data.get('components', [])

        self.stdout.write(f"Read {len(categories_data)} categories and {len(components_data)} components")

        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN: no database changes"))

        # Step 1: Upsert categories
        self.stdout.write("\nStep 1: Syncing categories...")
        category_map = {}  # slug → Category instance

        # Sort by parent dependency (roots first, then children)
        sorted_cats = sorted(categories_data, key=lambda c: (c.get('parent_slug') is not None, c.get('order', 0)))

        for cat_data in sorted_cats:
            slug = cat_data['slug']
            parent_slug = cat_data.get('parent_slug')
            parent = category_map.get(parent_slug) if parent_slug else None

            if dry_run:
                self.stdout.write(f"  Would upsert: {slug} (parent: {parent_slug})")
            else:
                cat, created = Category.objects.update_or_create(
                    slug=slug,
                    defaults={
                        'name': cat_data.get('name', slug),
                        'parent': parent,
                        'order': cat_data.get('order', 0),
                        'icon': cat_data.get('icon', ''),
                        'description': cat_data.get('description', ''),
                    }
                )
                category_map[slug] = cat
                if created:
                    self.stdout.write(f"  Created: {slug}")
                else:
                    self.stdout.write(f"  Updated: {slug}")

        # Step 2: Count existing components before sync
        sensor_root = Category.objects.filter(slug='sensors', parent__isnull=True).first()
        if sensor_root:
            sensor_count_before = Component.objects.filter(
                is_active=True,
                category__in=sensor_root.descendants_including_self() if hasattr(sensor_root, 'descendants_including_self')
                else sensor_root.children.all()
            ).count()
            self.stdout.write(f"\nSensor catalogue has {sensor_count_before} active components before sync")
        else:
            sensor_count_before = 0

        # Step 3: Get electrical root for scoped operations
        electrical_root = category_map.get('electrical-components-systems')
        if not electrical_root and not dry_run:
            electrical_root = Category.objects.filter(slug='electrical-components-systems').first()

        # Step 4: Upsert components
        self.stdout.write("\nStep 2: Syncing components...")
        created_count, updated_count, skipped_count = 0, 0, 0

        for comp_data in components_data:
            part_number = comp_data['part_number']
            category_slug = comp_data['category_slug']
            category = category_map.get(category_slug)

            if not category and not dry_run:
                category = Category.objects.filter(slug=category_slug).first()

            if not category:
                self.stdout.write(self.style.ERROR(f"  ERROR: No category found for {category_slug}"), ending='')
                skipped_count += 1
                continue

            # Collision guard
            existing = Component.objects.filter(part_number=part_number).first()
            if existing:
                existing_root = existing.category_root
                electrical_root_check = electrical_root if electrical_root else Category.objects.filter(slug='electrical-components-systems').first()
                if electrical_root_check and existing_root != electrical_root_check:
                    self.stdout.write(
                        self.style.ERROR(
                            f"  COLLISION: {part_number} already exists under '{existing_root.name}' — skipping"
                        )
                    )
                    skipped_count += 1
                    continue

            if dry_run:
                self.stdout.write(f"  Would upsert: {part_number}")
            else:
                comp, created = Component.objects.update_or_create(
                    part_number=part_number,
                    defaults={
                        'name': comp_data.get('name', ''),
                        'category': category,
                        'description': '',  # Keep intentionally empty (specs are in Specification rows)
                        'manufacturer': comp_data.get('manufacturer', ''),
                        'manufacturer_part_number': comp_data.get('manufacturer_part_number', ''),
                        'thread_size': comp_data.get('thread_size') or '',
                        'diameter_min_mm': comp_data.get('diameter_min_mm'),
                        'diameter_max_mm': comp_data.get('diameter_max_mm'),
                        'outer_diameter_mm': comp_data.get('outer_diameter_mm'),
                        'shielded': comp_data.get('shielded') or '',
                        'is_primary_fitting': comp_data.get('is_primary_fitting', True),
                    }
                )

                # Rebuild fit_options (delete all, recreate)
                comp.fit_options.all().delete()
                fit_options_data = comp_data.get('fit_options', [])
                for order, fit_opt in enumerate(fit_options_data):
                    ComponentFitOption.objects.create(
                        component=comp,
                        thread_size=fit_opt[0],
                        diameter_min_mm=fit_opt[1],
                        diameter_max_mm=fit_opt[2],
                        raw_text=fit_opt[3] if len(fit_opt) > 3 else '',
                        order=order,
                    )

                # Rebuild specifications (delete all, recreate)
                comp.specifications.all().delete()
                specs_data = comp_data.get('specs', [])
                for order, (key, value, unit) in enumerate(specs_data):
                    Specification.objects.create(
                        component=comp,
                        key=key,
                        value=value,
                        unit=unit,
                        order=order,
                    )

                if created:
                    created_count += 1
                    self.stdout.write(f"  Created: {part_number}")
                else:
                    updated_count += 1
                    self.stdout.write(f"  Updated: {part_number}")

        self.stdout.write(f"\nComponent sync: {created_count} created, {updated_count} updated, {skipped_count} skipped")

        # Step 5: Parse and create accessory links (v1: exact-PN-resolved from Recommended Accessories)
        self.stdout.write("\nStep 4: Linking recommended accessories...")
        if not dry_run:
            self._link_accessories(components_data)

        # Step 6: Delete stale components under electrical root
        if electrical_root and not dry_run:
            self.stdout.write("\nStep 3: Cleaning up stale components...")

            # Get all descendant category IDs
            def get_descendants(cat):
                descendants = [cat]
                for child in cat.children.all():
                    descendants.extend(get_descendants(child))
                return descendants

            electrical_descendants = [c.id for c in get_descendants(electrical_root)]

            # Find components under these categories not in the new data
            imported_pns = {c['part_number'] for c in components_data}
            stale = Component.objects.filter(
                is_active=True,
                category_id__in=electrical_descendants,
            ).exclude(part_number__in=imported_pns)

            stale_count = stale.count()
            if stale_count > 0:
                self.stdout.write(f"  Deleting {stale_count} stale components")
                for comp in stale:
                    self.stdout.write(f"    Deleting: {comp.part_number}")
                    comp.delete()

        # Step 7: Verify sensor catalogue is untouched
        if sensor_root and not dry_run:
            sensor_count_after = Component.objects.filter(
                is_active=True,
                category__in=sensor_root.children.all() if sensor_root else Category.objects.none()
            ).count()
            if sensor_count_before == sensor_count_after:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"\n✓ Sensor catalogue verified unchanged ({sensor_count_after} components)"
                    )
                )
            else:
                self.stdout.write(
                    self.style.ERROR(
                        f"\n✗ WARNING: Sensor catalogue changed! Before: {sensor_count_before}, After: {sensor_count_after}"
                    )
                )

        self.stdout.write(self.style.SUCCESS("\n✓ Sync complete"))

    def _link_accessories(self, components_data):
        """
        Parse and link recommended accessories for cables.
        Extracts manufacturer part numbers from 'Recommended Accessories' free text
        and tries to resolve them to accessory components via manufacturer_part_number.
        """
        linked_count = 0
        unresolved_count = 0

        for comp_data in components_data:
            part_number = comp_data['part_number']
            recommended_text = comp_data.get('recommended_accessories_raw', '')

            if not recommended_text:
                continue

            from_comp = Component.objects.filter(part_number=part_number).first()
            if not from_comp:
                continue

            # Delete existing links for this component (rebuild)
            from_comp.accessory_links_from.all().delete()

            # Parse recommended accessories: "Name1 (PN1) - Name2 (PN2) - ..."
            segments = recommended_text.split(' - ')

            for segment in segments:
                segment = segment.strip()
                if not segment:
                    continue

                # Extract PN from parentheses, e.g. "Harting Han 24B Connector (19300240776)"
                pn_match = re.search(r'\(([^)]+)\)\s*$', segment)
                manufacturer_pn = pn_match.group(1).strip() if pn_match else None

                # Try to resolve the PN to an accessory component
                to_comp = None
                if manufacturer_pn:
                    to_comp = Component.objects.filter(
                        manufacturer_part_number__iexact=manufacturer_pn
                    ).first()

                # Create the link
                link = ComponentAccessoryLink(
                    from_component=from_comp,
                    to_component=to_comp,
                    unresolved_label=segment if not to_comp else '',
                    match_type='Existing map',
                    recommendation='Mapped match',
                    source_text=segment,
                )
                link.save()

                if to_comp:
                    linked_count += 1
                else:
                    unresolved_count += 1

        self.stdout.write(
            f"  Created {linked_count} resolved accessory links, "
            f"{unresolved_count} unresolved (will display as text)"
        )
