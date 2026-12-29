"""The line "Know of a change here, built or planned? Tell us.": an email to the site's
own address, begun for the sender (``site/street-data.md``, "Tell us about a change").

Nothing is stored and there is no form. Every word is here, for the pages and the crash
map alike, and the address is the site's one ``contact`` (``site/cities.yaml``). A site
with no address to write to has no line. Paper has none either: a mail link is no use there.
"""

from __future__ import annotations

import html
import json
import re
from pathlib import Path
from urllib.parse import quote

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")

ASK = "Know of a change here, built or planned?"
TELL = "Tell us"
RULES = "What we do with it"
RULES_AT = "how-to/street-data.html#tell-us"
NO_LIST = "We don’t have a list of street changes for this city yet."
# Short, since some phones' mail apps cut a long one. A place, its page, three questions.
SUBJECT = "Street change: {place}"
BODY = """{place}
{address}

1. What changed, or what is planned?

2. When was it finished, or when is it due?

3. Is there a link to a city page, plan, council item or news story? If not, a photo helps.
"""
# An intersection's own page asks for what is wrong on it too (Geoff, 2026-12-27: "a link
# for people to send updates to each corner page").
UPDATE = "Send us an update about this corner"
UPDATE_AT = "send-an-update"
UPDATE_SUBJECT = "Corner update: {place}"
UPDATE_BODY = """{place}
{address}

1. What was built, what is planned, or what is wrong on the page?

2. If something was built or is planned: when?

3. Is there a link to a document or news story? If not, a photo helps.
"""
# Before a meeting with the city, a look at what has changed since the crashes (Geoff,
# 2026-12-29), on the city's page and in the residents' report alike.
CHECK = "Before you go, check what’s changed."
REPORT = "Tell us about a change"
# The guide's link is for no one place, so its email asks which. In the guide's text it is a
# plain link to the address, which ``guide`` begins for the sender.
GUIDE_SUBJECT = "Street change"
GUIDE_BODY = BODY.replace("{place}\n{address}\n", "Intersection and city:\n")
GUIDE_LINK = re.compile(rf"\[{REPORT}\]\(mailto:[^)]*\)")
MODES = {"biking": "biking map", "walking": "walking map"}


def href(contact: str, place: str, address: str, subject: str = SUBJECT, body: str = BODY) -> str:
    """The mail link, begun with the place and its page. Every character that means
    something in an address is encoded, so "Main St & 1st / O'Hara" arrives whole."""
    body = body.format(place=place, address=address).replace("\n\n\n", "\n\n")
    # An email's lines end in CR LF, in a link's body too (RFC 6068).
    subject = quote(subject.format(place=place), safe="")
    return f"mailto:{contact}?subject={subject}&body={quote(body.replace(chr(10), chr(13) + chr(10)), safe='')}"


def line(contact: str, place: str, address: str, root: str | None, before: str = "") -> str:
    """The line for a page, or "" where the site has no email address. ``root`` leads
    from the page to the site's top, for a link to what is done with a message; None on a
    site without that page. ``before`` is a sentence said ahead of the line."""
    if not EMAIL.fullmatch(contact):
        return ""
    e = html.escape
    rules = f' <a href="{e(root + RULES_AT)}">{RULES}</a>.' if root is not None else ""
    return (
        f'<p class="tell">{e(before)}{" " if before else ""}{ASK}'
        f' <a href="{e(href(contact, place, address))}"'
        f' aria-label="{e(f"{TELL} about a change at {place}, by email")}">{TELL}</a>'
        f" at {e(contact)}.{rules}</p>"
    )


def check(first: int | None, lists: bool, contact: str, where: str) -> str:
    """The step's words, as HTML. ``first`` is the first year of the city's crash records;
    ``lists``, whether we have a list of its street changes; ``where``, the places meant
    ("on these lists"). It asks for word of a change only where there is an address."""
    since = f"go back to {first}" if first else "cover several years"
    tell = "tell us, and ask" if EMAIL.fullmatch(contact) else "ask"
    said = (
        f"Crash records {since}, so a place {where} may already have been improved. Visit the"
        " intersections you plan to raise, and look for them on the city’s project pages. If"
        f" something has been built or is planned, {tell} the city how it’s working or when"
        " it’s due."
    )
    if not lists:
        said += f" {NO_LIST.removesuffix('.')}, so your check matters even more here."
    return f"<strong>{CHECK}</strong> {said}"


def button(contact: str, place: str, address: str, root: str | None) -> str:
    """The step's button, an email begun for the sender, and the link to what is done with
    it; "" where the site has no email address. Paper has neither."""
    if not EMAIL.fullmatch(contact):
        return ""
    e = html.escape
    rules = f' <a href="{e(root + RULES_AT)}">{RULES}</a>' if root is not None else ""
    return (
        f'<p class="tell act"><a class="button quiet" href="{e(href(contact, place, address))}"'
        f' aria-label="{e(f"{REPORT} in {place}, by email")}">{REPORT}</a>{rules}</p>'
    )


