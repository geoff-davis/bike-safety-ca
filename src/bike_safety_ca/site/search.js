// The home page's search (site/build.py: search_index writes search.json): cities, the
// places of the route studies (schools, say) and the streets written on each crash map.
// The index is fetched when the field is first used. Every word typed must begin a word of
// the name; cities come first, then places, then streets. Streets that match alike are
// ordered by the bike crashes at their ranked corners, most first. A street opens its
// city's crash map with the street to find. Enter opens the first match.
(function () {
  var box = document.getElementById("find"),
    list = document.getElementById("found"),
    say = document.getElementById("findsay");
  if (!box || !list || !say) return;
  var MAX = 12,
    index = null,
    asked = null;
  function words(text) {
    return String(text)
      .toLowerCase()
      .normalize("NFD")
      .replace(/[̀-ͯ]/g, "")
      .split(/[^\p{L}\p{N}]+/u)
      .filter(Boolean);
  }
  function entry(n, sub, href, rank, crashes) {
    // Matched on its name and on what follows it (its kind and city), so that the city's
    // name narrows a name found in many; ordered on its name, then its crashes.
    return {
      n: n,
      sub: sub,
      href: href,
      rank: rank,
      c: crashes || 0,
      w: words(n),
      all: words(n + " " + sub),
    };
  }
  function load() {
    if (asked) return asked;
    say.textContent = "Loading the search…";
    asked = fetch("search.json")
      .then(function (r) {
        if (!r.ok) throw new Error(r.status);
        return r.json();
      })
      .then(function (d) {
        var all = [];
        d.cities.forEach(function (c) {
          all.push(entry(c[0], "city", c[1], 0));
        });
        d.places.forEach(function (p) {
          all.push(entry(p[0], p[1] + ", " + p[2] + ": routes map", p[3], 1));
        });
        d.streets.forEach(function (s) {
          s[2].forEach(function (n, i) {
            var c = s[3] ? s[3][i] : 0;
            all.push(entry(n, "street, " + s[0] + " crash map", s[1] + "?find=" + encodeURIComponent(n), 2, c));
          });
        });
        index = all;
        return all;
      });
    asked.catch(function () {
      asked = null;
      say.textContent = "The search could not be loaded. The cities are listed below.";
    });
    return asked;
  }
  function matches(e, q) {
    return q.every(function (p) {
      return e.all.some(function (w) {
        return w.indexOf(p) === 0;
      });
    });
  }
  function show() {
    var q = words(box.value);
    list.textContent = "";
    if (!q.length || !index) {
      say.textContent = "";
      return;
    }
    var got = index.filter(function (e) {
      return matches(e, q);
    });
    // The name exactly as typed comes first, then a name that begins with all of it, then
    // one whose first word begins with its first word, then one that only has it later (#221).
    // The key is worked out once for each match, from the words the index already holds.
    var typed = q.join(" ");
    var near = new Map();
    got.forEach(function (e) {
      var n = e.w.join(" ");
      near.set(e, n === typed ? 0 : n.indexOf(typed) === 0 ? 1 : 2);
    });
    var close = function (e) {
      return near.get(e);
    };
    var starts = function (e) {
      return (e.w[0] || "").indexOf(q[0]) === 0 ? 0 : 1;
    };
    got.sort(function (a, b) {
      return (
        a.rank - b.rank ||
        close(a) - close(b) ||
        starts(a) - starts(b) ||
        b.c - a.c ||
        a.n.localeCompare(b.n) ||
        a.sub.localeCompare(b.sub)
      );
    });
    got.slice(0, MAX).forEach(function (e) {
      var li = document.createElement("li"),
        a = document.createElement("a"),
        s = document.createElement("small");
      a.href = e.href;
      a.textContent = e.n;
      s.textContent = e.sub;
      a.appendChild(s);
      li.appendChild(a);
      list.appendChild(li);
    });
    say.textContent = !got.length
      ? "Nothing found. Try the start of a name."
      : got.length > MAX
        ? got.length + " matches; the first " + MAX + " are shown. Type more, or add the city's name, to narrow them."
        : got.length + (got.length === 1 ? " match." : " matches.");
  }
  box.addEventListener("focus", function () {
    load().then(show, function () {});
  });
  box.addEventListener("input", function () {
    wanted = null; // an Enter waiting for the index is for what was typed then
    if (index) show();
    else load().then(show, function () {});
  });
  function go() {
    var first = list.querySelector("a");
    if (first) location.href = first.href;
  }
  // Enter before the index has come: it is waited for, and the first match then opened,
  // unless the field has changed meanwhile. An empty field opens nothing.
  var wanted = null;
  box.form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    if (!words(box.value).length) return;
    if (index) return go();
    var asked = (wanted = box.value);
    load().then(function () {
      if (wanted !== asked || box.value !== asked) return;
      wanted = null;
      show();
      go();
    }, function () {});
  });
})();
