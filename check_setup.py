"""
Quick validation script to check everything is set up correctly.
Run: python check_setup.py
"""

import sys
import os
from pathlib import Path

BASE_DIR = Path(__file__).parent

def check(name, condition, fix=""):
    status = "PASS" if condition else "FAIL"
    print(f"  [{status}] {name}")
    if not condition and fix:
        print(f"         Fix: {fix}")
    return condition


def main():
    print("=" * 60)
    print("  MCP Insurance Claims - Setup Check")
    print("=" * 60)
    all_ok = True

    # Python version
    print("\n--- Python ---")
    v = sys.version_info
    all_ok &= check(
        f"Python {v.major}.{v.minor}.{v.micro}",
        v >= (3, 10),
        "Requires Python 3.10+",
    )

    # Packages
    print("\n--- Packages ---")
    packages = {
        "mcp": "pip install mcp",
        "anthropic": "pip install anthropic",
        "streamlit": "pip install streamlit",
        "plotly": "pip install plotly",
        "pandas": "pip install pandas",
        "numpy": "pip install numpy",
        "faker": "pip install faker",
        "dotenv": "pip install python-dotenv",
    }
    for pkg, fix in packages.items():
        try:
            __import__(pkg)
            all_ok &= check(f"{pkg} importable", True)
        except ImportError:
            all_ok &= check(f"{pkg} importable", False, fix)

    # Database
    print("\n--- Data ---")
    db_path = BASE_DIR / "data" / "claims.db"
    all_ok &= check(
        "claims.db exists",
        db_path.exists(),
        "Run: python setup_data.py",
    )

    if db_path.exists():
        import sqlite3
        conn = sqlite3.connect(str(db_path))
        for table in ["claimants", "vehicles", "policies", "claims"]:
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            all_ok &= check(f"Table '{table}' has {count} rows", count > 0)
        conn.close()

    # Documents
    docs_dir = BASE_DIR / "data" / "documents"
    doc_count = len(list(docs_dir.glob("*.txt"))) if docs_dir.exists() else 0
    all_ok &= check(
        f"Documents directory ({doc_count} files)",
        doc_count > 0,
        "Run: python setup_data.py",
    )

    # API key
    print("\n--- API Key ---")
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    has_key = api_key.startswith("sk-ant-")
    all_ok &= check(
        "ANTHROPIC_API_KEY set",
        has_key,
        "Create .env file with: ANTHROPIC_API_KEY=sk-ant-api03-...",
    )

    # Result
    print(f"\n{'='*60}")
    if all_ok:
        print("  All checks passed! Ready to run.")
    else:
        print("  Some checks failed. Fix the issues above.")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()