def guide(text: str, contact: str) -> str:
    """The guide's Markdown with its link begun for the sender, or without the words asking
    for word of a change where the site has no email address."""
    if not EMAIL.fullmatch(contact):
        return re.sub(rf" If we've missed something, .*?{GUIDE_LINK.pattern}\.", "", text)
    link = f"[{REPORT}]({href(contact, '', '', GUIDE_SUBJECT, GUIDE_BODY)})"
    return GUIDE_LINK.sub(lambda _: link, text)


def jump(contact: str) -> str:
    """The short link near the top of an intersection's page to its ``box``."""
    if not EMAIL.fullmatch(contact):
        return ""
    return f'<p class="tell"><a href="#{UPDATE_AT}">{UPDATE}</a></p>'


def box(contact: str, place: str, address: str, root: str | None) -> str:
    """An intersection page's own box asking for an update, set apart from the rest; ""
    where the site has no email address. The address is in the text for a reader whose
    browser opens no mail app. Paper has none."""
    if not EMAIL.fullmatch(contact):
        return ""
    e = html.escape
    rules = f'<p><a href="{e(root + RULES_AT)}">{RULES}</a></p>' if root is not None else ""
    link = e(href(contact, place, address, UPDATE_SUBJECT, UPDATE_BODY))
    return (
        f'<section class="tell update" id="{UPDATE_AT}"><h2>Know something we don’t?</h2>'
        "<p>Tell us about a change here that’s built or planned, or anything on this page"
        " that’s wrong. A link to a document or a photo helps.</p>"
        f'<p><a class="button" href="{link}" aria-label="{e(f"{UPDATE}: {place}, by email")}">'
        f"{UPDATE}</a></p><p>Or write to {e(contact)} and name the intersection.</p>{rules}</section>"
    )


# The crash map's cards of listed corners (``cornerCard``) have the line in their fold's
# head, each time a card's words are drawn. The page's address is read when the link is
# used, since the map's changes as it is moved.
HOOK = (
    "<style>.card .tell{font-size:13px;margin:6px 0}@media print{.tell{display:none}}</style>"
    "<script>(()=>{const T=%s,q=encodeURIComponent,put=p=>{const n=p._contentNode,"
    "c=n&&n.querySelector('.card'),d=c&&c.querySelector('.abt');if(!d||c.querySelector('.tell'))return;"
    "const w=document.querySelector('#bwsw a[aria-current]')&&typeof BWHERE!=='undefined'?T.modes[BWHERE]:'',"
    "name=c.querySelector('.cn').textContent,place=name+', '+T.city+(w?' ('+w+')':''),"
    "l=document.createElement('p'),a=document.createElement('a'),r=document.createElement('a'),"
    "aim=()=>{a.href='mailto:'+T.to+'?subject='+q(T.subject.replace('{place}',()=>place))+'&body='+"
    "q(T.body.replace('{place}',()=>place).replace('{address}',()=>location.href).replace(/\\n/g,'\\r\\n'));};"
    "l.className='tell';a.textContent=T.tell;a.setAttribute('aria-label',T.label.replace('{place}',()=>place));"
    "r.href=T.rules;r.textContent=T.rulesSay;aim();for(const t of ['pointerdown','focus','click'])a.addEventListener(t,aim);"
    "l.append(T.ask+' ',a,' '+T.at+'.');if(T.rules)l.append(' ',r,'.');d.querySelector('summary').after(l);},"
    "see=p=>{if(!p._tell){p._tell=1;p.on('contentupdate',()=>put(p));}put(p);};"
    "map.on('popupopen',e=>see(e.popup));if(map._popup&&map._popup._map)see(map._popup);})();</script>"
)


def add(crash_map: Path, contact: str, city: str, root: str | None) -> bool:
    """Give a city's crash map the line in its corners' cards; False, and the page as it
    was, for a site with no address or a map drawn before the cards."""
    text = crash_map.read_text()
    if not EMAIL.fullmatch(contact) or "function cornerCard(" not in text:
        return False
    said = {
        "to": contact, "city": city, "ask": ASK, "tell": TELL, "at": f"at {contact}",
        "label": f"{TELL} about a change at {{place}}, by email", "modes": MODES,
        "subject": SUBJECT, "body": BODY, "rules": "" if root is None else root + RULES_AT, "rulesSay": RULES,
    }  # fmt: skip
    # "</" would end the script early, wherever a name brought it.
    block = HOOK % json.dumps(said, ensure_ascii=False).replace("</", "<\\/")
    end = text.rindex("</body>")
    crash_map.write_text(text[:end] + block + text[end:])
    return True
