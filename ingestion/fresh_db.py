"""Build racketconnect.duckdb from scratch in this checkout: load the shared raw CSVs, then run the full dbt build.

A new git worktree has no database. Instead of copying one from another checkout (it may be stale or from another
branch), run:

    python ingestion/fresh_db.py

It loads data/raw (the shared folder, see rawdir.py; the same one for every worktree) and builds seeds, models and tests
with this branch's seeds, so the result matches this branch. About a minute, mostly the address rows.
With no raw data (a cloud checkout) it first downloads the `raw-data` release.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    py = sys.executable
    from rawdir import raw_dir
    if not (raw_dir() / "osm_courts.csv").exists():   # a cloud checkout has no raw data: pull the raw-data release (~1 min) instead of failing in load_raw
        print(f"No raw data in {raw_dir()}: fetching the raw-data release (ingestion/fetch_data_bundle.py)", flush=True)
        subprocess.run([py, str(ROOT / "ingestion" / "fetch_data_bundle.py")], cwd=ROOT, check=True)
    env = {**os.environ, "RACKETCONNECT_DB": str(ROOT / "racketconnect.duckdb")}   # always the new name, never the old-file fallback
    subprocess.run([py, str(ROOT / "ingestion" / "load_raw.py")], cwd=ROOT, check=True, env=env)   # the shrink guard still protects an existing db
    exe = Path(py).parent / ("dbt.exe" if sys.platform == "win32" else "dbt")
    dbt = [str(exe)] if exe.exists() else [py, "-m", "dbt.cli.main"]
    if not (ROOT / "transform" / "dbt_packages" / "elementary").is_dir():   # cloud_bootstrap.py has a CDN fallback
        if subprocess.run(dbt + ["deps", "--project-dir", "transform", "--profiles-dir", "transform"], cwd=ROOT).returncode != 0:
            from cloud_bootstrap import install_dbt_packages   # the cloud proxy blocks the GitHub tarballs: hub-CDN fallback
            install_dbt_packages()
    subprocess.run(dbt + ["build", "--project-dir", "transform", "--profiles-dir", "transform", "--full-refresh"], cwd=ROOT, check=True, env=env)


if __name__ == "__main__":
    main()
