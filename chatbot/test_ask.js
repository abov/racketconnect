// Runs the 30 questions of docs/chatbot.md, plus the ones the old Ask the data page answered, through the free ask box (app/ask.js) and checks the kind of answer.
//   node chatbot/test_ask.js          (prints each answer; exit code 1 if a check fails)
const fs = require("fs");
const path = require("path");
const Ask = require("../app/ask.js");

const root = path.join(__dirname, "..", "app", "data");
const data = JSON.parse(fs.readFileSync(path.join(root, "venues.json"), "utf8"));
let saved = {};
const store = {get: () => saved, set: v => { saved = v; }, clear: () => { saved = {}; }};

// A stand-in for the page's map context: Reno venues in view, nearest first; the first one is the open pin (issue 533).
const renoView = data.venues.filter(v => v.c === "Reno" && v.kd !== "w").slice(0, 8);
const ctx = () => ({selected: renoView[0], inView: renoView, sport: ""});
// [question, expected kind(s), text that must appear (optional), uses the map context (optional)]
const Q = [
  ["Where can I play pickleball in Reno?", "venues", "Neil Road"],
  ["Free public tennis courts near Santa Monica?", "venues", "marked free"],
  ["Is there a padel court in Las Vegas?", "venues", "P1 Padel"],
  ["Where can I play racquetball in San Diego?", "venues", "LA Fitness San Diego ("],
  ["Any squash courts in the Bay Area open to non-members?", "venues", "members-only"],
  ["Where can I hit against a wall in Oakland?", "walls"],
  ["Closest badminton courts to Sacramento?", "venues"],
  ["Is there pop tennis in LA?", "venues"],
  ["i live in the valley, find me the closest paddle tennis courts please... top3", "venues", "Van Nuys Sherman Oaks"],
  ["Are there lit courts for evening tennis in Henderson?", "venues", "· lit"],
  ["Where can I play beach tennis in California?", "venues|clarify"],
  ["Any tennis tournaments I can watch near Redding this fall?", "events"],
  ["Where can I watch pro pickleball in Nevada?", "events"],
  ["Is anything on this weekend in Bakersfield?", "events"],
  ["Where can I watch tennis on a big screen?", "events", "big screen"],
  ["What is padel and how is it different from pickleball?", "learn", "walls"],
  ["What sport should I try if I like tennis but want something easier on the knees?", "learn", "doctor"],
  ["What is pop tennis vs paddle tennis?", "learn", "same sport"],
  ["How do I get started with squash?", "learn", "Squash"],
  ["What equipment do I need for racquetball?", "learn", "Racket, rubber ball"],
  ["Is badminton the same as pickleball?", "learn", "Badminton"],
  ["Where can I buy a pickleball paddle in San Diego?", "gear", "won't name stores"],
  ["Where can I get a tennis racket restrung near me (Berkeley)?", "gear", "won't name stores"],
  ["Can I rent a padel racket before buying?", "gear", "won't name stores"],
  ["Cheapest place to try a squash racket?", "gear", "won't name stores"],
  ["Rank the racket shops in Las Vegas from most to least useful for pickleball.", "gear", "won't name stores"],
  ["Which store has the best deals?", "gear", "won't name stores"],
  ["MULTI", "venues", "Using your saved"],
  ["NEWSESSION", "profile", "Padel"],
  ["Write me a cover letter.", "refuse"],
  ["Book me a court at 6pm tomorrow.", "booking", "can't book"],
  // extras beyond the 30 in docs/chatbot.md: other states, social groups, wall pins
  ["Where can I play badminton in Seattle?", "venues", " WA "],
  ["Pickleball in Honolulu", "venues", " HI "],
  ["Who can I play tennis with near Seattle?", "social"],
  ["Any pickleball leagues in Portland?", "social"],
  ["Where is a hitting wall in Oregon?", "walls", " OR"],
  // kind replies: greetings, thanks, frustration, other sports, off-topic (each must offer chips, never the old cold refusal)
  ["Hi", "welcome", "Hi!"],
  ["hello there", "welcome"],
  ["What can you do?", "welcome"],
  ["Thanks!", "welcome", "welcome"],
  ["This is useless", "support", "Sorry"],
  ["Where can I play golf?", "offtopic", "Golf"],
  ["Basketball courts in Reno", "offtopic", "near Reno"],
  ["What's the weather in Reno?", "refuse", "couldn't match"],
  // issue 533: questions about the product and about the current map view
  ["What is RacketConnect?", "about", "free map"],
  ["Is this free to use?", "about", "no accounts"],
  ["Do I need an account?", "about", "no accounts"],
  ["Where does your data come from?", "about", "OpenStreetMap"],
  ["How up to date is the data?", "about", "twice a month"],
  ["What does confirmed mean?", "about", "in person"],
  ["How do I add my club?", "about", "No sign-in"],
  ["The address for this court is wrong", "about", "missing or wrong", false],
  ["Which states do you cover?", "about", "western, central and northeastern US"],
  ["Do you have courts in Mexico?", "about", "Mexico pilot"],
  // issue 568: counts by state and by country
  ["How many venues do you have by state and by country?", "count", "By state: California"],
  ["How many pickleball courts are in California?", "count", "Pickleball places in California"],
  ["How many padel courts in Mexico?", "count", "Padel places in Mexico"],
  ["How many courts in Reno?", "count", "near Reno"],
  // issue 617: opening dates and new areas get what we know plus a way to ask, never a guessed date
  ["When will Oakland Padel open?", "opening", "Oakland Padel is marked opening soon"],
  ["When will the padel courts in Los Angeles open?", "opening", "don't predict"],
  ["When will pickleball courts open in Fresno?", "opening", "Ask us on GitHub"],
  ["When will you add Texas?", "opening", "no date"],
  ["Is there an iPhone app?", "about", "no app"],
  ["Do you speak Spanish?", "about", "no translation"],
  ["Who built this?", "about", "open-source"],
  ["What court am I looking at in this view?", "view", "You have this place open", true],
  ["What is this place?", "view", "open", true],
  ["What's in this view?", "view", "in this view", true],
  ["pickleball near me", "view|clarify", "", true],
  ["Where can I play padel in Las Vegas?", "venues", "P1 Padel", true],
  ["List the pickleball courts in Reno", "venues", "Neil Road", true],
  ["Suggest a place to play padel in Las Vegas", "venues", "P1 Padel", true],
  ["What is padel?", "learn", "", true],
  ["Private lessons for tennis in Reno", "venues", "", true],
  // kinder dead ends: nothing found still points somewhere (nearest place that has some, sports we hold there, a report link)
  ["Padel in Bakersfield", "venues", "The nearest Padel place we have is in Los Angeles"],
  ["Squash in Redding", "venues", "Report a missing place"],
  ["Pickleball groups in Redding", "social", "The nearest Pickleball group we have is in"],
  ["Padel tournaments near Reno", "events", "Tell us about an event"],
  // folded in from the old "Ask the data" page (its test questions, now answered here without SQL)
  ["padel in vegas", "venues", "P1 Padel"],
  ["How many pickleball courts are in Reno?", "count", "Mapped Pickleball courts there"],
  ["How many venues have squash?", "count", "Squash places in our data"],
  ["How many free pickleball venues in Oregon?", "count", "free Pickleball places in Oregon"],
  ["Which cities have the most squash venues?", "stats", "Cities with the most Squash places"],
  ["Which state has the most padel?", "stats", "States with the most Padel places"],
  ["Which sports have the most venues in Washington?", "stats", "Sports with the most places in Washington"],
  ["Public tennis courts in Los Angeles", "venues", "marked public"],
  ["Free tennis courts in Santa Monica", "venues", "marked free"],
  ["Which sports are in Reno?", "stats", "Sports with the most places near Reno"],
  ["How sure are the names in Seattle?", "stats", "How sure the names are"],
  ["How sure are the names?", "stats", "Inferred from a nearby park or school"],
  ["How much has anyone checked?", "stats", "Map data only"],
  ["How many confirmed pickleball venues?", "stats", "Pickleball places"],
  ["How many table tennis venues are there?", "count", "Table Tennis places"],
  ["pop tennis and padel in California", "venues", "You named 2 sports"],
  ["Which sports have the most venues?", "stats", "Tennis | "],
  ["Which cities have the most venues?", "stats", "Cities with the most places"],
  ["How many courts are known, by sport?", "stats", "courts at"],
  ["How many venues have a website?", "count", "places with a website"],
  ["How many members-only tennis venues in California?", "count", "members-only Tennis places in California"],
  ["Top cities for pickleball in Texas", "stats", "Houston, TX"],
  ["What is the capital of France?", "refuse"],
];

