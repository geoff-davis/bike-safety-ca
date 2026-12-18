"""A Share control for every page of the site: on a phone the device's own share
sheet, elsewhere a small menu to copy the page's link, email it, or show it as a QR
code to scan. It shares the address in the browser, so a map shares the view it keeps
in its address. The QR code is drawn here, when the site is built, from the page's
own address (a map's view is not in it): nothing is fetched from another site.

A page leaves ``SLOT`` where the control goes; ``fill`` puts the control there once
the page's address is known (``build.add_share``). The control carries its own style
and script, so it works the same on a page with the site's stylesheet, on a map and
on a deck. It is hidden in print.
"""

from __future__ import annotations

import html
import re
from urllib.parse import quote

import segno

SLOT = "<!--share-->"
TITLE = re.compile(r"<title>(.*?)</title>", re.S)
INK = "#14202b"  # the site's text colour
ACCENT = "#17643a"  # the site's colour for links and buttons (style.css: --accent)

# An arrow leaving a box: the usual sign for sharing, drawn in the line style of the
# site's other small pictures.
ICON = (
    '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none"'
    ' stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
    '<path d="M12 3v12M7.5 7.5 12 3l4.5 4.5M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7"/></svg>'
)

STYLE = (
    "<style>"
    ".share-it{position:relative;display:inline-block;flex:none}"
    ".share-it>summary{list-style:none;cursor:pointer;display:inline-flex;align-items:center;"
    "gap:.35em;min-height:36px;padding:0 .8em;border:1px solid currentColor;"
    "border-radius:999px;font:600 15px/1 'Public Sans',system-ui,sans-serif;color:inherit;"
    "white-space:nowrap}"
    ".share-it>summary::-webkit-details-marker{display:none}"
    ".share-it>summary:focus-visible{outline:3px solid #f2b705;outline-offset:2px}"
    ".share-menu{position:absolute;right:0;top:calc(100% + 6px);z-index:10000;width:17rem;"
    f"max-width:calc(100vw - 24px);box-sizing:border-box;padding:12px;background:#fff;color:{INK};"
    "border:1px solid #c9d1d6;border-radius:8px;box-shadow:0 8px 24px rgba(20,32,43,.18);"
    "display:grid;gap:8px;text-align:left;font:15px/1.4 'Public Sans',system-ui,sans-serif}"
    ".share-menu label{font-size:13px;color:#55636e}"
    f".share-menu input{{width:100%;box-sizing:border-box;font:inherit;font-size:14px;color:{INK};"
    "padding:6px 8px;border:1px solid #c9d1d6;border-radius:6px}"
    ".share-it .share-menu button,.share-it .share-menu a,.share-it .share-qr>summary{display:flex;align-items:center;"
    f"min-height:44px;box-sizing:border-box;padding:0 12px;border:1px solid {ACCENT};"
    f"border-radius:6px;background:#fff;color:{ACCENT};font:600 15px/1.2 'Public Sans',"
    "system-ui,sans-serif;text-decoration:none;cursor:pointer;list-style:none}"
    ".share-qr>summary::-webkit-details-marker{display:none}"
    ".share-it .share-menu button:hover,.share-it .share-menu a:hover,"
    ".share-it .share-qr>summary:hover{background:#eef5f0}"
    ".share-it .share-word{white-space:nowrap}"
    # A phone has little room in the bar: the button is its picture alone, as wide as a
    # finger, and still says Share to a screen reader.
    "@media (max-width:480px){.share-it>summary{width:40px;min-height:40px;padding:0;"
    "justify-content:center}.share-it .share-word{position:absolute;width:1px;height:1px;"
    "overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}}"
    ".share-menu :focus-visible{outline:3px solid #f2b705;outline-offset:2px}"
    ".share-qr svg{display:block;width:100%;max-width:200px;height:auto;margin:8px auto 4px}"
    ".share-qr p,.share-said{margin:0;font-size:13px;color:#55636e}"
    ".share-said:empty{display:none}"
    ".share-it [hidden]{display:none!important}"
    # A narrow window: the menu spans the window under the bar, wherever the button is.
    "@media (max-width:480px){.share-menu{position:fixed;left:12px;right:12px;top:60px;"
    "width:auto;max-height:calc(100vh - 72px);overflow:auto}}"
    "@media print{.share-it{display:none!important}}"
    "</style>"
)

