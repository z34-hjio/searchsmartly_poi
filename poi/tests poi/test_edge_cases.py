from django.test import TestCase
from django.core.management import call_command
from poi.models import PoI
import tempfile
import json
import os

class EdgeCaseTest(TestCase):
    def test_empty_external_id_handling(self):
        """Test handling of empty external IDs"""
        json_content = json.dumps([{
            "id": "",
            "name": "Empty ID Test",
            "category": "test",
            "ratings": [4.0]
        }])
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write(json_content)
            f.flush()
            
            call_command('import_poi_files', f.name)
            # Should not create PoI with empty external_id
            self.assertEqual(PoI.objects.count(), 0)
            
        os.unlink(f.name)
    
    def test_invalid_coordinates(self):
        """Test handling of invalid coordinate data"""
        json_content = json.dumps([{
            "id": "invalid_coords_001",
            "name": "Invalid Coords Test",
            "coordinates": {"latitude": "invalid", "longitude": "invalid"},
            "category": "test",
            "ratings": [4.0]
        }])
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write(json_content)
            f.flush()
            
            call_command('import_poi_files', f.name)
            # Should create PoI but with null coordinates
            poi = PoI.objects.get(external_id='invalid_coords_001')
            self.assertIsNone(poi.latitude)
            self.assertIsNone(poi.longitude)
            
        os.unlink(f.name)
    
    def test_mixed_ratings_formats(self):
        """Test handling of different ratings formats"""
        csv_content = '''poi_id,poi_name,poi_latitude,poi_longitude,poi_category,poi_ratings
mixed_001,JSON Ratings,40.0,-74.0,test,"[4.0, 5.0, 3.0]"
mixed_002,Comma Ratings,40.0,-74.0,test,"4.0,5.0,3.0"
mixed_003,Empty Ratings,40.0,-74.0,test,""
mixed_004,Invalid Ratings,40.0,-74.0,test,"invalid data"
'''
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
            f.write(csv_content)
            f.flush()
            
            call_command('import_poi_files', f.name)
            
            # Check different ratings handling
            poi1 = PoI.objects.get(external_id='mixed_001')
            self.assertEqual(poi1.avg_rating, 4.0)  # (4+5+3)/3
            
            poi2 = PoI.objects.get(external_id='mixed_002') 
            self.assertEqual(poi2.avg_rating, 4.0)  # (4+5+3)/3
            
            poi3 = PoI.objects.get(external_id='mixed_003')
            self.assertIsNone(poi3.avg_rating)  # No ratings
            
            poi4 = PoI.objects.get(external_id='mixed_004')
            self.assertIsNone(poi4.avg_rating)  # Invalid ratings
            
        os.unlink(f.name)