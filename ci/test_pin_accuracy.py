"""Offline test for ci/pin_accuracy.py: synthetic export, no network. Run: python ci/test_pin_accuracy.py"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pin_accuracy as p  # noqa: E402


def pin(i, x, y, r="CA", n="", c="Town", s="o", sports=(0,), **kw):
    return {"i": i, "n": n, "c": c, "r": r, "s": s, "x": x, "y": y, "a": "", "p": [[k, 0, 0] for k in sports], **kw}


def main():
    venues = [
        pin("ok", -118.25, 34.05, n="Echo Park Tennis Courts"),
        pin("vegas", -115.14, 36.17),                         # Las Vegas labelled CA: inside the NV outline
        pin("sea", -125.5, 35.0),                              # far out in the Pacific
        pin("dupa", -122.0, 37.5), pin("dupb", -122.0001, 37.5),   # ~9 m apart
        pin("home", -121.0, 38.0, h=1, a="1 Main St", ai=1),
        pin("homeosm", -121.1, 38.0, h=1, a="2 Main St"),      # address tagged on the court itself: not inferred, not flagged
        pin("padel", -120.0, 36.0, n="Sun Padel Club"),        # name says padel, pin has only tennis
        pin("mesa", -120.1, 36.0, n="Club Tenis de Mesa", sports=(14,)),
        pin("nocity", -119.0, 36.0, c=""),
        pin("manual", -125.5, 35.1, s="m"),                    # hand-added: never sampled or counted
    ]
    sports = [{"n": "Tennis"}] + [{"n": f"x{i}"} for i in range(1, 11)] + [{"n": "Padel"}, {"n": "x12"}, {"n": "x13"}, {"n": "Table Tennis"}]
    with tempfile.TemporaryDirectory() as d:
        vp, cp = Path(d) / "venues.json", Path(d) / "changes.json"
        vp.write_text(json.dumps({"venues": venues, "sports": sports}))
        cp.write_text(json.dumps({"changes": [{"k": "venue_new", "i": "padel"}]}))
        rep, missing = p.run(vp, cp, None, 3, "t")
        again, _ = p.run(vp, cp, None, 3, "t")
    ca = rep["CA"]
    assert ca["automatic"] == 10 and ca["new"] == 1, ca
    assert ca["counts"] == {"border": 1, "offshore": 1, "dupe": 2, "home": 1, "sport": 1, "city": 1}, ca["counts"]
    assert ca["sample"][0][0]["i"] == "padel", "new pins are sampled first"
    assert [s[0]["i"] for s in ca["sample"]] == [s[0]["i"] for s in again["CA"]["sample"]], "same seed, same sample"
    assert "NV" in missing and "CA" not in missing
    assert "| CA |" in p.markdown(rep, missing, "t")
    print("pin_accuracy ok")


if __name__ == "__main__":
    main()