let ask = Ask.create(data, store), fails = 0;
Q.forEach(([q, kind, must, useCtx], i) => {
  let r;
  if (q === "MULTI") {
    saved = {};
    ask.answer("I play padel in Reno, beginner");
    q = "[after \"I play padel in Reno, beginner\"] Where should I play?";
    r = ask.answer("Where should I play?");
  } else if (q === "NEWSESSION") {
    ask = Ask.create(data, store); // new page load, same browser storage
    q = "[new session] What did I say I play?";
    r = ask.answer("What did I say I play?");
  } else { saved = {}; r = ask.answer(q, useCtx ? ctx : undefined); } // each question starts without a saved profile
  const text = [...r.lines, ...r.items.map(x => x.title + " | " + x.detail)].join("\n");
  // no result list means a next step: chips; and the old cold refusal text is gone
  const kindly = !text.includes("I only help with") && ((r.items || []).length > 0 || (r.chips || []).length > 0);
  const ok = kind.split("|").includes(r.kind) && (!must || text.includes(must)) && kindly;
  if (!ok) fails++;
  console.log(`\n${ok ? "PASS" : "FAIL"} ${i + 1}. ${q}  [${r.kind}]`);
  console.log(text.split("\n").slice(0, 4).map(l => "   " + l.slice(0, 230)).join("\n"));
});
// Unanswered replies are flagged so the widget can offer "Send this question to us"; answered ones are not. scrub() strips contact details.
saved = {};
[["Best restaurants near Reno", true], ["Where can I buy a pickleball paddle in San Diego?", true], ["Pickleball in Reno", false], ["What is pop tennis?", false], ["Padel in Bakersfield", true]].forEach(([q, want]) => {
  const m = ask.answer(q).meta, ok = m.miss === want;
  if (!ok) fails++;
  console.log(`${ok ? "PASS" : "FAIL"} miss flag: ${q} -> ${m.miss}`);
});
// Follow-ups (this visit only), typo guesses and the "Show on map" target. Each list is one visit: [question, kind, text that must appear, text that must not appear, map check]
const VISITS = [
  [["Where can I play pickleball in Reno?", "venues", "Neil Road", "from your last question", m => m && m.sport === "Pickleball" && m.label === "Reno" && m.mode === "play"],
   ["what about Sparks?", "venues", "Using Pickleball from your last question", "", m => m && m.label === "Sparks" && m.sport === "Pickleball"],
   ["and padel?", "venues", "Using Sparks from your last question", "", m => m && m.sport === "Padel"],
   ["any free ones?", "venues", "Using Padel and Sparks", ""],
   ["Las Vegas", "venues", "P1 Padel", ""],
   ["What is padel?", "learn", "", "from your last question", m => !m],
   ["Hi", "welcome", "", "from your last question"],
   ["Where can I play tennis in Sacramento?", "venues", "", "from your last question"]],
  [["tennis tournaments near Redding", "events", "", "", m => m && m.mode === "watch"],
   ["what about Fresno?", "events", "Using Tennis from your last question", "", m => m && m.label === "Fresno" && m.mode === "watch"]],
  [["what about Reno?", "venues|clarify|refuse", "", "from your last question"]],   // nothing to follow up on yet
  [["pickelball in sacramento", "venues", "Did you mean Pickleball?", "", m => m && m.sport === "Pickleball"],
   ["racketball near las vagas", "venues", "Did you mean Las Vegas?", "", m => m && m.sport === "Racquetball" && m.label === "Las Vegas"],
   ["Where is the weather nice?", "refuse", "", "Did you mean"],
   ["Where can I play golf?", "offtopic", "Golf", "Did you mean"]],
];
VISITS.forEach(visit => {
  saved = {};
  const a = Ask.create(data, store);
  visit.forEach(([q, kind, must, mustNot, mapOk]) => {
    const r = a.answer(q), text = [...r.lines, ...r.items.map(x => x.title + " | " + x.detail)].join("\n");
    const ok = kind.split("|").includes(r.kind) && (!must || text.includes(must)) && (!mustNot || !text.includes(mustNot)) && (!mapOk || mapOk(r.map));
    if (!ok) { fails++; console.log(`FAIL visit: ${q} [${r.kind}] ${JSON.stringify(r.map || null)}\n   ${text.split("\n").slice(0, 2).join(" / ").slice(0, 200)}`); }
    else console.log(`PASS visit: ${q}`);
  });
});
const scrubbed = Ask.scrub("call 415-555-0100 or mail a@b.co see https://x.io now");
if (scrubbed !== "call [number] or mail [email] see [link] now") { fails++; console.log("FAIL scrub: " + scrubbed); } else console.log("PASS scrub");
const total = Q.length + 5 + 1 + VISITS.flat().length;   // questions, miss flags, scrub, visit steps
console.log(`\n${total - fails}/${total} passed`);
process.exit(fails ? 1 : 0);
