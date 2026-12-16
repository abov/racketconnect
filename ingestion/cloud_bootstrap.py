"""Set up a fresh cloud checkout (scheduled routines, docs/cloud_routines.md): deps, raw CSVs, racketconnect.duckdb.

The raw extract CSVs are gitignored (655 MB), so cloud sessions and GitHub Actions get them from the `raw-data` release of
this repo (gzipped assets, big files split in `.partNN` chunks; refreshed by `make push-data`), fetched from the public download URLs via the release's manifest.json (no API quota), `gh api` (REST) as the fallback.

    python ingestion/cloud_bootstrap.py [--data-repo PATH] [--no-build]

Uses <folder>/raw when given (--data-repo or $RACKETCONNECT_DATA_REPO (old name: $COURTCONNECT_DATA_REPO), e.g. a checkout of the old data repo); otherwise downloads the
release. No sibling-folder guessing any more: a stale old copy must not be picked up silently (2026-11-15). Unpacks it into the default raw folder (ingestion/rawdir.py, so no env var is needed afterwards); installs
requirements.txt if dbt is missing; then runs ingestion/fresh_db.py (~1-2 min) unless --no-build.
"""
from __future__ import annotations

import argparse
import gzip
import importlib.util
import os
import hashlib
import io
import json
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
from pathlib import Path

from rawdir import ROOT, raw_dir


def find_data_repo(arg: str | None) -> Path:
    cands = [arg, os.environ.get("RACKETCONNECT_DATA_REPO") or os.environ.get("COURTCONNECT_DATA_REPO")]
    for c in cands:
        if c and (Path(c) / "raw").is_dir():
            return Path(c) / "raw"
    return download_release()


UA = {"User-Agent": "racketconnect/0.1 (+https://github.com/abov/racketconnect)"}


def _fetch(url: str, path: Path) -> bool:
    """Download url to path; False on 404 (no such asset), other errors raise."""
    import urllib.error
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as resp, open(path, "wb") as f:
            shutil.copyfileobj(resp, f)
        return True
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise


def _download_by_manifest(repo: str, dest: Path) -> bool:
    """No API calls: read the release's manifest.json from its public download URL, then fetch `name.gz`, or its
    `name.gz.partNN` chunks until the first 404. The GITHUB_TOKEN's 1,000 requests/hour per-repo limit ran out on a busy
    CI day when every eval-match run made 90 `gh api` calls (2026-12-16)."""
    base = f"https://github.com/{repo}/releases/download/raw-data/"
    if not _fetch(base + "manifest.json", dest / "manifest.json"):
        return False
    for name in json.loads((dest / "manifest.json").read_text(encoding="utf-8")):
        if _fetch(base + name + ".gz", dest / (name + ".gz")):
            continue
        n = 0
        while _fetch(base + f"{name}.gz.part{n:02d}", dest / f"{name}.gz.part{n:02d}"):
            n += 1
        if n == 0:
            print(f"  {name}: in the manifest but not in the release", file=sys.stderr, flush=True)
            return False
    return True


def download_release() -> Path:
    """Fetch the `raw-data` release of this repo into a temp folder: public download URLs first, `gh api` as the fallback."""
    import tempfile
    repo = os.environ.get("GITHUB_REPOSITORY", "abov/racketconnect")
    dest = Path(tempfile.mkdtemp(prefix="raw-data-"))
    print(f"downloading the raw-data release of {repo} -> {dest}", flush=True)
    try:
        if _download_by_manifest(repo, dest):
            return dest
    except Exception as e:  # e.g. a proxy that blocks the download host
        print(f"direct download failed ({e}); trying gh api", file=sys.stderr, flush=True)
    # Fallback, REST only: `gh release download` goes through GraphQL, which Claude Code sessions block (403). Assets come with the
    # release object (up to 100 per release), each fetched by id as an octet stream. Costs 1 + one API call per asset.
    r = subprocess.run(["gh", "api", f"repos/{repo}/releases/tags/raw-data", "--jq", r'.assets[] | "\(.id) \(.name)"'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"listing the release failed (gh exit {r.returncode}): {r.stderr.strip()}", file=sys.stderr, flush=True)
    assets = [ln.split(" ", 1) for ln in r.stdout.splitlines() if " " in ln]
    ok = r.returncode == 0 and any(".gz" in n for _, n in assets)
    for aid, name in assets if ok else []:
        with open(dest / name, "wb") as f:
            g = subprocess.run(["gh", "api", f"repos/{repo}/releases/assets/{aid}", "-H", "Accept: application/octet-stream"],
                               stdout=f, stderr=subprocess.PIPE, text=True)
        if g.returncode != 0:
            print(f"  {name}: gh api failed (exit {g.returncode}): {g.stderr.strip()}", file=sys.stderr, flush=True)
            ok = False
    if not ok:
        sys.exit("raw-data release not available: run `make push-data ARGS=--push` once from the checkout that holds data/raw, "
                 "or pass --data-repo PATH")
    return dest


def unpack(src: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    names = sorted({p.name.split(".gz")[0] for p in src.glob("*.gz*")})
    for name in names:
        parts = sorted(src.glob(name + ".gz*"))  # one file, or .part00 .part01 ... in order
        # chunks are byte slices of ONE gzip stream: concatenate, then decompress
        with open(dest / (name + ".gz.tmp"), "wb") as tmp:
            for part in parts:
                with open(part, "rb") as raw:
                    shutil.copyfileobj(raw, tmp)
        with gzip.open(dest / (name + ".gz.tmp"), "rb") as zin, open(dest / name, "wb") as out:
            shutil.copyfileobj(zin, out)
        (dest / (name + ".gz.tmp")).unlink()
        print(f"  {name}: {(dest / name).stat().st_size / 1e6:.1f} MB")


def missing_region_files(dest: Path) -> list[str]:
    """Per-region OSM files absent from the raw folder (CA uses the unsuffixed name); a gap silently drops that region's pins."""
    regions = json.loads((ROOT / "ingestion" / "regions.json").read_text(encoding="utf-8"))["regions"]
    want = [f"{stem}{'' if code == 'CA' else '_' + code.lower()}.csv" for code in regions for stem in ("osm_courts", "osm_parents")]
    return [n for n in want if not (dest / n).exists()]


HUB = "https://hub.getdbt.com/api/v1/{}.json"
PKG_DIR = ROOT / "transform" / "dbt_packages"


def _get(url: str, tries: int = 3) -> bytes:
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "racketconnect/0.1 (+https://github.com/abov/racketconnect)"})
            with urllib.request.urlopen(req, timeout=60) as r:  # honours HTTPS_PROXY and SSL_CERT_FILE; TLS stays verified
                return r.read()
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            print(f"  retry {url}: {e}")
            time.sleep(2 ** i)
    raise AssertionError


