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

## Loop email-text-3 (city page draft)

- Loop: email-text-3, at most 3 rounds and 60 minutes, from 2026-12-17T01:03Z
- Implementer: `bsc-implementer-3` (Claude), pane `wF:p9`, same worktree.
- Reviewer (every round of this loop goes to it): `bsc-reviewer-2` (Codex), pane `wF:p6`
- Base: `origin/email-text` c281843 (accepted in email-text-2).

## Round 1 (email-text-3)

- What it does: a city page gets the same "Email this to city staff" draft,
  in the Share menu and as a small on-page link (`share.STAFF_SLOT`, under
  the county and dates line). `corner_pages.city_letter` writes it: up to
  three of the page's listed corners, stand-out ones first by their number,
  then risky ones by theirs, each "- <streets>: <the corner page's lead>";
  none listed, no draft and no link. The build puts it in the city page's
  head (`build._told`, the `share-letter` meta tag, newlines kept).
  Also ET-02: `build.add_share` now fills a page that has the on-page link's
  slot without the Share slot.
- Settled: figures only from the page, the To line blank, the same letter
  wording as the corner draft.
- Checks: `make check` passed (2041 tests).
- Tree: 6f7f1c855b5a74c4ea6d6f93e454c32b222e576d

## Verdict, email-text-3, round 1

- Reviewer: bsc-reviewer-2
- Snapshot reviewed: /tmp/bsc-review/email-text-3-r1 (tree 6f7f1c855b5a74c4ea6d6f93e454c32b222e576d)
- ET-02 resolved. The build fills the standalone staff link without a Share menu. No open findings.
- The staged diff passed the reverse check. Twenty synthetic cases covered zero through four corners, with and without a published URL and with either both slots or the inline slot alone. Decoded mailto links had blank recipients, the page title and matching drafts. The four-corner case prioritized stand-outs by rank, used the remaining highest-ranked risky corner and kept accented names, quotes and ampersands intact. Empty lists produced no staff links.
- I ran the staged helpers in isolation with synthetic lists, in-memory pages and stubbed QR rendering. I relied on the implementer's 2041 passing tests and did not launch a browser or mail client.
- Verdict: accepted

## Loop email-text-4 (main merged in)

- Loop: email-text-4, at most 3 rounds and 60 minutes, from 2026-12-17T01:15Z
- Implementer: `bsc-implementer-3` (Claude), pane `wF:p9`, same worktree.
- Reviewer (every round of this loop goes to it): `bsc-reviewer` (Codex), pane `wF:p2`

## Round 1 (email-text-4)

- What it is: the change accepted in email-text-1 to -3, with `origin/main`
  merged in after #411 was squash-merged. A plain merge conflicted in seven
  files, because this branch held #411's commits before #411's own merge of
  main. So the merge's tree was made as `origin/main` plus this pull
  request's own diff (`git diff d77d582 eb05043`, d77d582 being #411's
  reviewed head this branch started from), applied with `git apply -3`,
  which went in cleanly. `staged.diff` is the staged tree against
  `origin/main`: the whole pull request as it now stands, and it should match
  the three accepted rounds' changes.
- Checks: `make check` passed (2044 tests).
- Tree: 1e4a006ad51138ceae11b4587ecf899e965d9706

## Verdict, email-text-4, round 1

- No findings. The staged diff against main preserves the city and corner drafts, inline links and standalone slot handling. ET-01 and ET-02 remain resolved.
- I built synthetic sites with and without a published address. Each city or corner with a message had matching menu and inline drafts, a blank recipient, the page title and the expected address when configured. Accents and punctuation survived decoding. The city without listed corners had no staff draft.
- The staged diff passed the reverse check. All 190 site, share and deck tests passed. I reviewed the merged snapshot against the accepted handoffs without rerunning a browser or launching a mail client.
- Verdict: accepted
