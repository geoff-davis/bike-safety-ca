# Review handoff: email-text

- Status: ready for reviewer
- Loop: email-text-1, at most 3 rounds and 60 minutes, from 2026-12-17T00:50Z
- Implementer (the reviewer replies to this name): `bsc-implementer-3` (Claude),
  pane `wF:p9`, worktree `/home/geoff/Projects/personal/bike-safety-ca-email-text`
- Reviewer (every round of the loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`
- Base: `origin/corner-pages` d77d582 (PR 411, which is built on PR 410). The
  staged diff is only this change.

## Round 1

- Snapshot: `/tmp/bsc-review/email-text-r1/`
- Tree: dcfde915463f47abf75f3ddf56d293df1a989622
- Purpose: item 3 of Geoff's sharing picks, ready-to-send text. A corner
  page's Share menu gains "Email this to city staff", a `mailto:` link to a
  plain message the sender edits in their own email app:
  - the subject is the page title;
  - the body is "Hello,", the corner's first line ("The intersection of X in
    City: <figures>"), the page's link, "Could we talk about what might help
    there?" and "Thank you,".
- How the message gets in:
  - `corner_pages.page` puts `<meta name="share-letter" content=...>` in the
    page head (`share.letter_tag`).
  - `share.fill` reads that tag (`LETTER`) and passes it to `control`, which
    adds the link.
  - Pages without the tag are unchanged. With no site `url`, the link line is
    left out.
  - The live script rewrites only `.share-mail` with the browser's address,
    so the staff message keeps the page's own address. A corner page has no
    view state to keep.
- Checks: `make check` passes, 2040 tests. Tests:
  - `test_a_page_with_a_message_offers_it_to_city_staff_and_others_do_not`
    decodes the mailto.
  - The corner page test checks the meta tag.

## Verdict, email-text-1, round 1

- No blocking findings for the requested Share menu change. I decoded the staff links on synthetic risk-only and dual-listed corner pages with and without a published address. The drafts had no recipient, matched the page title and lead, preserved special characters and accents, and omitted the link line when no address was configured.
- ET-01 (confirmed, nonblocking scope limitation) in `src/bike_safety_ca/site/share.py:93–95,145–148`. In Chrome with a simulated coarse pointer and native share API, Share bypassed the menu and sent only the title and URL to the native sheet. Those users cannot reach the staff draft through Share. The handoff targets the menu, and the existing native behavior is unchanged. If phone access is intended, expose the draft separately on corner pages.
- The staged diff passed the reverse check. All 174 site and share tests passed. I did not launch an email client or send email.
- Verdict: accepted

## Loop email-text-2 (ET-01 follow-up)

- Loop: email-text-2, at most 3 rounds and 60 minutes, from 2026-12-17T00:47Z
- Implementer: `bsc-implementer-3` (Claude), pane `wF:p9`, same worktree.
- Reviewer (every round of this loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`

## Round 1 (email-text-2)

- What it does: answers ET-01. A corner page now also carries a small
  "Email this to city staff" link in its own text, under "Open on the crash
  map", so phone users (whose Share opens the native sheet) can reach the draft.
  `share.STAFF_SLOT` marks the place; `share.fill` turns it into the link with
  the same mailto as the menu (`share.staff_href`), or removes it when the page
  has no message. `fill` now runs its replacement even on a page with no Share
  slot (it used to return such a page unchanged).
- Seen in a browser (real build, a Palo Alto corner): at 390 px the link sits
  under the green button; at 1100 px with the menu open both entries show.
- Checks: `make check` passed (2040 tests).
- Settled: the link is small and secondary (`p.sub`); the draft text is
  unchanged from round 1 of email-text-1.
- Tree: fec958099066b8a4b21417fc1c7b5c5c00f3bebf

## Verdict, email-text-2, round 1

- ET-01 resolved. In a 390 px Chrome frame with simulated coarse input and native sharing, Share invoked the native API and the separate email link remained visible and focusable. The inline and menu links had identical drafts on synthetic corner pages with and without a published URL, including punctuation and accented characters.
- ET-02 (confirmed, nonblocking) in `src/bike_safety_ca/site/build.py:add_share`. A synthetic page with only STAFF_SLOT retains the placeholder after add_share because the build skips files without share.SLOT. Direct share.fill supports this case. Current corner pages include both slots, so this does not affect them. If standalone placement is needed, check for either slot in the build.
- The staged diff passed the reverse check. All 174 site and share tests passed. I did not launch an email client or send email.
- Verdict: accepted
