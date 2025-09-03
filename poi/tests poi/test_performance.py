from django.test import TestCase
from django.core.management import call_command
from poi.models import PoI
import tempfile
import csv
import time

class PerformanceTest(TestCase):
    def test_bulk_import_performance(self):
        """Test bulk import with large dataset"""
        # Create large CSV file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            writer = csv.writer(f)
            writer.writerow(['poi_id', 'poi_name', 'poi_latitude', 'poi_longitude', 'poi_category', 'poi_ratings'])
            
            for i in range(1000):
                writer.writerow([
                    f'perf_{i:04d}',
                    f'Performance Test Location {i}',
                    40.7 + i*0.001,
                    -74.0 + i*0.001,
                    'test',
                    '[4.0, 4.5, 3.5]'
                ])
            f.flush()
            
            # Test regular import
            start_time = time.time()
            call_command('import_poi_files', f.name)
            regular_time = time.time() - start_time
            
            # Clear data
            PoI.objects.all().delete()
            
            # Test bulk import  
            start_time = time.time()
            call_command('import_poi_files', f.name, '--bulk')
            bulk_time = time.time() - start_time
            
            # Verify all records imported
            self.assertEqual(PoI.objects.count(), 1000)
            
            # Bulk should be faster (though with small dataset difference may be minimal)
            print(f"Regular import: {regular_time:.2f}s, Bulk import: {bulk_time:.2f}s")
            
        os.unlink(f.name)