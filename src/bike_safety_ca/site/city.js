// A city page's switch between its two lists of intersections, each with its map. Without
// this script both lists show, one under the other, as they do in print (style.css).
// A link into a closed fold opens it: the warning at the top links to the years it means.
(() => {
  const open = () => {
    const id = decodeURIComponent(location.hash.slice(1)), at = id && document.getElementById(id);
    let closed = false;
    for (let d = at && at.closest("details:not([open])"); d; d = at.closest("details:not([open])"))
      closed = d.open = true;
    if (closed) at.scrollIntoView();
  };
  document.addEventListener("click", ev => {
    const a = ev.target.closest('a[href^="#"]');
    if (a && a.getAttribute("href") === location.hash) open();
  });
  addEventListener("hashchange", open);
  open();
})();
(() => {
  const box = document.querySelector(".toplists[data-switch]");
  if (!box) return;
  const bar = box.querySelector(".seg"), buttons = [...bar.querySelectorAll("button")];
  const show = name => {
    for (const b of buttons) {
      const on = b.dataset.list === name;
      b.setAttribute("aria-pressed", String(on));
      document.getElementById("list-" + b.dataset.list).hidden = !on;
    }
  };
  // An address or a link that points into the list not shown brings that list up.
  const follow = () => {
    const id = decodeURIComponent(location.hash.slice(1)), at = id && document.getElementById(id);
    const list = at && at.closest(".toplist");
    if (!list) return;
    // A list with nothing on it has no button: it always shows, so nothing is switched.
    if (buttons.some(b => "list-" + b.dataset.list === list.id)) show(list.id.replace("list-", ""));
    at.scrollIntoView();
  };
  for (const b of buttons) b.addEventListener("click", () => show(b.dataset.list));
  // A second click on a link to the address already shown changes no address.
  document.addEventListener("click", ev => {
    const a = ev.target.closest('a[href^="#"]');
    if (a && a.getAttribute("href") === location.hash) follow();
  });
  addEventListener("hashchange", follow);
  bar.hidden = false;
  show(buttons[0].dataset.list);
  follow();
})();
