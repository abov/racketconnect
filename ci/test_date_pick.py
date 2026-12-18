"""Offline test of the date picker's pure logic (app/date-pick.js, app/open-play.js date-to-instant; ADR 0047 slice 1).
    python ci/test_date_pick.py"""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
js = r"""
const D = require(process.argv[1] + "/app/date-pick.js"), P = require(process.argv[1] + "/app/open-play.js"), assert = require("assert"), d = s => new Date(s);
const LA = "America/Los_Angeles", NY = "America/New_York", AZ = "America/Phoenix";
// Wed 2026-12-09 noon in LA
const wed = d("2026-12-09T20:00:00Z"), sat = d("2026-12-12T20:00:00Z"), sun = d("2026-12-13T20:00:00Z");
// date-to-instant: 3:30 pm on 12 Dec is 23:30Z in LA (PST), 20:30Z in NY (EST is -5 => 20:30Z)
assert.strictEqual(P.instantOn("2026-12-12", 930, LA).toISOString(), "2026-12-12T23:30:00.000Z");
assert.strictEqual(P.instantOn("2026-12-12", 930, NY).toISOString(), "2026-12-12T20:30:00.000Z");
assert.strictEqual(P.instantOn("2026-07-01", 0, LA).toISOString(), "2026-07-01T07:00:00.000Z");   // daylight saving
assert.strictEqual(P.instantOn("nope", 0, LA), null); assert.strictEqual(P.instantOn("2026-12-12", 0, "Not/AZone"), null);
assert.deepStrictEqual(P.localDate(LA, d("2026-12-10T07:30:00Z")), {iso: "2026-12-09", day: 2});
// weekend (ruling 3): next Sat+Sun on the place's own clock; on Sat or Sun the current weekend from today
assert.deepStrictEqual(D.weekendDates(LA, wed), ["2026-12-12", "2026-12-13"]);
assert.deepStrictEqual(D.weekendDates(LA, sat), ["2026-12-12", "2026-12-13"]);
assert.deepStrictEqual(D.weekendDates(LA, sun), ["2026-12-13"]);
assert.deepStrictEqual(D.weekendDates(LA, d("2026-12-12T07:30:00Z")), ["2026-12-12", "2026-12-13"]);   // 07:30Z is still Friday 11:30 pm in LA
assert.deepStrictEqual(D.weekendDates("Pacific/Auckland", d("2026-12-12T07:30:00Z")), ["2026-12-12", "2026-12-13"]);   // already Sat 8:30 pm in NZ
assert.deepStrictEqual(D.weekendDates("Pacific/Auckland", d("2026-12-13T07:30:00Z")), ["2026-12-13"]);
// clean (ruling 4): earliest is today, no limit ahead, to >= from, range capped
let p = D.clean({mode: "date", from: "2020-01-01"}, wed, LA); assert.strictEqual(p.from, "2026-12-09");
p = D.clean({mode: "date", from: "2031-05-05"}, wed, LA); assert.strictEqual(p.from, "2031-05-05");
p = D.clean({mode: "range", from: "2026-12-12", to: "2026-12-10"}, wed, LA); assert.strictEqual(p.to, "2026-12-12");
p = D.clean({mode: "range", from: "2026-12-12", to: "2030-01-01"}, wed, LA); assert.strictEqual(D.datesFor(p, LA, wed).length, D.MAX_DAYS);
assert.strictEqual(D.clean({mode: "bogus", time: "25:99", zone: "x"}, wed, LA).mode, "today");
assert.strictEqual(D.clean({mode: "now", time: "10:00"}, wed, LA).time, "");
// links: round trip, and the old at= link still reads
for (const s of ["now.any.me", "today.1530.court", "weekend.0900.me", "2026-12-12.1530.me", "2026-12-12~2026-12-14.any.court"]) assert.strictEqual(D.serialize(D.parse(s, wed, LA)), s, s);
assert.strictEqual(D.parse("garbage", wed, LA), null); assert.strictEqual(D.parse("2026-12-12.2599.me", wed, LA), null);
let o = D.fromLegacyAt("5.1530.me", wed, LA); assert.strictEqual(o.mode, "date"); assert.strictEqual(o.from, "2026-12-12"); assert.strictEqual(o.time, "15:30"); assert.strictEqual(o.zone, "me");
o = D.fromLegacyAt("2.0800.court", wed, LA); assert.strictEqual(o.from, "2026-12-16");   // Wed 8 am has passed at noon: next Wednesday
o = D.fromLegacyAt("2.1800.me", wed, LA); assert.strictEqual(o.from, "2026-12-09");
assert.strictEqual(D.fromLegacyAt("9.1530.me", wed, LA), null);
// venues: Sat 8am-9pm in LA only
const week = [[], [], [], [], [], [[480, 1260]], []], ven = [LA, week];
const pk = (o) => D.clean(o, wed, LA);
assert.deepStrictEqual(D.openDays(ven, pk({mode: "date", from: "2026-12-12"}), LA, wed), ["2026-12-12"]);               // any time that day
assert.deepStrictEqual(D.openDays(ven, pk({mode: "date", from: "2026-12-11"}), LA, wed), []);
assert.deepStrictEqual(D.openDays(ven, pk({mode: "date", from: "2026-12-12", time: "15:30"}), LA, wed), ["2026-12-12"]);
assert.deepStrictEqual(D.openDays(ven, pk({mode: "date", from: "2026-12-12", time: "06:00"}), LA, wed), []);
assert.deepStrictEqual(D.openDays(ven, pk({mode: "range", from: "2026-12-10", to: "2026-12-20", time: "10:00"}), LA, wed), ["2026-12-12", "2026-12-19"]);   // ruling 2: any day; says which
assert.deepStrictEqual(D.openDays(ven, pk({mode: "weekend", time: "10:00"}), LA, wed), ["2026-12-12"]);
// "My time" vs "Each place's time": 11:30 pm in NY on Sat is 8:30 pm in LA (open), 11:30 pm in LA is closed
assert.deepStrictEqual(D.openDays(ven, pk({mode: "date", from: "2026-12-12", time: "23:30", zone: "me"}), NY, wed), ["2026-12-12"]);
assert.deepStrictEqual(D.openDays(ven, pk({mode: "date", from: "2026-12-12", time: "23:30", zone: "court"}), NY, wed), []);
// now and today
assert.deepStrictEqual(D.openDays(ven, pk({mode: "now"}), LA, d("2026-12-12T20:00:00Z")), ["2026-12-12"]);
assert.deepStrictEqual(D.openDays(ven, pk({mode: "now"}), LA, d("2026-12-13T08:00:00Z")), []);   // Sat 12:00am PST... closed
assert.deepStrictEqual(D.openDays(ven, pk({mode: "today"}), LA, sat), ["2026-12-12"]);
assert.deepStrictEqual(D.openDays(null, pk({mode: "today"}), LA, sat), []);
// Phoenix has no daylight saving: its own Saturday is read on its own clock
assert.deepStrictEqual(D.openDays([AZ, week], pk({mode: "date", from: "2027-07-03", time: "12:00", zone: "court"}), LA, wed), ["2027-07-03"]);
// events: dates, no times; unknown start = unk; ranges overlap
const ev = {s: "2026-12-11", e: "2026-12-13", z: LA};
assert.strictEqual(D.eventStatus(ev, pk({mode: "date", from: "2026-12-12"}), LA, wed), "yes");
assert.strictEqual(D.eventStatus(ev, pk({mode: "date", from: "2026-12-14"}), LA, wed), "no");
assert.strictEqual(D.eventStatus(ev, pk({mode: "range", from: "2026-12-13", to: "2026-12-20"}), LA, wed), "yes");
assert.strictEqual(D.eventStatus(ev, pk({mode: "weekend"}), LA, wed), "yes");
assert.strictEqual(D.eventStatus({s: "", z: LA}, pk({mode: "today"}), LA, wed), "unk");
assert.strictEqual(D.eventStatus({s: "2026-12-09", z: LA}, pk({mode: "now"}), LA, wed), "yes");
// social series: weekday mask (Mon = bit 0), with and without start-end times
const satOnly = 1 << 5, noTime = {dw: satOnly, z: LA};
assert.strictEqual(D.socialStatus(noTime, null, pk({mode: "date", from: "2026-12-12"}), LA, wed), "yes");
assert.strictEqual(D.socialStatus(noTime, null, pk({mode: "date", from: "2026-12-13"}), LA, wed), "no");
assert.strictEqual(D.socialStatus(noTime, null, pk({mode: "date", from: "2026-12-12", time: "10:00"}), LA, wed), "unk");   // day fits, time not listed
assert.strictEqual(D.socialStatus(noTime, null, pk({mode: "range", from: "2026-12-10", to: "2026-12-12"}), LA, wed), "yes");
assert.strictEqual(D.socialStatus(noTime, null, pk({mode: "range", from: "2026-12-13", to: "2026-12-15"}), LA, wed), "no");
assert.strictEqual(D.socialStatus({z: LA}, null, pk({mode: "date", from: "2026-12-12"}), LA, wed), "unk");
assert.strictEqual(D.socialStatus({dw: satOnly, z: LA}, ven, pk({mode: "date", from: "2026-12-12", time: "10:00"}), LA, wed), "yes");
assert.strictEqual(D.socialStatus({dw: satOnly, z: LA}, ven, pk({mode: "date", from: "2026-12-12", time: "23:00"}), LA, wed), "no");
// days-only venue (ADR 0053): mask Tue-Sun (bit 1..6), no times; read on the venue's own calendar, the picked time ignored
const tuSu = 0b1111110;
assert.deepStrictEqual(D.maskDays(tuSu, pk({mode: "date", from: "2026-12-12"}), LA, wed), ["2026-12-12"]);   // Sat in mask
assert.deepStrictEqual(D.maskDays(tuSu, pk({mode: "date", from: "2026-12-14"}), LA, wed), []);               // Mon not in mask: closed that day
assert.deepStrictEqual(D.maskDays(tuSu, pk({mode: "date", from: "2026-12-12", time: "06:00"}), LA, wed), ["2026-12-12"]);   // time ignored
assert.deepStrictEqual(D.maskDays(tuSu, pk({mode: "range", from: "2026-12-12", to: "2026-12-15"}), LA, wed), ["2026-12-12", "2026-12-13", "2026-12-15"]);   // names which days
assert.deepStrictEqual(D.maskDays(1, pk({mode: "range", from: "2026-12-10", to: "2026-12-13"}), LA, wed), []);   // Monday only, range without a Monday
assert.deepStrictEqual(D.maskDays(tuSu, pk({mode: "weekend"}), LA, wed), ["2026-12-12", "2026-12-13"]);
assert.deepStrictEqual(D.maskDays(tuSu, pk({mode: "today"}), LA, d("2026-12-14T20:00:00Z")), []);   // Monday noon in LA
assert.deepStrictEqual(D.maskDays(undefined, pk({mode: "today"}), LA, wed), []);   // no days: not a match (the app shows "Days not listed")
assert.deepStrictEqual(D.maskDays(tuSu, pk({mode: "today"}), "Pacific/Auckland", d("2026-12-14T20:00:00Z")), ["2026-12-15"]);   // Tuesday already in NZ: the venue's own clock
assert.strictEqual(D.fmtMask(tuSu), "Tue-Sun"); assert.strictEqual(D.fmtMask(127), "every day"); assert.strictEqual(D.fmtMask(0b0100101), "Mon, Wed, Sat");
assert.strictEqual(D.fmtMask(0b1100001), "Sat-Mon");
// zone and Open now for a days-only venue: weekday on the venue's clock, never "open now"
const H = require(process.argv[1] + "/app/opening-hours.js");
assert.strictEqual(H.zoneFor("CA", 37, -122), LA); assert.strictEqual(H.zoneFor("AZ", 33, -112), AZ); assert.strictEqual(H.zoneFor("", 0, 0), "");
assert.strictEqual(H.dayStatus(tuSu, LA, d("2026-12-14T20:00:00Z")).open, false);   // Monday in LA
assert.strictEqual(H.dayStatus(tuSu, LA, d("2026-12-15T20:00:00Z")).open, true);
assert.strictEqual(H.dayStatus(tuSu, "Pacific/Auckland", d("2026-12-14T20:00:00Z")).open, true);   // Tuesday there
assert.strictEqual(H.dayStatus(undefined, LA, wed), null); assert.strictEqual(H.dayStatus(tuSu, "", wed), null);
assert.strictEqual(H.status(undefined, wed), null);   // no hs: status() has nothing to say, so a days-only venue is never "Open now"
// labels
assert.strictEqual(D.label(pk({mode: "range", from: "2026-12-12", to: "2026-12-14", time: "09:00"})), "Sat 12 Dec to Mon 14 Dec at 09:00");
assert.strictEqual(D.fmtDays(["2026-12-12", "2026-12-19"]), "Sat 12 Dec, Sat 19 Dec");
// days only (owner 2026-12-10): "any" = no day; dayOnly drops the time, reads now as today, keeps dates
const any = D.dayOnly({mode: "any"}, wed, LA); assert.strictEqual(any.mode, "any"); assert.deepStrictEqual(D.datesFor(any, LA, wed), []); assert.strictEqual(D.label(any), "any day");
let dy = D.dayOnly(D.parse("2026-12-12.1530.court", wed, LA), wed, LA); assert.deepStrictEqual([dy.mode, dy.from, dy.time, dy.zone], ["date", "2026-12-12", "", "me"]);
assert.strictEqual(D.dayOnly({mode: "now"}, wed, LA).mode, "today");
assert.strictEqual(D.serialize(dy), "2026-12-12.any.me");
assert.deepStrictEqual(D.openDays(ven, D.dayOnly({mode: "range", from: "2026-12-10", to: "2026-12-20", time: "06:00"}, wed, LA), LA, wed), ["2026-12-12", "2026-12-19"]);   // the time is ignored
assert.strictEqual(D.socialStatus(noTime, null, D.dayOnly({mode: "date", from: "2026-12-12", time: "10:00"}, wed, LA), LA, wed), "yes");   // day listed: a match, no time asked
// camps (owner 2026-12-10): any session overlapping the picked days is a match; no stated dates = unk, never a guess
const camp = {ss: [["2026-12-19", "2026-12-20"], ["2027-01-23", "2027-01-25", "Half-day camp"]]};
assert.strictEqual(D.experienceStatus(camp, D.dayOnly({mode: "date", from: "2026-12-19"}, wed, LA), LA, wed), "yes");
assert.strictEqual(D.experienceStatus(camp, D.dayOnly({mode: "date", from: "2026-12-21"}, wed, LA), LA, wed), "no");
assert.strictEqual(D.experienceStatus(camp, D.dayOnly({mode: "range", from: "2026-12-15", to: "2026-12-19"}, wed, LA), LA, wed), "yes");   // overlaps the first day
assert.strictEqual(D.experienceStatus(camp, D.dayOnly({mode: "range", from: "2027-01-25", to: "2027-01-30"}, wed, LA), LA, wed), "yes");   // overlaps the last day
assert.strictEqual(D.experienceStatus(camp, D.dayOnly({mode: "range", from: "2026-12-21", to: "2027-01-22"}, wed, LA), LA, wed), "no");    // between sessions
assert.strictEqual(D.experienceStatus(camp, D.dayOnly({mode: "weekend"}, wed, LA), LA, wed), "no");   // Sat 12 - Sun 13 Dec
assert.strictEqual(D.experienceStatus(camp, D.dayOnly({mode: "weekend"}, wed, LA), LA, d("2026-12-19T20:00:00Z")), "yes");
assert.strictEqual(D.experienceStatus({}, D.dayOnly({mode: "today"}, wed, LA), LA, wed), "unk");
assert.strictEqual(D.experienceStatus({ss: []}, D.dayOnly({mode: "today"}, wed, LA), LA, wed), "unk");
assert.strictEqual(D.experienceStatus(camp, D.dayOnly({mode: "any"}, wed, LA), LA, wed), "unk");
const cnt = p1 => ({"2026-12-13": 3, "2026-12-20": 1}[p1.from] || 0), nl = D.nearestListed(cnt, D.dayOnly({mode: "date", from: "2026-12-16"}, wed, LA), LA, wed, 60);
assert.deepStrictEqual(nl, {prev: {iso: "2026-12-13", n: 3}, next: {iso: "2026-12-20", n: 1}});
assert.strictEqual(D.nearestListed(() => 0, D.dayOnly({mode: "today"}, wed, LA), LA, wed, 5).next, null);   // nothing near: no button
assert.strictEqual(D.nearestListed(cnt, D.dayOnly({mode: "any"}, wed, LA), LA, wed).next, null);   // no day picked: nothing to offer
console.log("date-pick js ok");
"""
r = subprocess.run(["node", "-e", js, str(ROOT)], capture_output=True, text=True)
print(r.stdout.strip() or r.stderr.strip())
if r.returncode:
    sys.exit(1)
print("date pick tests passed")
