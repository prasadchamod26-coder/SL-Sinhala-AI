from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
LOG_DIR = PROJECT_ROOT / "logs"
DATABASE_PATH = DATA_DIR / "sl_sinhala_ai.db"

# Initial business goal. This is a planning target, not a promise.
CURRENCY = "USD"
MONTHLY_REVENUE_TARGET = 500

# The seed version has no external tools or autonomous code execution.
AUTONOMOUS_EXECUTION_ENABLED = False
