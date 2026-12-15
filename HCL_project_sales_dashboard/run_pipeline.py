"""
Run the full Sales Performance Dashboard pipeline end-to-end:
  1. Clean raw CSV & build Star Schema tables
  2. Load SQLite database & run 7 business queries
  3. Compute KPIs & generate charts
  4. Draw Star Schema ER diagram
  5. Execute all 16 automated verification & reconciliation tests
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPTS = [
    ROOT / "src" / "01_clean_data.py",
    ROOT / "src" / "02_load_sql.py",
    ROOT / "src" / "03_analysis.py",
    ROOT / "src" / "04_draw_schema.py",
    ROOT / "tests" / "test_pipeline.py",
]

for script in SCRIPTS:
    print(f"=== Running {script.relative_to(ROOT)} ===")
    subprocess.run([sys.executable, str(script)], check=True)

print("\nAll pipeline stages and 17 verification tests completed successfully.")
