# OCL-SCCM-DB

Asset management query database with SQLite schema and Python import/query utility.

## Fields

The asset table contains:

- Territory
- Country
- City
- Office
- Company
- Device type
- Purchase Vendor
- Manufacturer/Brand
- Device Model
- Serial Number (unique when available)
- Status
- Purchase CER Number
- Purchase Date
- Asset Number
- Storage Location
- Device Name
- Remark
- Deployed To

## Keys

- Unique key: `serial_number`
- Composite unique key fallback:
  `device_type, purchase_cer_number, purchase_date, asset_number, device_name, device_model, country, city, office`

## Source formats

Supported sources are strictly:

- `.txt`
- `.csv`
- `.xlsx`

## Usage

```bash
python -m pip install -r requirements.txt
python asset_db.py --db asset_management.db init
python asset_db.py --db asset_management.db import /path/to/assets.csv
python asset_db.py --db asset_management.db query "SELECT country, office, device_name FROM assets"
```
