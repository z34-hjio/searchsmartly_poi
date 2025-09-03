from django.test import TestCase
from django.core.management import call_command
from django.contrib.auth import get_user_model
from poi.models import PoI
from poi.file_processors import CSVProcessor, JSONProcessor, XMLProcessor
import tempfile
import json
import os

class PoIModelTest(TestCase):
    def test_poi_creation(self):
        poi = PoI.objects.create(
            external_id='test_001',
            name='Test Location',
            category='restaurant',
            ratings_json='[4.0, 4.5, 3.5]',
            source_file='test.csv'
        )
        self.assertEqual(poi.external_id, 'test_001')
        self.assertEqual(poi.name, 'Test Location')
        self.assertEqual(poi.avg_rating, 4.0)  # Average of [4.0, 4.5, 3.5]
    
    def test_avg_rating_calculation(self):
        poi = PoI(ratings_json='[1.0, 2.0, 3.0, 4.0, 5.0]')
        self.assertEqual(poi.calculate_avg_rating(), 3.0)

class FileProcessorTest(TestCase):
    def test_csv_processor(self):
        # Create temporary CSV file
        csv_content = """poi_id,poi_name,poi_latitude,poi_longitude,poi_category,poi_ratings
test_001,Test Restaurant,40.7128,-74.0060,restaurant,"[4.5, 4.0, 5.0]"
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(csv_content)
            f.flush()
            
            processor = CSVProcessor()
            data = processor.process_file(f.name)
            
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]['external_id'], 'test_001')
            self.assertEqual(data[0]['name'], 'Test Restaurant')
            self.assertEqual(len(data[0]['ratings']), 3)
            
        os.unlink(f.name)

class ManagementCommandTest(TestCase):
    def test_import_command_dry_run(self):
        # Create temporary file
        csv_content = """poi_id,poi_name,poi_latitude,poi_longitude,poi_category,poi_ratings
cmd_001,Command Test,40.0,74.0,test,"[4.0]"
"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(csv_content)
            f.flush()
            
            # Test dry run
            call_command('import_poi_files', f.name, '--dry-run')
            self.assertEqual(PoI.objects.count(), 0)
            
            # Test actual import
            call_command('import_poi_files', f.name)
            self.assertEqual(PoI.objects.count(), 1)
            
        os.unlink(f.name)

class AdminTest(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin_user = User.objects.create_superuser(
            username='admin',
            email='admin@test.com',
            password='testpass123'
        )
    
    def test_admin_access(self):
        self.client.login(username='admin', password='testpass123')
        response = self.client.get('/admin/poi/poi/')
        self.assertEqual(response.status_code, 200)
    
    def test_admin_search(self):
        PoI.objects.create(
            external_id='search_001',
            name='Searchable Location',
            category='test',
            source_file='test.csv'
        )
        
        self.client.login(username='admin', password='testpass123')
        response = self.client.get('/admin/poi/poi/?q=search_001')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Searchable Location')