def hub_install(spec: str, version: str, dest: Path) -> None:
    """Fetch one package from the dbt hub CDN (public.cdn.getdbt.com), check its sha1, unpack into dest/<name>."""
    info = json.loads(_get(HUB.format(spec)))["versions"][version]
    body = _get(info["downloads"]["hub"]["tarball"])
    if hashlib.sha1(body).hexdigest() != info["downloads"]["sha1"]:
        sys.exit(f"{spec} {version}: sha1 mismatch")
    name = info["name"]
    with tarfile.open(fileobj=io.BytesIO(body)) as tf:
        top = tf.getnames()[0].split("/")[0]
        tf.extractall(dest, filter="data")
    shutil.rmtree(dest / name, ignore_errors=True)
    (dest / top).rename(dest / name)
    print(f"  {spec} {version} -> {dest / name}")


def install_dbt_packages() -> None:
    """`dbt deps`, with a hub-CDN fallback.

    In the cloud sandbox the proxy answers the codeload.github.com / github.com archive URLs that dbt deps downloads with a
    403 JSON body unless that repo is attached to the session; dbt reports it as "not a gzip file". hub.getdbt.com and
    public.cdn.getdbt.com are reachable, so install the versions pinned in transform/package-lock.yml from there.
    """
    dbt = [sys.executable, "-m", "dbt.cli.main", "deps", "--project-dir", "transform", "--profiles-dir", "transform"]
    out = ""
    for _ in range(2):
        r = subprocess.run(dbt, cwd=ROOT, capture_output=True, text=True)
        if r.returncode == 0:
            return
        out = (r.stdout or "") + (r.stderr or "")
        time.sleep(3)
    print("dbt deps blocked by the sandbox proxy (GitHub archives return 403); "
          "installing pinned packages from the dbt hub CDN instead")
    try:
        import yaml  # installed with dbt-core
        lock = yaml.safe_load((ROOT / "transform" / "package-lock.yml").read_text())["packages"]
        PKG_DIR.mkdir(exist_ok=True)
        for p in lock:
            hub_install(p["package"], str(p["version"]), PKG_DIR)
    except BaseException:
        print("hub CDN fallback also failed; captured `dbt deps` output follows:\n" + out)
        raise


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-repo")
    ap.add_argument("--no-build", action="store_true")
    a = ap.parse_args()

    src, dest = find_data_repo(a.data_repo), raw_dir()
    print(f"unpacking {src} -> {dest}")
    unpack(src, dest)
    missing = missing_region_files(dest)
    if missing:   # 2026-12-01: no osm_courts_bc.csv, so BC exported 334 venues instead of 1,272
        print("WARNING: raw region files missing (refresh the raw-data release from the checkout that holds data/raw: "
              "make push-data ARGS=--push, i.e. python ingestion/push_data_bundle.py --push; venues.json export will "
              "refuse the drop): " + ", ".join(missing))

    if importlib.util.find_spec("dbt") is None:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(ROOT / "requirements.txt")], check=True)
    step = "install dbt packages"
    try:
        install_dbt_packages()
        if a.no_build:
            print("bootstrap OK: raw data unpacked, dbt packages installed (build skipped)")
            return
        step = "build racketconnect.duckdb (ingestion/fresh_db.py)"
        subprocess.run([sys.executable, str(ROOT / "ingestion" / "fresh_db.py")], cwd=ROOT, check=True)
    except (Exception, SystemExit) as e:
        print(f"BOOTSTRAP FAILED: {step} ({e})")
        sys.exit(1)
    print("bootstrap OK: racketconnect.duckdb built")


if __name__ == "__main__":
    main()
