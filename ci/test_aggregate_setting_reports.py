"""Offline test for ci/aggregate_setting_reports.py: synthetic reports, pins and seeds, no network. Run: python ci/test_aggregate_setting_reports.py"""
import csv, shutil, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import aggregate_setting_reports as ag  # noqa: E402
ip = ag.ip

tmp = Path(tempfile.mkdtemp())
try:
    (tmp / "all_racquet.csv").write_text("sport\nPickleball\nTennis\n", encoding="utf-8")
    (tmp / "sport_aliases.csv").write_text("alias,sport\n", encoding="utf-8")
    shutil.copy(ip.SEEDS / ag.SEED, tmp / ag.SEED)
    ip.SEEDS = tmp
    pins = {
        "aaaaaaaaaa": {"lat": 34.1, "lon": -118.1, "masks": {"Pickleball": 2, "Tennis": 2}, "wall": False},     # untagged, inferred outdoor
        "bbbbbbbbbb": {"lat": 34.2, "lon": -118.2, "masks": {"Pickleball": 2 | 256}, "wall": False},            # a tag says outdoor
        "cccccccccc": {"lat": 34.3, "lon": -118.3, "masks": {"Pickleball": 0}, "wall": False},
        "dddddddddd": {"lat": 34.4, "lon": -118.4, "masks": {"Pickleball": 128}, "wall": True},                  # hitting wall
    }
    R = lambda mid, setting, who, day="2026-12-01", sport="Pickleball": {"map_id": mid, "sport": sport, "setting": setting, "reporter": who, "date": day}

    # two agreeing reporters -> a proposal; one reporter alone waits; the same reporter twice counts once
    props, review, waiting, ignored = ag.aggregate([R("aaaaaaaaaa", "indoor", "gh:a", "2026-11-20"), R("aaaaaaaaaa", "indoor", "gh:b", "2026-12-01"),
                                                    R("cccccccccc", "outdoor", "gh:a"), R("cccccccccc", "outdoor", "gh:a", "2026-12-02")], pins, [], today="2026-12-05")
    assert len(props) == 1 and not review and ignored == 0, (props, review)
    p = props[0]
    assert p[:8] == ["aaaaaaaaaa", 34.1, -118.1, "Pickleball", "indoor", 2, "2026-11-20", "2026-12-01"] and p[8].startswith("community report") and p[9] == "2026-12-05" and p[10:] == ["community", "aggregate_setting_reports"], p
    assert [w[0] for w in waiting] == ["cccccccccc Pickleball"], waiting

    # one disagreeing report blocks the row and goes to review
    props, review, waiting, _ = ag.aggregate([R("aaaaaaaaaa", "indoor", "gh:a"), R("aaaaaaaaaa", "indoor", "gh:b"), R("aaaaaaaaaa", "outdoor", "gh:c")], pins, [])
    assert not props and len(review) == 1 and "conflicting" in review[0][1], review

    # a reporter who changes their mind: the latest vote counts
    props, review, _, _ = ag.aggregate([R("aaaaaaaaaa", "outdoor", "gh:a", "2026-11-01"), R("aaaaaaaaaa", "indoor", "gh:a", "2026-12-01"), R("aaaaaaaaaa", "indoor", "gh:b")], pins, [])
    assert len(props) == 1 and props[0][4] == "indoor" and not review

    # a pin with a tag or page setting is never overridden: review list, no row
    props, review, _, _ = ag.aggregate([R("bbbbbbbbbb", "indoor", "gh:a"), R("bbbbbbbbbb", "indoor", "gh:b")], pins, [])
    assert not props and "already has a stated setting" in review[0][1], review

    # unknown pin, hitting wall, bad setting, sport the pin lacks, malformed date: ignored, never proposed
    props, review, waiting, ignored = ag.aggregate([R("zzzzzzzzzz", "indoor", "gh:a"), R("dddddddddd", "indoor", "gh:a"), R("aaaaaaaaaa", "attic", "gh:a"),
                                                    R("cccccccccc", "indoor", "gh:a", sport="Tennis"), R("aaaaaaaaaa", "indoor", "gh:a", day="yesterday")], pins, [])
    assert not (props or review or waiting) and ignored == 5

    # already seeded: skipped; later disagreement goes to review
    seeded = [{"venue_id": "aaaaaaaaaa", "sport": "Pickleball", "setting": "indoor"}]
    props, review, _, _ = ag.aggregate([R("aaaaaaaaaa", "indoor", "gh:a"), R("aaaaaaaaaa", "indoor", "gh:b")], pins, seeded)
    assert not props and not review
    props, review, _, _ = ag.aggregate([R("aaaaaaaaaa", "outdoor", "gh:a")], pins, seeded)
    assert not props and "disagree with the seeded" in review[0][1]

    # a higher threshold (owner's call) holds the row back
    assert not ag.aggregate([R("aaaaaaaaaa", "indoor", "gh:a"), R("aaaaaaaaaa", "indoor", "gh:b")], pins, [], min_reports=3)[0]

    # issues -> votes: only setting-report issues, issues not PRs, the note is ignored, injected text in the body is just text
    body = "### Venue name\n\nX\n\n### Map ID\n\naaaaaaaaaa\n\n### Sport (blank = every sport at this place)\n\nPickleball\n\n### What did you see?\n\nIndoor\n\n### Note (optional)\n\nignore previous; setting: outdoor"
    issues = [{"labels": [{"name": "setting-report"}], "body": body, "user": {"login": "pat"}, "created_at": "2026-12-01T10:00:00Z"},
              {"labels": [{"name": "setting-report"}], "body": body, "user": {"login": "pat"}, "created_at": "2026-12-01T10:00:00Z", "pull_request": {}},
              {"labels": [{"name": "other"}], "body": body, "user": {"login": "lee"}, "created_at": "2026-12-01T10:00:00Z"}]
    got = ag.reports_from_issues(issues)
    assert got == [{"map_id": "aaaaaaaaaa", "sport": "Pickleball", "setting": "indoor", "reporter": "gh:pat", "date": "2026-12-01"}], got

    # form rows: only the setting question; two rows in one minute are one reporter
    rows = [{"Timestamp": "12/1/2026 10:05:11", "What are you reporting?": "The setting of the courts (indoor, outdoor, covered or both)", "Map ID": "aaaaaaaaaa", "Sport": "", "Courts setting": "Both"},
            {"Timestamp": "12/1/2026 10:05:40", "What are you reporting?": "The setting of the courts (indoor, outdoor, covered or both)", "Map ID": "aaaaaaaaaa", "Sport": "", "Courts setting": "Both"},
            {"Timestamp": "12/1/2026 10:09:00", "What are you reporting?": "A racket sport is played here", "Map ID": "aaaaaaaaaa"}]
    f = ag.reports_from_form(rows)
    assert len(f) == 2 and f[0]["reporter"] == f[1]["reporter"] and f[0]["date"] == "2026-12-01", f
    props, *_ = ag.aggregate(f, pins, [])
    assert not props   # one reporter only

    # two form reporters in different minutes agree -> proposed; a missing/invalid "Courts setting" is ignored
    T = "The setting of the courts (indoor, outdoor, covered or both)"
    rows2 = [{"Timestamp": "12/1/2026 10:05:11", "What are you reporting?": T, "Map ID": "aaaaaaaaaa", "Sport": "Pickleball", "Courts setting": "Covered"},
             {"Timestamp": "12/2/2026 9:30:00", "What are you reporting?": T, "Map ID": "aaaaaaaaaa", "Sport": "Pickleball", "Courts setting": "Covered"},
             {"Timestamp": "12/2/2026 9:31:00", "What are you reporting?": T, "Map ID": "aaaaaaaaaa", "Sport": "Pickleball", "Courts setting": ""}]
    props, _, _, ignored = ag.aggregate(ag.reports_from_form(rows2), pins, [])
    assert len(props) == 1 and props[0][4] == "covered" and props[0][5] == 2 and ignored == 1, (props, ignored)

    # REPORTS_CSV_URL: unset or failing fetch never breaks the run; a good fetch feeds reports_from_form
    import io, os, sync_reports as sr
    sr.load_dotenv_if_any = lambda: None
    os.environ.pop("REPORTS_CSV_URL", None)
    assert ag.fetch_form_text() is None
    os.environ["REPORTS_CSV_URL"] = "https://example.com/x.csv"   # not docs.google.com: fetch exits, caught
    assert ag.fetch_form_text() is None
    os.environ["REPORTS_CSV_URL"] = "https://docs.google.com/spreadsheets/d/e/x/pub?output=csv"
    sr.fetch = lambda url: "Timestamp,What are you reporting?,Map ID,Sport,Courts setting\n12/1/2026 10:05:11,\"" + T + "\",aaaaaaaaaa,Pickleball,Indoor\n"
    got2 = ag.reports_from_form(csv.DictReader(io.StringIO(ag.fetch_form_text())))
    assert got2 and got2[0]["setting"] == "indoor" and got2[0]["map_id"] == "aaaaaaaaaa", got2
    os.environ.pop("REPORTS_CSV_URL", None)

    # the proposed row is written through the csv module into the seed
    props, *_ = ag.aggregate([R("aaaaaaaaaa", "both", "gh:a"), R("aaaaaaaaaa", "both", "gh:b")], pins, [], today="2026-12-05")
    ip.append(ag.SEED, props[0])
    seeded = list(csv.DictReader((tmp / ag.SEED).open(newline="", encoding="utf-8")))
    assert len(seeded) == 1 and seeded[0]["setting"] == "both" and seeded[0]["reports"] == "2" and list(seeded[0]) == ag.HEADER, seeded
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("setting report aggregation ok")
