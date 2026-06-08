import argparse
import csv
import sqlite3
from pathlib import Path
from typing import Iterable, Mapping

try:
    from openpyxl import load_workbook
except ImportError:  # pragma: no cover
    load_workbook = None


COLUMN_MAP = {
    "Territory": "territory",
    "Country": "country",
    "City": "city",
    "Office": "office",
    "Company": "company",
    "Device type": "device_type",
    "Purchase Vendor": "purchase_vendor",
    "Manufacturer/Brand": "manufacturer_brand",
    "Device Model": "device_model",
    "Serial Number": "serial_number",
    "Status": "status",
    "Purchase CER Number": "purchase_cer_number",
    "Purchase Date": "purchase_date",
    "Asset Number": "asset_number",
    "Storage Location": "storage_location",
    "Device Name": "device_name",
    "Remark": "remark",
    "Deployed To": "deployed_to",
}


class AssetDatabase:
    def __init__(self, db_path: str | Path):
        self.db_path = str(db_path)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize_schema(self, schema_path: str | Path = "schema.sql") -> None:
        schema = Path(schema_path).read_text(encoding="utf-8")
        with self.connect() as connection:
            connection.executescript(schema)

    def import_file(self, source_path: str | Path) -> None:
        source = Path(source_path)
        suffix = source.suffix.lower()
        if suffix == ".csv":
            records = self._load_delimited(source, ",")
        elif suffix == ".txt":
            records = self._load_txt(source)
        elif suffix == ".xlsx":
            records = self._load_xlsx(source)
        else:
            raise ValueError("Supported source formats: .txt, .csv, .xlsx")

        normalized = [self._normalize_record(record) for record in records]
        self._insert_many(normalized)

    def query(self, sql: str, params: tuple = ()) -> list[dict]:
        with self.connect() as connection:
            rows = connection.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def _load_delimited(source: Path, delimiter: str) -> list[dict]:
        with source.open("r", newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle, delimiter=delimiter))

    @staticmethod
    def _load_txt(source: Path) -> list[dict]:
        with source.open("r", newline="", encoding="utf-8") as handle:
            sample = handle.read(2048)
            handle.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",\t;|")
                delimiter = dialect.delimiter
            except csv.Error:
                delimiter = "\t"
            return list(csv.DictReader(handle, delimiter=delimiter))

    @staticmethod
    def _load_xlsx(source: Path) -> list[dict]:
        if load_workbook is None:
            raise ImportError("openpyxl is required for .xlsx import")

        workbook = load_workbook(source, read_only=True, data_only=True)
        sheet = workbook.active
        rows = list(sheet.iter_rows(values_only=True))
        if not rows:
            return []

        headers = [str(value).strip() if value is not None else "" for value in rows[0]]
        records = []
        for row in rows[1:]:
            record = {}
            for index, header in enumerate(headers):
                record[header] = row[index] if index < len(row) else None
            records.append(record)
        return records

    @staticmethod
    def _normalize_record(record: Mapping) -> dict:
        normalized = {}
        for source_name, target_name in COLUMN_MAP.items():
            value = record.get(source_name)
            if value is None:
                value = record.get(target_name)
            normalized[target_name] = str(value).strip() if value is not None else None
        return normalized

    def _insert_many(self, records: Iterable[dict]) -> None:
        records = list(records)
        if not records:
            return

        columns = list(COLUMN_MAP.values())
        placeholders = ", ".join("?" for _ in columns)
        statement = (
            f"INSERT INTO assets ({', '.join(columns)}) "
            f"VALUES ({placeholders})"
        )
        values = [tuple(record[column] for column in columns) for record in records]

        with self.connect() as connection:
            connection.executemany(statement, values)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Asset management query database")
    parser.add_argument("--db", default="asset_management.db", help="SQLite database path")

    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("init", help="Initialize database schema")

    import_parser = subparsers.add_parser("import", help="Import source file (.txt/.csv/.xlsx)")
    import_parser.add_argument("source", help="Path to source file")

    query_parser = subparsers.add_parser("query", help="Run SQL query")
    query_parser.add_argument("sql", help="SQL query string")

    return parser


def main() -> None:
    args = _build_parser().parse_args()
    database = AssetDatabase(args.db)

    if args.command == "init":
        database.initialize_schema(Path(__file__).with_name("schema.sql"))
    elif args.command == "import":
        database.import_file(args.source)
    elif args.command == "query":
        for row in database.query(args.sql):
            print(row)


if __name__ == "__main__":
    main()
