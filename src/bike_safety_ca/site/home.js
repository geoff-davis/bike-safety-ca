// The home page's map of the cities, its task menus and, on a phone, its counties that
// open and close (site/build.py: home_page). The search has its own script (search.js).
(function () {
  // A task's menu: Go opens the place chosen. With nothing chosen the menu takes the
  // focus. Without this script Go leads to the table of cities.
  document.querySelectorAll("form.pick").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      var to = form.querySelector("select");
      event.preventDefault();
      if (to.value) location.href = to.value;
      else to.focus();
    });
  });

  // On a phone each county's cities fold under its name, which opens and closes them;
  // wider, every county stays open and its name is a plain heading.
  var phone = window.matchMedia("(max-width: 640px)");
  var groups = Array.prototype.filter.call(
    document.querySelectorAll("table.index tbody"),
    function (group) {
      return group.querySelectorAll("tr:not(.county)").length > 0;
    },
  );
  function fold() {
    groups.forEach(function (group) {
      var head = group.querySelector("tr.county h3");
      if (!head) return;
      var button = head.querySelector("button.fold");
      if (phone.matches && !button) {
        var count = group.querySelectorAll("tr:not(.county)").length;
        button = document.createElement("button");
        button.type = "button";
        button.className = "fold";
        button.setAttribute("aria-expanded", "false");
        button.textContent = head.textContent;
        var many = document.createElement("span");
        many.className = "sub";
        many.textContent = count + (count === 1 ? " city" : " cities");
        button.appendChild(many);
        head.textContent = "";
        head.appendChild(button);
        group.classList.add("shut");
        button.addEventListener("click", function () {
          var open = group.classList.toggle("shut") === false;
          button.setAttribute("aria-expanded", String(open));
        });
      } else if (!phone.matches && button) {
        head.textContent = button.firstChild.textContent;
        group.classList.remove("shut");
      }
    });
  }
  fold();
  if (phone.addEventListener) phone.addEventListener("change", fold);

  // The map: a dot for each city, its area in step with its bike crashes, that opens the
  // city's page. It is a picture to look at and pick from, so it does not pan or zoom;
  // dots that would overlap (the South Bay's small cities) are pushed apart until they
  // only touch, inside the map, and the biggest cities are named.
  var box = document.getElementById("bay"),
    data = document.getElementById("bay-dots");
  if (!box || !data || !window.L) return;
  var dots = JSON.parse(data.textContent);
  box.classList.add("on");
  var map = L.map(box, {
    zoomControl: false,
    dragging: false,
    scrollWheelZoom: false,
    doubleClickZoom: false,
    boxZoom: false,
    keyboard: false,
    touchZoom: false,
    zoomSnap: 0.25,
    attributionControl: false,
  });
  L.control
    .attribution({ prefix: '<a href="https://leafletjs.com/">Leaflet</a>' })
    .addTo(map);
  // OpenStreetMap's own map, as the crash maps use; the site's style greys and fades it
  // so that the dots and their names stand out.
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 12,
    attribution:
      '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
  }).addTo(map);
  var most = Math.max.apply(
    null,
    dots.map(function (d) {
      return d.n;
    }),
  );
  // The biggest dot is a twentieth of the map's width, at most 22 pixels across its radius.
  var biggest = Math.min(22, box.clientWidth / 20);
  var marks = dots.map(function (d) {
    var mark = L.circleMarker(d.ll, {
      radius: 4 + (biggest - 4) * Math.sqrt(d.n / most),
      color: "#fff",
      weight: 1.5,
      fillColor: "#17643a",
      fillOpacity: 0.8,
    })
      .bindTooltip(d.name + ": " + d.n.toLocaleString("en-US") + " bike crashes", {
        className: "city-tip",
      })
      .on("click", function () {
        location.href = d.href;
      })
      .addTo(map);
    mark.dot = d;
    return mark;
  });
  var named = dots
    .slice()
    .sort(function (a, b) {
      return b.n - a.n;
    })
    .slice(0, 3)
    .map(function (d) {
      return d.name;
    });
  // The names of the biggest cities: plain labels beside their dots, apart from the
  // dots' tooltips, so that every dot keeps its own tooltip with its count.
  var labels = L.layerGroup().addTo(map);
  function lay() {
    var bounds = L.latLngBounds(
      dots.map(function (d) {
        return d.ll;
      }),
    );
    var edge = biggest + 12;
    map.fitBounds(bounds, { padding: [edge, edge], maxZoom: 11, animate: false });
    var wide = box.clientWidth,
      high = box.clientHeight;
    var at = marks.map(function (m) {
      return map.latLngToContainerPoint(m.dot.ll);
    });
    // Each center kept far enough inside the map that its whole dot shows.
    function inside(k) {
      var r = marks[k].options.radius + 2;
      at[k] = L.point(
        Math.min(Math.max(at[k].x, r), Math.max(r, wide - r)),
        Math.min(Math.max(at[k].y, r), Math.max(r, high - r)),
      );
    }
    for (var round = 0; round < 120; round++) {
      var moved = false;
      for (var i = 0; i < at.length; i++) {
        for (var j = i + 1; j < at.length; j++) {
          var dx = at[j].x - at[i].x,
            dy = at[j].y - at[i].y,
            apart = Math.sqrt(dx * dx + dy * dy) || 0.01,
            room = marks[i].options.radius + marks[j].options.radius + 1;
          if (apart >= room - 0.01) continue;
          // Dots at one point part along a slant, so that a row of them pinned at an
          // edge can still move apart along it.
          var push = (room - apart) / 2,
            ux = apart > 0.01 ? dx / apart : 0.8,
            uy = apart > 0.01 ? dy / apart : 0.6;
          at[i] = L.point(at[i].x - ux * push, at[i].y - uy * push);
          at[j] = L.point(at[j].x + ux * push, at[j].y + uy * push);
          inside(i);
          inside(j);
          moved = true;
        }
      }
      if (!moved) break;
    }
    labels.clearLayers();
    marks.forEach(function (m, k) {
      m.setLatLng(map.containerPointToLatLng(at[k]));
      if (named.indexOf(m.dot.name) < 0) return;
      var gap = m.options.radius + 4,
        need = 7.5 * m.dot.name.length + 6,
        right = wide - at[k].x - gap,
        left = at[k].x - gap,
        // Away from the middle of the map, where the other dots are, unless only the
        // other side has room for the name; with room on neither, the roomier side.
        outward = at[k].x > wide / 2,
        onRight =
          right >= need && left >= need
            ? outward
            : right >= need || (left < need && right >= left);
      var name = document.createElement("span");
      name.textContent = m.dot.name;
      name.style.transform = onRight
        ? "translate(" + gap + "px, -50%)"
        : "translate(calc(-100% - " + gap + "px), -50%)";
      labels.addLayer(
        L.marker(m.getLatLng(), {
          icon: L.divIcon({ className: "city-name", html: name, iconSize: [0, 0] }),
          interactive: false,
          keyboard: false,
        }),
      );
    });
  }
  lay();
  var waiting;
  window.addEventListener("resize", function () {
    clearTimeout(waiting);
    waiting = setTimeout(function () {
      map.invalidateSize();
      lay();
    }, 150);
  });
})();
