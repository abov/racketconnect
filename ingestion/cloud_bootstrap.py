"""Set up a fresh cloud checkout (scheduled routines, docs/cloud_routines.md): deps, raw CSVs, racketconnect.duckdb.

The raw extract CSVs are gitignored (655 MB), so cloud sessions and GitHub Actions get them from the `raw-data` release of
this repo (gzipped assets, big files split in `.partNN` chunks; refreshed by `make push-data`), downloaded with `gh api` (REST, so it also works in Claude Code sessions).

    python ingestion/cloud_bootstrap.py [--data-repo PATH] [--release-dir DIR] [--skip GLOB ...] [--no-build]

Uses <folder>/raw when given (--data-repo or $RACKETCONNECT_DATA_REPO (old name: $COURTCONNECT_DATA_REPO), e.g. a checkout of the old data repo); otherwise downloads the
release (`gh api`, REST; retries 403/429/5xx and waits out an exhausted rate limit up to $RAW_DATA_MAX_WAIT s, default 600,
and prints gh's error and HTTP status on failure; --release-dir / $RAW_DATA_RELEASE_DIR keeps the assets between runs; --skip GLOB, repeatable, leaves matching assets out). No sibling-folder guessing any more: a stale old copy must not be picked up silently (2026-11-15). Unpacks it into the default raw folder (ingestion/rawdir.py, so no env var is needed afterwards); installs
requirements.txt if dbt is missing; then runs ingestion/fresh_db.py (~1-2 min) unless --no-build.
"""
from __future__ import annotations

import argparse
import gzip
import importlib.util
import os
import re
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


def find_data_repo(arg: str | None, release_dir: str | None = None, skip: list[str] | None = None) -> Path:
    cands = [arg, os.environ.get("RACKETCONNECT_DATA_REPO") or os.environ.get("COURTCONNECT_DATA_REPO")]
    for c in cands:
        if c and (Path(c) / "raw").is_dir():
            return Path(c) / "raw"
    return download_release(release_dir, skip)


RETRY_STATUS = {403, 429, 500, 502, 503, 504}
MAX_WAIT = int(os.environ.get("RAW_DATA_MAX_WAIT", "600"))   # total seconds to wait out rate limits / outages per call


def _http_status(stderr: str) -> int | None:
    """`gh api` reports failures as e.g. "gh: API rate limit exceeded ... (HTTP 403)"; pull the status out."""
    m = re.search(r"HTTP (\d{3})", stderr)
    return int(m.group(1)) if m else None


def _rate_limit_wait() -> tuple[str, float | None]:
    """Describe the core REST rate limit and how long until it resets (the /rate_limit call itself is free)."""
    r = subprocess.run(["gh", "api", "rate_limit", "--jq", ".resources.core | \"\\(.remaining) \\(.limit) \\(.reset)\""],
                       capture_output=True, text=True)
    try:
        remaining, limit, reset = (int(x) for x in r.stdout.split())
    except ValueError:
        return "rate limit unknown", None
    wait = max(0.0, reset - time.time()) + 2 if remaining == 0 else None
    return f"rate limit {remaining}/{limit} left, resets {time.strftime('%H:%M:%SZ', time.gmtime(reset))}", wait


def gh_api(path: str, *args: str, stdout=None, what: str = "") -> subprocess.CompletedProcess:
    """`gh api` with stderr kept: retries 403/429/5xx with backoff (waiting for the rate-limit reset when it is exhausted),
    up to MAX_WAIT seconds in all; a non-retryable failure or a spent budget is returned for the caller to report."""
    waited, delay, tries = 0.0, 5.0, 0
    while True:
        tries += 1
        r = subprocess.run(["gh", "api", path, *args], stdout=stdout if stdout is not None else subprocess.PIPE,
                           stderr=subprocess.PIPE, text=stdout is None)
        if r.returncode == 0:
            return r
        err = r.stderr if isinstance(r.stderr, str) else r.stderr.decode("utf-8", "replace")
        r.stderr = err.strip()
        status = _http_status(err)
        if status is not None and status not in RETRY_STATUS:
            return r
        limit_info, reset_wait = _rate_limit_wait()
        wait = reset_wait if reset_wait is not None else delay
        print(f"  gh api {path} {what}failed (HTTP {status or '?'}): {r.stderr.splitlines()[-1] if r.stderr else 'no message'}; "
              f"{limit_info}")
        if waited + wait > MAX_WAIT or (reset_wait is None and tries >= 5):
            r.stderr += f"\n[{limit_info}; gave up after waiting {waited:.0f}s, RAW_DATA_MAX_WAIT={MAX_WAIT}]"
            return r
        print(f"  retrying in {wait:.0f}s")
        if stdout is not None:
            stdout.seek(0)
            stdout.truncate()
        time.sleep(wait)
        waited += wait
        delay = min(delay * 3, 120)


def _fail(msg: str, r: subprocess.CompletedProcess) -> None:
    sys.exit(f"{msg}\n  exit {r.returncode}, HTTP {_http_status(r.stderr) or '?'}; gh said:\n    "
             + (r.stderr or "(nothing)").replace("\n", "\n    "))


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


