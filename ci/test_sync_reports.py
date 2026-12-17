"""Offline test for ci/sync_reports.py (no network): runs the fixture CSV through the real import code against a throwaway copy of
the seed headers and checks what lands where. Run: python ci/test_sync_reports.py"""
import csv, shutil, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "ci"))
import sync_reports as sr  # noqa: E402
ip = sr.ip

tmp = Path(tempfile.mkdtemp())
try:
    for name in sr.SEED_FILES:   # headers only: the test owns the rows
        header = (ip.SEEDS / name).read_text(encoding="utf-8").splitlines()[0]
        (tmp / name).write_text(header + "\n", encoding="utf-8")
    ip.mv.folder(tmp).mkdir()   # manual_venues: an empty folder; the first appended row creates its region file
    (tmp / "all_racquet.csv").write_text("sport\nPickleball\nTennis\n", encoding="utf-8")
    (tmp / "sport_aliases.csv").write_text("alias,sport\n", encoding="utf-8")
    ip.SEEDS, ip.VENUES_JSON = tmp, ROOT / "ci" / "fixtures" / "reports_venues.json"

    rows = list(csv.DictReader((ROOT / "ci" / "fixtures" / "reports_approved.csv").open(newline="", encoding="utf-8")))
    assert sr.import_rows(rows) == (3, 0, 2)          # 1 report on a pin + 2 leads; the email/phone row and the http link are rejected
    assert sr.import_rows(rows) == (0, 3, 2)          # second run: nothing is added twice

    def seed(name):
        return list(csv.DictReader((tmp / name).open(newline="", encoding="utf-8")))

    mv = ip.mv.rows(tmp)
    assert len(mv) == 1 and mv[0]["sport"] == "Pickleball" and mv[0]["confirmation"] == "reported", mv
    assert mv[0]["confirmed_on"] == "2025-10-01" and "courtfan" in mv[0]["evidence"], mv[0]
    assert "https://example.org/parks/test-park" in mv[0]["evidence"]
    vc = seed("venue_confirmations.csv")
    assert len(vc) == 1 and vc[0]["confirmed_by"].startswith("form:") and vc[0]["method"] == "reported", vc
    assert len(seed("venue_leads.csv")) == 2
    assert "@" not in "".join(r["evidence"] for r in mv) and "555" not in ip.mv.text(tmp)
    # hitting-wall reports: the "how many walls?" answer must reach the lead; a missing answer is rejected
    wall_row = {"Timestamp": "10/02/2025 09:00:00", "Venue name": "Test Park", "City": "Testville", "What are you reporting?": "A hitting wall to add (backboard or handball wall)",
                "Date you saw it": "10/01/2025", "What did you see?": "Handball wall behind the gym.", sr.WALLS_COLUMN: "Three walls"}
    assert sr.import_rows([wall_row]) == (1, 0, 0)
    lead = seed("venue_leads.csv")[-1]
    assert "[walls: three_wall]" in " ".join(lead.values()), lead
    no_count = dict(wall_row, Timestamp="10/03/2025 09:00:00", **{sr.WALLS_COLUMN: ""})
    assert sr.import_rows([no_count]) == (0, 0, 1)
    # the short form: no city, date or sport; the pin (Map ID) supplies the city and its one sport, the send day is the date
    short = {"Timestamp": "10/04/2025 09:00:00", "Venue name": "Test Park Courts", "Map ID": "aaaaaaaaaa",
             "What are you reporting?": "A racket sport is played here", "What did you see?": "Pickleball nets were up on Saturday."}
    assert sr.import_rows([short]) == (1, 0, 0)
    assert seed("venue_confirmations.csv")[-1]["confirmed_on"] == "2025-10-04"
    other = {"Timestamp": "10/05/2025 09:00:00", "Venue name": "New Courts", "What are you reporting?": "Something else (a new place, an event, anything)",
             "What did you see?": "New padel courts opening on Main St."}
    assert sr.import_rows([other]) == (1, 0, 0)       # a brand-new place needs no city: it becomes a lead
    assert seed("venue_leads.csv")[-1]["name"] == "New Courts"
    print("sync_reports: ok")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