# On a device whose main pointer is a finger, with a share sheet, the button opens the
# sheet in place of the menu. The menu's link box and email link take the address in
# the browser when the menu opens, so they carry a map's view; Copy link shows only
# where the browser lets the page write to the clipboard.
SCRIPT = (
    "<script>(function(){if(window.shareIt)return;window.shareIt=1;"
    "document.querySelectorAll('details.share-it').forEach(function(d){"
    "var said=d.querySelector('.share-said'),copy=d.querySelector('.share-copy'),"
    "box=d.querySelector('.share-url'),mail=d.querySelector('.share-mail');"
    "function tell(t){said.textContent=t}"
    # A wrapped bar can put the button at the window's left edge: keep the open menu
    # 12 px inside the window whichever side it would run off.
    "var m=d.querySelector('.share-menu');function fit(){m.style.right='';"
    "if(!d.open||getComputedStyle(m).position!=='absolute')return;"
    "var r=m.getBoundingClientRect(),w=document.documentElement.clientWidth;"
    "if(r.left<12)m.style.right=(r.left-12)+'px';"
    "else if(r.right>w-12)m.style.right=(r.right-w+12)+'px'}"
    "addEventListener('resize',fit);"
    "d.firstElementChild.addEventListener('click',function(ev){"
    "if(!d.open&&navigator.share&&matchMedia('(pointer: coarse)').matches){ev.preventDefault();"
    "navigator.share({title:document.title,url:location.href}).catch(function(){})}});"
    "d.addEventListener('toggle',function(){if(d.open){box.value=location.href;"
    "mail.href='mailto:?subject='+encodeURIComponent(document.title)+'&body='"
    "+encodeURIComponent(location.href)}else tell('');fit()});"
    "box.addEventListener('focus',function(){box.select()});"
    "if(window.isSecureContext&&navigator.clipboard&&"
    "typeof navigator.clipboard.writeText==='function'){copy.hidden=false;"
    "copy.addEventListener('click',function(){navigator.clipboard.writeText(location.href)"
    ".then(function(){tell('Link copied.')},function(){tell('Could not copy the link: copy it"
    " from the box above.')})})}})})();</script>"
)

# Closes the menu when the keyboard leaves it, or on Escape, back on its button (as the
# site's Menu does).
LEAVE = "if(!this.contains(event.relatedTarget))this.open=false"
ESCAPE = "if(event.key==='Escape'&&this.open){this.open=false;this.firstElementChild.focus()}"


def qr(address: str) -> str:
    """The address as a QR code, an SVG drawn to fit its box."""
    code = segno.make(address, error="m", micro=False)
    svg: str = code.svg_inline(scale=1, border=2, dark=INK, light="#fff", omitsize=True)
    return svg.replace("<svg ", '<svg role="img" aria-label="QR code for this page" ', 1)


# A page with something to tell city staff (a city page) carries the message in its head
# (``letter_tag``), and the menu offers it as a plain message to edit and send.
LETTER = re.compile(r'<meta name="share-letter" content="([^"]*)">')
SUBJECT = re.compile(r'<meta name="share-letter-subject" content="([^"]*)">')
# Where the page's own address goes in the message.
LINK = "{link}"
# The label of the menu item and the page's link.
STAFF_LABEL = "Share this page with city staff"
# The city page's message to city staff: what the page offers, never a list of corners
# or a request (Geoff, 2026-12-17).  Edit the wording here.
CITY_SUBJECT = "A bike safety map of {city} that may be useful"
# What the page shows, each named only where the city's page has it.
CITY_SHOWS = "where bike crashes have been reported"
CITY_SHOWS_COMPARISON = "which intersections have had more crashes than similar ones"
CITY_SHOWS_SCHOOLS = "the routes children are likely to take to school"
CITY_LETTER = (
    "Hello,\n\n"
    "I came across bikesafetyca.org, which maps reported bike crashes in {city} using the"
    " state's public crash records. I thought it might be useful in your work on street"
    " safety.\n\n"
    "The {city} page shows {shows}.\n\n"
    "{link}\n\n"
    "If anything on it looks wrong or out of date, the"
    " people who run it would like to know: info@bikesafetyca.org.\n\n"
    "Thank you for your work on safer streets in {city}.\n"
)


