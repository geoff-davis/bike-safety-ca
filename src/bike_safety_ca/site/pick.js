// The home page's two menus of cities, the tasks they fill, and "Use my location"
// (site/build.py: _city_menu, _home_tasks). The location is read only on a press and used
// only here: it is never sent, stored, logged or put in an address.
(function () {
  // Within this many meters of another city's line a location could be either's, however
  // sure of itself the browser is.
  var CLOSE = 100;
  // A location vaguer than this many meters fills a city only when all of its circle is inside.
  var VAGUE = 1000;
  // Outside every city, the nearest is offered up to 10 miles from its line.
  var NEARBY = 16093;
  // The state's outline is rough, so only a location 5 miles past it is out of California.
  var BORDER = 8047;

  // A city's rings, [lat, lon, lat, lon, ...], against a point: whether it is inside (a hole's
  // ring, or an island's in it, turns that over) and how many meters off the line is.
  function against(rings, lat, lon) {
    var north = 111195,
      east = north * Math.cos((lat * Math.PI) / 180),
      inside = false,
      off = Infinity;
    rings.forEach(function (ring) {
      var n = ring.length;
      for (var i = 0; i + 1 < n; i += 2) {
        var j = (i + 2) % n, // the last corner joins the first, whether or not it is repeated
          x1 = (ring[i + 1] - lon) * east,
          y1 = (ring[i] - lat) * north,
          x2 = (ring[j + 1] - lon) * east,
          y2 = (ring[j] - lat) * north,
          dx = x2 - x1,
          dy = y2 - y1,
          long = dx * dx + dy * dy,
          along = long ? Math.max(0, Math.min(1, -(x1 * dx + y1 * dy) / long)) : 0;
        off = Math.min(off, Math.hypot(x1 + along * dx, y1 + along * dy));
        if (y1 > 0 !== y2 > 0 && x1 - (y1 * dx) / dy > 0) inside = !inside;
      }
    });
    return { inside: inside, off: off };
  }

  // Where a location is, from the city lines and the state's rough outline: {city, near} with
  // the other cities it could be in; {offer} the nearest city when it is in none, with
  // {touch} when it could be in that one; {vague} when it is too coarse to tell which city;
  // {away} when it is clearly in another state or country.
  function place(held, lat, lon, accuracy) {
    var sure = isFinite(accuracy) && accuracy >= 0 ? accuracy : Infinity,
      reach = Math.max(sure, CLOSE),
      city = null,
      room = 0,
      near = [],
      nearest = null,
      least = Infinity;
    Object.keys(held.cities).forEach(function (id) {
      var at = against(held.cities[id], lat, lon);
      if (at.inside && !city) {
        city = id;
        room = at.off;
        return;
      }
      if (at.inside || at.off <= reach) near.push(id);
      if (at.off < least) {
        least = at.off;
        nearest = id;
      }
    });
    if (sure > VAGUE && (city ? room < sure : near.length)) return { vague: true };
    if (city) return { city: city, near: near };
    if (least <= Math.max(reach, NEARBY)) return { offer: nearest, touch: least <= reach };
    var state = against([held.state], lat, lon);
    return { away: !state.inside && state.off > Math.max(sure, BORDER) };
  }

  if (typeof module !== "undefined" && module.exports) module.exports = { place: place };
  if (typeof document === "undefined") return;

  var top = document.getElementById("pick-city"),
    low = document.getElementById("task-city"),
    held = document.getElementById("city-answers");
  if (!top || !low || !held) return;
  var answers = JSON.parse(held.textContent),
    bar = document.getElementById("task-pick"),
    label = bar.querySelector("label"),
    overview = bar.querySelector(".overview"),
    ask = label.textContent,
    notes = [].slice.call(document.querySelectorAll(".located")),
    cards = [].map.call(document.querySelectorAll("[data-task]"), function (card) {
      var link = card.querySelector(".go a"),
        says = card.querySelector(".answer span");
      return {
        task: card.dataset.task,
        figure: card.querySelector(".answer b"),
        link: link,
        // The same for walking, where the city has it.
        second: card.querySelector("[data-second] a"),
        says: says,
        // With no city picked: the task's own words, and no link to the table of every city.
        first: {
          n: "",
          t: says.textContent,
          h: "plain" in link.dataset ? "" : link.getAttribute("href"),
          a: link.textContent,
        },
      };
    });

  function named(id) {
    var option = [].filter.call(low.options, function (o) {
      return o.dataset.city === id;
    })[0];
    return option ? option.textContent : "";
  }

  function fill() {
    var option = low.options[low.selectedIndex],
      own = answers[option.dataset.city];
    cards.forEach(function (c) {
      var to = own
        ? own.filter(function (x) {
            return x.s === c.task;
          })[0]
        : c.first;
      c.figure.textContent = to.n;
      c.says.textContent = to.t;
      c.link.textContent = to.a;
      c.link.parentNode.hidden = !to.h;
      if (to.h) c.link.setAttribute("href", to.h);
      c.second.parentNode.hidden = !to.h2;
      c.second.textContent = to.a2 || "";
      if (to.h2) c.second.setAttribute("href", to.h2);
    });
    label.textContent = own ? "Showing" : ask;
    overview.hidden = !own;
    if (own) {
      overview.textContent = "See the " + option.textContent + " overview";
      overview.setAttribute("href", low.value);
    }
  }

  // Both menus always show one city.
  function show(from) {
    top.selectedIndex = low.selectedIndex = from.selectedIndex;
    fill();
  }

  // Each press of "Use my location" has a number: a later press, or a city picked by hand,
  // leaves an answer still on its way with nothing to do.
  var turn = 0;
  function say(words, at, more) {
    notes.forEach(function (note, k) {
      note.textContent = k === at ? words : "";
      if (k === at && more) {
        note.appendChild(document.createTextNode(" "));
        note.appendChild(more);
      }
    });
  }
  [top, low].forEach(function (menu) {
    menu.addEventListener("change", function () {
      turn++;
      say("", -1);
      show(menu);
    });
  });
  top.form.addEventListener("submit", function (event) {
    event.preventDefault();
    if (top.value) location.href = top.value;
    else top.focus();
  });
  bar.hidden = false;
  show(top.value ? top : low);
  // A browser may put back the choice in either menu when the page is come back to.
  window.addEventListener("pageshow", function () {
    show(top.value ? top : low);
  });

  if (!window.isSecureContext || !navigator.geolocation) return;
  function either(names) {
    return names.length < 2
      ? names.join("")
      : names.slice(0, -1).join(", ") + " and " + names[names.length - 1];
  }
  // "Show Cupertino": fills the menus as picking the city by hand does, and leaves the
  // focus on the menu, since the button goes with its note.
  function offer(id, at) {
    var button = document.createElement("button");
    button.type = "button";
    button.textContent = "Show " + named(id);
    button.addEventListener("click", function () {
      turn++;
      choose(id);
      say("", -1);
      [top, low][at].focus();
    });
    return button;
  }
  function choose(id) {
    [].forEach.call(low.options, function (option, k) {
      if (option.dataset.city === id) low.selectedIndex = k;
    });
    show(low);
  }
  function hospital() {
    if (!document.getElementById("hospital")) return null;
    var link = document.createElement("a");
    link.setAttribute("href", "#hospital");
    link.textContent = "See hospital figures by county or for California.";
    return link;
  }
  function locate(at) {
    var mine = ++turn,
      lines = fetch("city-lines.json").then(function (answer) {
        if (!answer.ok) throw new Error("city lines");
        return answer.json();
      });
    function tell(words, more) {
      if (mine === turn) say(words, at, more);
    }
    function failed() {
      tell("The city lines did not load. Try again, or pick a city from the menu.");
    }
    lines.catch(function () {}); // said once the location is in
    tell("Finding your city…");
    // The browser's own time limit starts only once its question has been answered.
    setTimeout(function () {
      if (mine === turn && notes[at].textContent === "Finding your city…")
        tell("Still finding your city. If your browser asks to use your location, answer it there, or pick a city from the menu.");
    }, 20000);
    navigator.geolocation.getCurrentPosition(
      function (position) {
        var c = position.coords;
        lines
          .then(function (held) {
            if (mine !== turn) return;
            var found = place(held, c.latitude, c.longitude, c.accuracy),
              cities = low.options.length - 1;
            if (found.vague)
              return tell("Your location is too rough to tell which city you are in. Pick a city from the menu.");
            if (found.offer)
              return tell(
                found.touch
                  ? "You are close to " + named(found.offer) + ", but not clearly inside it."
                  : "This site doesn't cover your location yet. The nearest city it covers is " +
                      named(found.offer) + ".",
                offer(found.offer, at),
              );
            if (found.away)
              return tell("This site covers California cities only. You can still pick one from the menu to look around.");
            if (!found.city)
              return tell(
                "This site covers " + cities + " Bay Area " + (cities === 1 ? "city" : "cities") +
                  " so far, and your location isn't in or near one.",
                hospital(),
              );
            var near = either(found.near.map(named));
            choose(found.city);
            tell(
              "Filled in from your location." +
                (near ? " You are close to " + near + ", so change it if that is wrong." : ""),
            );
          })
          .catch(failed);
      },
      function (error) {
        tell(
          error.code === 1
            ? "Your browser did not share your location. Pick a city from the menu."
            : error.code === 3
              ? "Finding your location took too long. Try again, or pick a city from the menu."
              : "Your location could not be found. Pick a city from the menu.",
        );
      },
      { enableHighAccuracy: false, timeout: 15000, maximumAge: 0 },
    );
  }
  [].forEach.call(document.querySelectorAll("button.locate"), function (button, at) {
    button.hidden = false;
    button.addEventListener("click", function () {
      locate(at);
    });
  });
})();
