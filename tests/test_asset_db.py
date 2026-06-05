import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

from asset_db import AssetDatabase

try:
    from openpyxl import Workbook
except ImportError:  # pragma: no cover
    Workbook = None


HEADERS = [
    "Territory",
    "Country",
    "City",
    "Office",
    "Company",
    "Device type",
    "Purchase Vendor",
    "Manufacturer/Brand",
    "Device Model",
    "Serial Number",
    "Status",
    "Purchase CER Number",
    "Purchase Date",
    "Asset Number",
    "Storage Location",
    "Device Name",
    "Remark",
    "Deployed To",
]


def sample_row(serial: str | None = "SN001", country: str = "USA", city: str = "New York") -> dict:
    return {
        "Territory": "NA",
        "Country": country,
        "City": city,
        "Office": "HQ",
        "Company": "OCL",
        "Device type": "Laptop",
        "Purchase Vendor": "Vendor1",
        "Manufacturer/Brand": "Brand1",
        "Device Model": "ModelX",
        "Serial Number": serial,
        "Status": "Active",
        "Purchase CER Number": "CER123",
        "Purchase Date": "2026-01-01",
        "Asset Number": "AST123",
        "Storage Location": "Room 1",
        "Device Name": "DeviceA",
        "Remark": "",
        "Deployed To": "User1",
    }


class TestAssetDatabase(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)
        self.db_path = self.root / "assets.db"
        self.schema_path = Path(__file__).resolve().parents[1] / "schema.sql"
        self.db = AssetDatabase(self.db_path)
        self.db.initialize_schema(self.schema_path)

    def tearDown(self):
        self.tempdir.cleanup()

    def test_serial_number_is_unique(self):
        self.db._insert_many([self.db._normalize_record(sample_row("SER123"))])
        with self.assertRaises(sqlite3.IntegrityError):
            self.db._insert_many([self.db._normalize_record(sample_row("SER123", city="Boston"))])

    def test_composite_constraint_when_serial_unavailable(self):
        record = sample_row(serial=None)
        self.db._insert_many([self.db._normalize_record(record)])
        with self.assertRaises(sqlite3.IntegrityError):
            self.db._insert_many([self.db._normalize_record(record)])

    def test_import_csv_and_query(self):
        file_path = self.root / "assets.csv"
        with file_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=HEADERS)
            writer.writeheader()
            writer.writerow(sample_row("CSV001"))

        self.db.import_file(file_path)
        result = self.db.query("SELECT serial_number, device_name FROM assets WHERE serial_number = ?", ("CSV001",))
        self.assertEqual(result[0]["device_name"], "DeviceA")

    def test_import_txt_and_query(self):
        file_path = self.root / "assets.txt"
        with file_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=HEADERS, delimiter="\t")
            writer.writeheader()
            writer.writerow(sample_row("TXT001"))

        self.db.import_file(file_path)
        result = self.db.query("SELECT serial_number FROM assets WHERE serial_number = ?", ("TXT001",))
        self.assertEqual(result[0]["serial_number"], "TXT001")

    @unittest.skipIf(Workbook is None, "openpyxl not installed")
    def test_import_xlsx_and_query(self):
        file_path = self.root / "assets.xlsx"
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(HEADERS)
        row = sample_row("XLSX001")
        sheet.append([row[header] for header in HEADERS])
        workbook.save(file_path)

        self.db.import_file(file_path)
        result = self.db.query("SELECT serial_number FROM assets WHERE serial_number = ?", ("XLSX001",))
        self.assertEqual(result[0]["serial_number"], "XLSX001")


if __name__ == "__main__":
    unittest.main()
