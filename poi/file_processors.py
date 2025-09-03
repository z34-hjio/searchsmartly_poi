import json
import csv
import xml.etree.ElementTree as ET
from typing import List, Dict, Any
from decimal import Decimal

class BaseFileProcessor:
    """Base class for file processors"""
    
    def process_file(self, file_path: str) -> List[Dict[str, Any]]:
        """Process file and return list of PoI dictionaries"""
        raise NotImplementedError
    
    def normalize_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize raw data to standard format"""
        raise NotImplementedError

class CSVProcessor(BaseFileProcessor):
    """Process CSV files with format: poi_id, poi_name, poi_latitude, poi_longitude, poi_category, poi_ratings"""
    
    def process_file(self, file_path: str) -> List[Dict[str, Any]]:
        pois = []
        with open(file_path, 'r', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                try:
                    normalized = self.normalize_data(row)
                    pois.append(normalized)
                except Exception as e:
                    print(f"Error processing CSV row {row}: {e}")
        return pois
    
    def normalize_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        # Parse ratings (could be comma-separated or JSON)
        ratings = []
        ratings_str = raw_data.get('poi_ratings', '')
        if ratings_str:
            try:
                # Try JSON first
                ratings = json.loads(ratings_str)
            except json.JSONDecodeError:
                # Try comma-separated values
                try:
                    ratings = [float(r.strip()) for r in ratings_str.split(',') if r.strip()]
                except ValueError:
                    ratings = []
        
        return {
            'external_id': str(raw_data.get('poi_id', '')),
            'name': raw_data.get('poi_name', ''),
            'latitude': self._safe_decimal(raw_data.get('poi_latitude')),
            'longitude': self._safe_decimal(raw_data.get('poi_longitude')),
            'category': raw_data.get('poi_category', ''),
            'ratings': ratings,
            'description': ''
        }
    
    def _safe_decimal(self, value):
        """Safely convert to Decimal"""
        try:
            return Decimal(str(value)) if value else None
        except:
            return None

class JSONProcessor(BaseFileProcessor):
    """Process JSON files with format: id, name, coordinates[latitude, longitude], category, ratings, description"""
    
    def process_file(self, file_path: str) -> List[Dict[str, Any]]:
        pois = []
        with open(file_path, 'r', encoding='utf-8') as file:
            try:
                data = json.load(file)
                # Handle both single object and array
                if isinstance(data, dict):
                    data = [data]
                
                for item in data:
                    try:
                        normalized = self.normalize_data(item)
                        pois.append(normalized)
                    except Exception as e:
                        print(f"Error processing JSON item {item}: {e}")
                        
            except json.JSONDecodeError as e:
                print(f"Error parsing JSON file {file_path}: {e}")
        
        return pois
    
    def normalize_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        coordinates = raw_data.get('coordinates', {})
        ratings = raw_data.get('ratings', [])
        
        return {
            'external_id': str(raw_data.get('id', '')),
            'name': raw_data.get('name', ''),
            'latitude': self._safe_decimal(coordinates.get('latitude')),
            'longitude': self._safe_decimal(coordinates.get('longitude')),
            'category': raw_data.get('category', ''),
            'ratings': ratings if isinstance(ratings, list) else [],
            'description': raw_data.get('description', '')
        }
    
    def _safe_decimal(self, value):
        """Safely convert to Decimal"""
        try:
            return Decimal(str(value)) if value else None
        except:
            return None

class XMLProcessor(BaseFileProcessor):
    """Process XML files with format: pid, pname, platitude, plongitude, pcategory, pratings"""
    
    def process_file(self, file_path: str) -> List[Dict[str, Any]]:
        pois = []
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()
            
            # Handle different XML structures
            poi_elements = root.findall('.//poi') or root.findall('.//item') or [root]
            
            for poi_elem in poi_elements:
                try:
                    normalized = self.normalize_data(poi_elem)
                    pois.append(normalized)
                except Exception as e:
                    print(f"Error processing XML element: {e}")
                    
        except ET.ParseError as e:
            print(f"Error parsing XML file {file_path}: {e}")
        
        return pois
    
    def normalize_data(self, elem) -> Dict[str, Any]:
        # Parse ratings
        ratings = []
        ratings_text = self._get_element_text(elem, 'pratings')
        if ratings_text:
            try:
                ratings = json.loads(ratings_text)
            except json.JSONDecodeError:
                try:
                    ratings = [float(r.strip()) for r in ratings_text.split(',') if r.strip()]
                except ValueError:
                    ratings = []
        
        return {
            'external_id': self._get_element_text(elem, 'pid'),
            'name': self._get_element_text(elem, 'pname'),
            'latitude': self._safe_decimal(self._get_element_text(elem, 'platitude')),
            'longitude': self._safe_decimal(self._get_element_text(elem, 'plongitude')),
            'category': self._get_element_text(elem, 'pcategory'),
            'ratings': ratings,
            'description': ''
        }
    
    def _get_element_text(self, elem, tag_name):
        """Get text from XML element"""
        child = elem.find(tag_name)
        return child.text if child is not None and child.text else ''
    
    def _safe_decimal(self, value):
        """Safely convert to Decimal"""
        try:
            return Decimal(str(value)) if value else None
        except:
            return None

class FileProcessorFactory:
    """Factory to get appropriate processor based on file extension"""
    
    processors = {
        '.csv': CSVProcessor,
        '.json': JSONProcessor,
        '.xml': XMLProcessor
    }
    
    @classmethod
    def get_processor(cls, file_path: str) -> BaseFileProcessor:
        import os
        ext = os.path.splitext(file_path)[1].lower()
        processor_class = cls.processors.get(ext)
        if not processor_class:
            raise ValueError(f"Unsupported file type: {ext}")
        return processor_class()