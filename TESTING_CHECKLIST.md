# Manual Testing Checklist

## File Import Testing
- [ ] Import CSV file with valid data
- [ ] Import JSON file with valid data  
- [ ] Import XML file with valid data
- [ ] Import multiple files at once
- [ ] Test --dry-run flag
- [ ] Test --update flag
- [ ] Test with malformed files
- [ ] Test with missing files

## Admin Interface Testing
- [ ] Access admin panel
- [ ] View PoI list
- [ ] Search by internal ID
- [ ] Search by external ID
- [ ] Filter by category
- [ ] Sort by different columns
- [ ] View individual PoI details

## Data Validation Testing
- [ ] Verify avg_rating calculation
- [ ] Check handling of missing ratings
- [ ] Verify coordinate precision
- [ ] Check duplicate external_id handling
- [ ] Verify required field validation