def city_letter(city: str, comparison: bool, schools: bool) -> tuple[str, str]:
    """The city page's message to city staff, (subject, body), its address left as
    ``LINK``.  It names what the page shows: the comparison with similar intersections
    only with ``comparison`` and children's school routes only with ``schools``."""
    parts = [CITY_SHOWS]
    parts += [CITY_SHOWS_COMPARISON] if comparison else []
    parts += [CITY_SHOWS_SCHOOLS] if schools else []
    shows = (
        parts[0]
        if len(parts) == 1
        else ", ".join(parts[:-1]) + ("," if len(parts) > 2 else "") + " and " + parts[-1]
    )
    body = CITY_LETTER.format(city=city, shows=shows, link=LINK)
    return CITY_SUBJECT.format(city=city), body


def letter_tag(said: str, subject: str = "") -> str:
    """The head tags that give a page's message to city staff, and its subject if any."""
    tag = f'<meta name="share-letter" content="{html.escape(said)}">'
    return tag + (
        f'<meta name="share-letter-subject" content="{html.escape(subject)}">' if subject else ""
    )


def letter(said: str, address: str) -> str:
    """The message with the page's address in place of ``LINK`` (its paragraph dropped
    with no address).  Plain, so the sender edits it in their own email app."""
    if address:
        return said.replace(LINK, address)
    return said.replace(LINK + "\n\n", "").replace(LINK, "")


# Where a page wants the message to city staff in its own text too (a phone's Share
# opens the phone's share sheet, not the menu): ``fill`` puts a small link there.
STAFF_SLOT = "<!--share-staff-->"


def staff_href(address: str, subject: str, said: str) -> str:
    """The mailto link that opens the message to city staff (``letter``) to edit."""
    return f"mailto:?subject={quote(subject)}&body={quote(letter(said, address))}"


def control(address: str, title: str, said: str = "", subject: str = "") -> str:
    """The Share button and its menu, for a page at ``address`` (none: a build with no
    address for the site, so no QR code) titled ``title``; with ``said``, also a message
    to city staff about it, under ``subject`` (the title without one)."""
    mail = f"mailto:?subject={quote(title)}&body={quote(address)}"
    staff = (
        f'<a class="share-staff" href="{html.escape(staff_href(address, subject or title, said))}">'
        f"{STAFF_LABEL}</a>"
        if said
        else ""
    )
    scan = (
        f'<details class="share-qr"><summary>Show a QR code</summary>{qr(address)}'
        "<p>Scan it with a phone's camera to open this page.</p></details>"
        if address
        else ""
    )
    return (
        f'<details class="share-it" onfocusout="{html.escape(LEAVE)}"'
        f' onkeydown="{html.escape(ESCAPE)}">'
        f'<summary>{ICON}<span class="share-word">Share</span></summary>'
        '<div class="share-menu" role="group" aria-label="Share this page">'
        '<label for="share-url">Link to this page</label>'
        f'<input id="share-url" class="share-url" readonly value="{html.escape(address)}">'
        '<button type="button" class="share-copy" hidden>Copy link</button>'
        f'<a class="share-mail" href="{html.escape(mail)}">Email the link</a>{staff}'
        f'{scan}<p class="share-said" role="status"></p></div></details>{STYLE}{SCRIPT}'
    )


def fill(text: str, address: str) -> str:
    """The page with its share control in its slot; one with no slot is unchanged."""
    count = text.count(SLOT)
    if count > 1:
        raise ValueError("a page has more than one slot for its share control")
    found = TITLE.search(text)
    title = html.unescape(found.group(1)).strip() if found else ""
    told = LETTER.search(text)
    said = html.unescape(told.group(1)) if told else ""
    named = SUBJECT.search(text)
    subject = html.unescape(named.group(1)) if named else title
    link = (
        f'<p class="sub"><a class="share-staff-here" href="{html.escape(staff_href(address, subject, said))}">'
        f"{STAFF_LABEL}</a></p>"
        if said
        else ""
    )
    text = text.replace(STAFF_SLOT, link)
    return text.replace(SLOT, control(address, title, said, subject), 1) if count else text
