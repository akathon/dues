import os
import sys
from typing import Optional
import pandas as pd
import MySQLdb
from dotenv import load_dotenv

load_dotenv()


def get_connection() -> MySQLdb.connections.Connection:
    """Create and return a MySQL connection using environment variables."""
    try:
        conn = MySQLdb.connect(
            host=os.getenv("MYSQL_HOST", "localhost"),
            user=os.getenv("MYSQL_USER", "root"),
            passwd=os.getenv("MYSQL_PASSWORD", ""),
            db=os.getenv("MYSQL_DB", "nacos_dues"),
            charset="utf8mb4",
        )
        return conn
    except MySQLdb.Error as e:
        print(f"[ERROR] Failed to connect to MySQL: {e}")
        sys.exit(1)


def read_excel_file(filepath: str) -> pd.DataFrame:
    """Read Excel file (.xlsx or .xls) into a pandas DataFrame."""
    if not os.path.exists(filepath):
        print(f"[ERROR] File not found: {filepath}")
        sys.exit(1)

    print(f"[INFO] Reading Excel file: {filepath}")
    try:
        if filepath.lower().endswith(".xlsx"):
            return pd.read_excel(filepath, engine="openpyxl")
        elif filepath.lower().endswith(".xls"):
            return pd.read_excel(filepath, engine="xlrd")
        else:
            print(f"[ERROR] Unsupported file type: {filepath}")
            sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Failed to read Excel file: {e}")
        sys.exit(1)


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize column names to lowercase, stripped, with underscores."""
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df


def validate_required_columns(df: pd.DataFrame, required_cols: set[str]) -> None:
    """Check if all required columns exist in the DataFrame."""
    missing = required_cols - set(df.columns)
    if missing:
        print(f"[ERROR] Missing required columns in Excel: {missing}")
        sys.exit(1)


def import_students(filepath: str) -> None:
    """Read Excel file and insert students into MySQL database."""
    df = read_excel_file(filepath)
    df = normalize_columns(df)
    required_cols = {"name", "matric_number", "department", "level"}
    validate_required_columns(df, required_cols)

    conn = get_connection()
    cursor = conn.cursor()

    inserted = 0
    skipped = 0
    errors = 0

    for _, row in df.iterrows():
        name: str = str(row["name"]).strip()
        matric: str = str(row["matric_number"]).strip().upper()
        dept: str = str(row["department"]).strip()

        try:
            level: Optional[int] = int(row["level"])
        except (ValueError, TypeError):
            print(f"[SKIP] Invalid level for {matric}: {row['level']}")
            skipped += 1
            continue

        if not name or not matric or not dept:
            print(f"[SKIP] Incomplete row: {row.to_dict()}")
            skipped += 1
            continue

        try:
            cursor.execute(
                """INSERT IGNORE INTO students (name, matric_number, department, level)
                   VALUES (%s, %s, %s, %s)""",
                (name, matric, dept, level),
            )
            if cursor.rowcount > 0:
                inserted += 1
                print(f"[OK]   Inserted: {matric} — {name}")
            else:
                skipped += 1
                print(f"[SKIP] Already exists: {matric}")
        except MySQLdb.Error as e:
            errors += 1
            print(f"[ERROR] Failed to insert {matric}: {e}")

    conn.commit()
    cursor.close()
    conn.close()

    print(f"\n[SUMMARY] Inserted: {inserted}, Skipped: {skipped}, Errors: {errors}")


if __name__ == "__main__":
    # Update this path to your actual Excel file
    filepath =r"C:\Users\EliteBook 840 G3\Desktop\Nacos Dues\students_info.xlsx"
    import_students(filepath)