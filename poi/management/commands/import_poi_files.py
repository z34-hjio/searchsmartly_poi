import os
import json
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from poi.models import PoI
from poi.file_processors import FileProcessorFactory


class Command(BaseCommand):
    help = 'Import Point of Interest data from CSV, JSON, or XML files'

    def _bulk_import_poi_data(self, poi_data_list, source_file, update_existing, dry_run):
        """Optimized bulk import for large datasets"""
        if dry_run:
            return self._import_poi_data(poi_data_list, source_file, update_existing, dry_run)

        imported = 0
        updated = 0
        skipped = 0
        errors = 0

        # Get existing external IDs for conflict detection
        existing_external_ids = set(
            PoI.objects.values_list('external_id', flat=True)
        )

        pois_to_create = []
        pois_to_update = []

        for poi_data in poi_data_list:
            try:
                if not poi_data.get('external_id'):
                    errors += 1
                    continue

                if poi_data['external_id'] in existing_external_ids:
                    if update_existing:
                        poi = PoI.objects.get(external_id=poi_data['external_id'])
                        poi.name = poi_data['name']
                        poi.latitude = poi_data.get('latitude')
                        poi.longitude = poi_data.get('longitude')
                        poi.category = poi_data['category']
                        poi.ratings_json = json.dumps(poi_data.get('ratings', []))
                        poi.description = poi_data.get('description', '')
                        poi.source_file = source_file
                        pois_to_update.append(poi)
                        updated += 1
                    else:
                        skipped += 1
                else:
                    poi = PoI(
                        external_id=poi_data['external_id'],
                        name=poi_data['name'],
                        latitude=poi_data.get('latitude'),
                        longitude=poi_data.get('longitude'),
                        category=poi_data['category'],
                        ratings_json=json.dumps(poi_data.get('ratings', [])),
                        description=poi_data.get('description', ''),
                        source_file=source_file
                    )
                    pois_to_create.append(poi)
                    imported += 1

            except Exception as e:
                self.stderr.write(f"Error processing PoI {poi_data}: {str(e)}")
                errors += 1

        # Bulk operations
        if pois_to_create:
            with transaction.atomic():
                PoI.objects.bulk_create(pois_to_create, batch_size=1000)

        if pois_to_update:
            with transaction.atomic():
                PoI.objects.bulk_update(
                    pois_to_update,
                    ['name', 'latitude', 'longitude', 'category', 'ratings_json', 'description', 'source_file'],
                    batch_size=1000
                )

        return imported, updated, skipped, errors

    def add_arguments(self, parser):
        parser.add_argument(
            'files',
            nargs='+',
            help='One or more files (CSV, JSON, XML) to import'
    )
        parser.add_argument(
            '--bulk',
            action='store_true',
            help='Use bulk operations for better performance with large files'
    )
        parser.add_argument(
            '--update-existing',
            action='store_true',
            help='Update existing PoIs if external_id already exists'
    )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Simulate the import without saving to the database'
    )



    def handle(self, *args, **options):
        use_bulk = options.get('bulk', False)
        update_existing = options.get('update_existing', False)
        dry_run = options.get('dry_run', False)
        files = options.get('files', [])

        total_imported = 0
        total_updated = 0
        total_skipped = 0
        total_errors = 0

        for file_path in files:
            self.stdout.write(f"\nProcessing file: {file_path}")

            if not os.path.exists(file_path):
                self.stderr.write(f"File not found: {file_path}")
                total_errors += 1
                continue

            try:
                # Get appropriate processor
                processor = FileProcessorFactory.get_processor(file_path)

                # Process file
                poi_data_list = processor.process_file(file_path)

                if not poi_data_list:
                    self.stdout.write(f"No data found in {file_path}")
                    continue

                # Import data
                if use_bulk and len(poi_data_list) > 100:
                    imported, updated, skipped, errors = self._bulk_import_poi_data(
                        poi_data_list,
                        os.path.basename(file_path),
                        update_existing,
                        dry_run
                    )
                else:
                    imported, updated, skipped, errors = self._import_poi_data(
                        poi_data_list,
                        os.path.basename(file_path),
                        update_existing,
                        dry_run
                    )

                total_imported += imported
                total_updated += updated
                total_skipped += skipped
                total_errors += errors

                self.stdout.write(
                    f"  Imported: {imported}, Updated: {updated}, "
                    f"Skipped: {skipped}, Errors: {errors}"
                )

            except Exception as e:
                self.stderr.write(f"Error processing {file_path}: {str(e)}")
                total_errors += 1

        # Summary
        self.stdout.write("\n" + "=" * 50)
        if dry_run:
            self.stdout.write("DRY RUN - No changes made to database")

        self.stdout.write(f"SUMMARY:")
        self.stdout.write(f"  Total imported: {total_imported}")
        self.stdout.write(f"  Total updated: {total_updated}")
        self.stdout.write(f"  Total skipped: {total_skipped}")
        self.stdout.write(f"  Total errors: {total_errors}")

        if total_errors == 0:
            self.stdout.write(
                self.style.SUCCESS("Import completed successfully!")
            )
        else:
            self.stdout.write(
                self.style.WARNING(f"Import completed with {total_errors} errors")
            )

    def _import_poi_data(self, poi_data_list, source_file, update_existing, dry_run):
        """Import list of PoI data"""
        imported = 0
        updated = 0
        skipped = 0
        errors = 0

        for poi_data in poi_data_list:
            try:
                if not poi_data.get('external_id'):
                    self.stderr.write("Skipping PoI without external_id")
                    errors += 1
                    continue

                # Check if PoI already exists
                existing_poi = None
                try:
                    existing_poi = PoI.objects.get(external_id=poi_data['external_id'])
                except PoI.DoesNotExist:
                    pass

                if existing_poi:
                    if update_existing:
                        if not dry_run:
                            self._update_poi(existing_poi, poi_data, source_file)
                        updated += 1
                        self.stdout.write(f"    Updated: {poi_data['name']} ({poi_data['external_id']})")
                    else:
                        skipped += 1
                        self.stdout.write(f"    Skipped: {poi_data['name']} ({poi_data['external_id']}) - already exists")
                else:
                    if not dry_run:
                        self._create_poi(poi_data, source_file)
                    imported += 1
                    self.stdout.write(f"    Imported: {poi_data['name']} ({poi_data['external_id']})")

            except Exception as e:
                self.stderr.write(f"Error processing PoI {poi_data}: {str(e)}")
                errors += 1

        return imported, updated, skipped, errors

    def _create_poi(self, poi_data, source_file):
        """Create new PoI"""
        with transaction.atomic():
            poi = PoI(
                external_id=poi_data['external_id'],
                name=poi_data['name'],
                latitude=poi_data.get('latitude'),
                longitude=poi_data.get('longitude'),
                category=poi_data['category'],
                ratings_json=json.dumps(poi_data.get('ratings', [])),
                description=poi_data.get('description', ''),
                source_file=source_file
            )
            poi.save()

    def _update_poi(self, poi, poi_data, source_file):
        """Update existing PoI"""
        with transaction.atomic():
            poi.name = poi_data['name']
            poi.latitude = poi_data.get('latitude')
            poi.longitude = poi_data.get('longitude')
            poi.category = poi_data['category']
            poi.ratings_json = json.dumps(poi_data.get('ratings', []))
            poi.description = poi_data.get('description', '')
            poi.source_file = source_file
            poi.save()
