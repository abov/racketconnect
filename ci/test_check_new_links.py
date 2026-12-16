"""Offline test of ci/check_new_links.py. Run: python ci/test_check_new_links.py (no dependencies)."""
import json

import check_new_links as c

seed = "venue_key,url,website,evidence\nk,https://www.club.example/a,club2.example,see https://not-a-link-column.example\n"
assert c.seed_links(seed) == {"https://www.club.example/a", "club2.example"}

export = json.dumps({"venues": [{"w": "bare.example/x", "n": "Court: one"}], "gear": [{"u": "https://shop.example"}], "x": ["javascript:alert(1)"]})
assert c.export_links(export) == {"bare.example/x", "https://shop.example", "javascript:alert(1)"}

assert c.host_of("https://WWW.Club.example/a") == c.host_of("club.example/b") == "club.example"
for bad in ("javascript:alert(1)", "ftp://files.example/a", "https://club.example@evil.example/", "http://203.0.113.9/pay",
            "https://[2001:db8::1]/", "http://2130706433/", "https://xn--clb-hoa.example/", "https://clüb.example/", "https://bit.ly/abc"):
    assert c.risk(bad), bad
for good in ("https://club.example/a?b=c", "http://club.example:8080/", "club.example", "https://linktr.ee/club"):
    assert c.risk(good) is None, good

base = {"https://club.example/a", "http://203.0.113.9/old"}
head = base | {"https://club.example/new-page", "https://other.example", "https://bit.ly/x"}
domains, risky = c.compare(base, head, set())
assert domains == ["bit.ly", "other.example"], domains          # a new page on a known site is not a new domain
assert [u for u, _ in risky] == ["https://bit.ly/x"], risky     # a risky link already on main is not reported again
assert c.compare(base, head, {"bit.ly", "other.example"}) == ([], [])
assert c.compare(base, head, {"https://bit.ly/x"}) == (["other.example"], [])   # one checked link clears its link and domain count
print("check_new_links: ok")
