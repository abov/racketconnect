// Frozen English-only zeroLines/showText from app/start.html before ADR 0072 converted them: ci/test_i18n.js proves the I18n versions give identical output.
function zeroLines(z, sp) {
  const m = mode(), sc = scopeNow(), ppl = sc === "set.players", s = sp.trim(), gap = s ? " " : "", num = x => x.toLocaleString("en-US");
  const within = ppl ? ["No ", s, gap + "groups within " + miNow() + " miles"] : ["None within " + miNow() + " miles", "", ""], A1 = !exact() ? "" : z.n === 1 ? "the 1 " : "all " + num(z.n || 0) + " ";
  const noun = m === "watch" ? ["tournament", "tournaments"] : m === "experiences" ? ["experience", "experiences"] : sc === "join" ? ["place to join in", "places to join in"] : ["place", "places"];
  if (z.k === "venue") return [within, ["Closest: ", z.v.n, ", about " + num(z.mi) + " mi"]];
  if (z.k === "wide") {   // wider, said plainly: the distance now used, or that it is everything further away
    if (ppl) return [within, [z.mi ? "Show groups within " + z.mi + " mi" : "Show the nearest groups", "", ""]];   // only reached when no app lists the sport
    const N = exact() && z.n ? num(z.n) + " " : "";
    if (z.mi) return [within, [N ? "Show " + N + "within " + z.mi + " miles" : "Show what is within " + z.mi + " miles", "", ""]];
    return [within, N ? ["Show " + A1, s, gap + noun[z.n === 1 ? 0 : 1]] : ["Show what is further away", "", ""]];
  }
  if (z.k === "all") return [within, ["Show " + (A1 || "all "), s, gap + noun[z.n === 1 && A1 ? 0 : 1]]];
  if (ppl) return [["No ", s, gap + "player apps or groups listed yet"], ["Show the map", "", ""]];
  return [["No ", s, gap + noun[1] + (z.narrowed || (m === "play" && sc !== "set.book" && sc !== "join") ? " match this yet" : " listed yet")], ["Show the map", "", ""]];
}
function showText(c, z) {
  if (view) return "Open the closest " + view.sport + " venue";
  const sc = scopeNow(), node = Scope.find(sc), sp = has("sport") && !wall() && A.s.length === 1 ? A.s[0].toLowerCase() + " " : "";
  const n = c ? c.n : 0, N = !c || !exact() || (!n && !z && mode() === "play") ? "" : n.toLocaleString("en-US") + " ", one = N && n === 1;   // series but no place in range: no "0 places"
  if (!node) return "Show the map";
  if (z) return zeroLines(z, sp).map(l => l.join("")).join(". ");   // zero: say so, then the wider search, the closest place, or that nothing is listed; never a far place as a nearby one
  if (sc === "set.book") return "Show " + N + (one ? "place" : "places") + " to play" + (sp ? " " + sp.trim() : "");
  if (sc === "set.players") {   // the apps first (owner 2026-12-17): the number is the apps the map's players box lists for the sport
    const pc = peopleFor(A.s.length ? A.s : null), who = sp + "players";
    if (!pc) return "Show ways to find " + who;
    return pc.apps ? "Show " + pc.apps + (pc.apps === 1 ? " app that matches " : " apps that match ") + who : "Show " + sp + "groups and open play";
  }
  if (mode() === "watch") return "Show " + N + sp + (one ? "tournament" : "tournaments");
  if (mode() === "experiences") return "Show " + N + sp + (one ? "experience" : "experiences");
  if (sc === "join") return N ? "Show " + N + sp + (one ? "place" : "places") + " to join in" : "Show " + sp + "things to join";
  return "Show " + (node.short || node.label.toLowerCase()) + (N ? " (" + N + (one ? "place" : "places") + ")" : "");
}
