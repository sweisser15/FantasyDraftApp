"""
Diagnostic script — run this directly (not through the API) to see exactly
what the currently-loaded code produces, and confirm which file Python is
actually importing.

Run from C:\\DraftApp\\fantasy-ingestion with the venv active:
    python diagnose.py
"""
import app.ingestion.transform as transform_module
print("Loaded transform.py from:", transform_module.__file__)
print()

from app.database import SessionLocal
from app.ingestion.nflverse_client import fetch_draft_picks
from app.ingestion.transform import transform_draft_profile

session = SessionLocal()
raw = fetch_draft_picks()
rows, stubs = transform_draft_profile(raw, session)

print(f"Total stubs produced: {len(stubs)}")
print()

target = next((s for s in stubs if s["PlayerId"] == "841"), None)
print("Stub for PlayerId '841' (Chris Carter):", target)

session.close()
