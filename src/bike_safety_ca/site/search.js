// The home page's search (site/build.py: search_index writes search.json): cities and
// counties, the corners the city pages list, the places of the route studies (schools,
// say) and the streets written on each crash map. The index is fetched when the field is
// first used. Every word typed must begin a word of the name; "at" or "and" between two
// words joins streets, as "&" and "/" do (#307). Cities and counties come first, then
// corners and places, then streets. Streets that match alike are ordered by the bike
// crashes at their ranked corners, most first. A street opens its city's crash map with
// the street to find, a corner the map at that corner. Enter opens the first match; the
// arrow keys move through the matches, Escape clears them (#307).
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
        (d.counties || []).forEach(function (c) {
          all.push(entry(c[0], "county: bike injuries treated in hospital", c[1], 0));
        });
        (d.corners || []).forEach(function (c) {
          // A risky corner changed since: its dated note, after where it is.
          all.push(entry(c[0], "intersection, " + c[1] + " crash map" + (c[3] ? ". " + c[3] : ""), c[2], 1));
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
  // The words typed, less an "at" or "and" between two others: "Foothill at Main".
  function asked_for(text) {
    var q = words(text);
    return q.filter(function (w, i) {
      return !(i > 0 && i < q.length - 1 && (w === "at" || w === "and"));
    });
  }
  var links = [],
    hits = 0;
  function show() {
    var q = asked_for(box.value);
    list.textContent = "";
    links = [];
    hits = 0;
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
      a.addEventListener("keydown", step);
      li.appendChild(a);
      list.appendChild(li);
      links.push(a);
    });
    hits = links.length;
    // A place with no page of its own is told so, with the way to the list of what the
    // site covers, after any streets or schools of that name: which was meant is not
    // guessed (#307).
    // Nor when the words name a city or county with a page in full ("Main St Los Altos"):
    // whole words, so the "st" of "Main St" does not name Stanton (SEARCH-03).
    var named = function (e) {
      return e.w.every(function (w) {
        return q.indexOf(w) >= 0;
      });
    };
    var page = index.some(function (e) {
      return e.rank === 0 && (matches(e, q) || named(e));
    });
    if (!page) {
      var li = document.createElement("li"),
        a = document.createElement("a");
      li.className = "cover";
      a.href = "#cities";
      a.textContent = "No city or county page by that name: see the places the site covers";
      a.addEventListener("keydown", step);
      li.appendChild(a);
      list.appendChild(li);
      links.push(a);
    }
    var kinds = [
      [0, "city or county", "cities or counties"],
      [1, "intersection or place", "intersections or places"],
      [2, "street", "streets"],
    ]
      .map(function (k) {
        var n = got.filter(function (e) {
          return e.rank === k[0];
        }).length;
        return n ? n + " " + (n === 1 ? k[1] : k[2]) : "";
      })
      .filter(Boolean)
      .join(", ");
    say.textContent = !got.length
      ? "Nothing found. Try the start of a name."
      : got.length > MAX
        ? got.length + " matches (" + kinds + "); the first " + MAX + " are shown. Type more, or add the city's name, to narrow them."
        : got.length + (got.length === 1 ? " match." : " matches.");
  }
  // Down from the field goes to the first match, then from one to the next; up goes back,
  // from the first to the field. Escape clears the matches and returns to the field. Enter
  // on a match follows it, as on any link.
  // The field's focus after Escape does not list the matches again (SEARCH-01).
  var cleared = false;
  function clear() {
    list.textContent = "";
    links = [];
    hits = 0;
    say.textContent = "";
    cleared = true;
    box.focus();
    cleared = false;
  }
  function step(ev) {
    var at = links.indexOf(ev.currentTarget || ev.target);
    if (ev.key === "ArrowDown" && at < links.length - 1) {
      ev.preventDefault();
      links[at + 1].focus();
    } else if (ev.key === "ArrowUp") {
      ev.preventDefault();
      if (at > 0) links[at - 1].focus();
      else box.focus();
    } else if (ev.key === "Escape") {
      ev.preventDefault();
      clear();
    }
  }
  box.addEventListener("keydown", function (ev) {
    if (ev.key === "ArrowDown" && links.length) {
      ev.preventDefault();
      links[0].focus();
    } else if (ev.key === "Escape" && links.length) {
      ev.preventDefault();
      clear();
    }
  });
  box.addEventListener("focus", function () {
    if (cleared) return;
    load().then(show, function () {});
  });
  box.addEventListener("input", function () {
    wanted = null; // an Enter waiting for the index is for what was typed then
    if (index) show();
    else load().then(show, function () {});
  });
  function go() {
    // The first match, never the note on what the site covers.
    if (hits) location.href = links[0].href;
  }
  // Enter before the index has come: it is waited for, and the first match then opened,
  // unless the field has changed meanwhile. An empty field opens nothing.
  var wanted = null;
  box.form.addEventListener("submit", function (ev) {
    ev.preventDefault();
    if (!asked_for(box.value).length) return;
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