def _download_by_manifest(repo: str, dest: Path, skip: list[str] | None = None) -> bool:
    """Fallback with no API calls, for when the token's quota is spent: read the release's manifest.json from its public
    download URL, then fetch `name.gz`, or its `name.gz.partNN` chunks until the first 404 (public repo only)."""
    base = f"https://github.com/{repo}/releases/download/raw-data/"
    if not _fetch(base + "manifest.json", dest / "manifest.json"):
        return False
    import fnmatch
    for name in json.loads((dest / "manifest.json").read_text(encoding="utf-8")):
        if any(fnmatch.fnmatch(n, g) for n in (name, name + ".gz") for g in skip or []):
            continue
        if _fetch(base + name + ".gz", dest / (name + ".gz")):
            continue
        n = 0
        while _fetch(base + f"{name}.gz.part{n:02d}", dest / f"{name}.gz.part{n:02d}"):
            n += 1
        if n == 0:
            print(f"  {name}: in the manifest but not in the release", file=sys.stderr, flush=True)
            return False
    return True


def download_release(dest: Path | None = None, skip: list[str] | None = None) -> Path:
    """Fetch the `raw-data` release of this repo (needs `gh`, logged in or GH_TOKEN).

    dest: a folder kept between runs (eval-match.yml caches it); assets whose id matches the one recorded there are reused,
    so a warm cache costs one API call instead of ~90. Default: a fresh temp folder.
    skip: fnmatch globs of asset names to leave out (eval-match skips the ~580 MB `overture_addresses.*` chunks, borders and
    census polygons it does not read: fewer REST calls on a cold cache and a smaller cache); skipped files are also dropped from dest.
    """
    import fnmatch
    import tempfile
    repo = os.environ.get("GITHUB_REPOSITORY", "abov/racketconnect")
    dest = Path(dest) if dest else Path(tempfile.mkdtemp(prefix="raw-data-"))
    dest.mkdir(parents=True, exist_ok=True)
    print(f"downloading the raw-data release of {repo} -> {dest}")
    # REST only: `gh release download` goes through GraphQL, which Claude Code sessions block (403). Assets come with the release
    # object (up to 100 per release), each fetched by id as an octet stream.
    r = gh_api(f"repos/{repo}/releases/tags/raw-data", "--jq", r'.assets[] | "\(.id) \(.name)"', what="(release) ")
    if r.returncode != 0 and _http_status(r.stderr) != 404:
        import tempfile as _t
        alt = Path(_t.mkdtemp(prefix="raw-data-direct-"))
        print(f"  API unavailable; trying the public download URLs (manifest.json) -> {alt}", flush=True)
        try:
            if _download_by_manifest(repo, alt, skip):
                return alt
        except Exception as e:
            print(f"  direct download failed too: {e}", file=sys.stderr, flush=True)
    if r.returncode != 0:
        if _http_status(r.stderr) == 404:
            _fail(f"raw-data release not found in {repo}: run `make push-data ARGS=--push` once from the checkout that holds "
                  "data/raw, or pass --data-repo PATH", r)
        _fail(f"could not read the raw-data release of {repo} (the release itself may be fine: a 403/429 is usually the "
              "token's API rate limit or permissions, not missing data; do NOT re-push data)", r)
    assets = [ln.split(" ", 1) for ln in r.stdout.splitlines() if " " in ln]
    if not any(".gz" in n for _, n in assets):
        sys.exit(f"raw-data release of {repo} has no .gz assets ({len(assets)} assets): refresh it with "
                 "`make push-data ARGS=--push`")
    total = len(assets)
    assets = [(aid, n) for aid, n in assets if not any(fnmatch.fnmatch(n, g) for g in skip or [])]
    ids_file = dest / ".asset_ids.json"
    have = json.loads(ids_file.read_text()) if ids_file.exists() else {}
    keep = {n for _, n in assets} | {ids_file.name}
    for stale in dest.iterdir():   # assets dropped from the release must not be unpacked from an old cache
        if stale.name not in keep:
            stale.unlink()
    fetched = 0
    for aid, name in assets:
        if have.get(name) == aid and (dest / name).exists():
            continue
        have.pop(name, None)
        with open(dest / name, "wb") as f:
            r = gh_api(f"repos/{repo}/releases/assets/{aid}", "-H", "Accept: application/octet-stream", stdout=f,
                       what=f"(asset {name}) ")
        if r.returncode != 0:
            (dest / name).unlink(missing_ok=True)
            ids_file.write_text(json.dumps(have))
            _fail(f"could not download asset {name} of the raw-data release of {repo} (release exists; not a data problem)", r)
        have[name] = aid
        fetched += 1
    ids_file.write_text(json.dumps(have))
    print(f"  {len(assets)} assets: {fetched} downloaded, {len(assets) - fetched} reused from {dest}"
          + (f"; {total - len(assets)} skipped ({', '.join(skip)})" if skip else ""))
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
    ap.add_argument("--release-dir", default=os.environ.get("RAW_DATA_RELEASE_DIR"),
                    help="keep downloaded release assets here and reuse unchanged ones (CI cache); default: temp folder")
    ap.add_argument("--skip", action="append", default=[], metavar="GLOB",
                    help="release asset names not to download (fnmatch glob, repeatable), e.g. 'overture_addresses.*'")
    a = ap.parse_args()

    src, dest = find_data_repo(a.data_repo, a.release_dir, a.skip), raw_dir()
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
