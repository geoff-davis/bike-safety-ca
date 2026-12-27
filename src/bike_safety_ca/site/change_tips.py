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
MODES = {"biking": "biking map", "walking": "walking map"}


def href(contact: str, place: str, address: str) -> str:
    """The mail link, begun with the place and its page. Every character that means
    something in an address is encoded, so "Main St & 1st / O'Hara" arrives whole."""
    body = BODY.format(place=place, address=address).replace("\n\n\n", "\n\n")
    # An email's lines end in CR LF, in a link's body too (RFC 6068).
    subject = quote(SUBJECT.format(place=place), safe="")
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
