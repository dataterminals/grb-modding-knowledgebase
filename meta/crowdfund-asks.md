# Crowdfund research — what to ask, and who to ask

*Written 2026-08-30. Companion to [`../reference/crowdfund-history.md`](../reference/crowdfund-history.md)
and lane 3 of [`next-session.md`](next-session.md).*

> ## ✅ This worked. 2026-08-30.
> A moderator was asked for **the numbers** rather than **the channels**, on the explicit basis that
> the staff objection had been to channel privacy and not to the data. He agreed immediately,
> and within two hours supplied **vote tallies and supporter counts for 40 crowdfunds** —
> the contents of exactly the channels the role would have opened. It validated **11/11** against
> the votes readable here. Sections A9 and most of B are answered; what is left is listed under
> *Still open* below. **The framing note further down is not theory any more — it is the reason this
> worked.**
> 
> **He did it by hand, and said so when asked** — went through the channels, counted members
> individually where no count was shown, and copy-pasted a line per crowdfund with the numbers
> edited in, explicitly choosing that over using AI. *(An earlier note here guessed otherwise on bad
> evidence; see the 2026-08-31 correction in the research log.)*
>
> Two things to carry into the next one of these: the **11/11 validation** is what makes a supplied
> dataset usable at all, and **every figure should come from a tally rather than the sentence beside
> it** — a copy-pasted template leaves stale prose next to correct numbers, which is precisely how
> the file's single error happened.

A read-only role covering the confirmed channels was proposed to two staff members on 2026-08-25 and
**declined** — see next-session lead 4, and **do not re-pitch it**. What remains are *questions*
rather than permissions, and they split cleanly into two kinds:

- **A moderator can look at things nobody else can see** and say what is there. That is not access;
  it is a lookup. Section A.
- **A modder knows the answer about their own project** without looking anything up. Section B.

Both are bounded, and neither asks anyone to share a file, a channel, or a mod.

> **⚠️ Frame every ask as a fact, never as content.** *"Where did Konni Group end up — public or
> supporters?"* is a trivia question. *"Can you tell me about your crowdfund"* reads as *"can I have
> it"*, especially in a server where that access is what supporting a project earns you. The distinction is the whole reason these
> asks are viable when the access ask was not.

> **On names.** This file keeps the repo's Modder A–S pseudonyms, as the crowdfund prose does. The
> handle for each is on the [live panel](https://dataterminals.github.io/t1-crowdfunds/), matched by
> catalogue number. Activity is described coarsely and deliberately — who is around is a fair thing
> to weigh before asking someone a question, and not a thing this repo should publish a timeline of.

---

## Before either list — do not ask for what is already known

- **All 37 System 2 crowdfunds are named.** Only **#7** is unnamed, and it is System 1.
- **11 crowdfunds have full vote + delivery data** — see §5. Do not re-ask those.
- **Turnout is known for 40 of 65 and destination for 53** (2026-11-29). **Do not re-ask either.**
  Seven crowdfunds have closed or voted since 08-30 with no tally here: #51 Pastaslov, #53 Rangers
  Lead The Way, #54 GWOT Classics, #55 Dealer's Choice, #56 Flash Point, #59 Spiritus Invictus and #60
  JSOC. That is the A9 shape again, seven lines. All but #59 already have a destination from their
  creators' own release threads.
- **Supporter counts are known for 41.** Do not ask.
- **Only #7 is unnamed**, and it is absent from the moderator's list as well.
- **Sign-up counts for closed crowdfunds are gone permanently.** No lookup recovers a deleted
  message. Do not ask; ask A8 instead.

---

## A. For a moderator — eyes-on lookups

Ordered by what they settle per second of someone's time. Each is a *look and tell me*, not a grant.

| # | Where to look | What to report back | What it settles | Effort |
| --- | --- | --- | --- | --- |
| **A1** | Server Settings → **Roles** | The list, pasted or screenshotted | Cross-checks all 34 System 2 names against the roles they were named after, exposes any crowdfund missing from the catalogue entirely, and confirms or refutes §3's claim that **System 1 had no per-project roles** | ~30 s |
| **A2** | **`#crowdfund-projects-legacy`** (`1302441788585279570`) | How many crowdfund posts it holds, and their **titles and dates** | ⭐ **The biggest open question in the file.** System 1 currently stands at 23 rows / 22 distinct projects and is *known to be a floor* — six of them were found only because someone mentioned them in passing. This is the only place the real number lives | ~5 min, screenshots fine |
| **A3** | **`#crowdfund-votes`** (`1303906293219856477`) | The list of vote posts — titles and dates | Same question from the other side, so it cross-checks A2 rather than duplicating it. Era-1 votes should also **name #3 and #7** | ~5 min |
| **A4** | Either of the above, targeted | Two specific answers: what was the project **by Modder D announced 2024-11-23** (`1309770589795520592`), and what was **Modder B's "new weapon" announced 2024-12-12** (`1316621603978874991`) | The last two unnamed crowdfunds in the catalogue | ~1 min if A2/A3 are already open |
| **A5** | The crowdfund **category** (`1310270708303138816`) | The `*-confirmed` channel names, and whether the `*-unconfirmed` channels sit in the **same** category or a different one | A second independent check on every System 2 name, plus a structural fact the write-up currently infers from 11 visible channels | ~1 min |
| **A6** | Their own memory | Did the **March 2025 leak** cause the move to the reaction-role system? | §2 flags this as **inferred** — the leak and the changeover are adjacent in time and theme and *no message states a cause*. One sentence from anyone who was staff then closes it either way | ~1 min |
| **A7** | Their own memory | What takes a crowdfund post **off the board** — the release, the vote, or a periodic tidy? | **Half-answered 2026-09-22:** Rangers Lead The Way, GWOT Classics and Pastaslov all came down as their projects closed, so removal is rolling, not a one-off purge. But CYBERSAMI is ten weeks past its stated end and still up, so the trigger is not a date. **Narrowed 2026-10-13:** Pastaslov's post came down before its public release (10-02), so the release is not it either. **Narrowed again 2026-11-29:** Flash Point and Spiritus Invictus both came down after their vote and before their release, one to seven days after the vote. The vote closing fits every case that can be timed, but nobody on staff has said so. One sentence settles it | ~1 min |
| **A8** | — | Nothing to look at: a **request**. Sign-up counts die with the post, so if posts stay up — or if `tools/refresh.py` is simply left running on a schedule — the numbers stop being lost from here on | The one gap that closes itself. Costs nobody anything and grants nobody anything. **Seen working 2026-09-22:** three posts came down between reads, and their last counts survive only because the script had run on 08-30 and 09-10. **Seen failing 2026-11-29:** four more came down inside a seven-week gap between reads, so their counts are stuck at 10-13 floors | — |
| ~~**A9**~~ | ~~Each `*-confirmed` channel~~ | ~~The release-vote poll result~~ | ✅ **DONE 2026-08-30** — a moderator supplied all 40, plus membership counts nobody thought to ask for. This row is kept because it is the one that worked, and because the *shape* of it — a bounded lookup, two numbers, no access — is the template | — |

---

## B. For the modders — one question about their own project

**Largely spent, 2026-08-30.** The sweep answered *where it went*, and the moderator's file then
answered *turnout* and *membership* for 40 crowdfunds. **Almost nothing on this list is still worth
a modder's time.** What survives is below; the table is kept for the record and because it maps who
made what.

### Still open — the whole of it

| What | Who can answer | Why it survived |
| --- | --- | --- |
| **#7's name** | Modder B, or a member buying in during December 2024 | The only unnamed crowdfund left. Absent from the moderator's list too, and missing from Modder B's own open-buy-ins list six days after its announcement — it may have collapsed early |
| **#5 and #10's destination** | Modder B | The only two closed crowdfunds with no destination. #5 may never have been built at all |
| **#6 ≡ #8** | Modder E | Is the GZW assortment one crowdfund or two? The moderator recalls two but flagged it as memory |
| **#4 vs #12** | Modder B, or any long-standing member | The moderator's *"Shadow Company Heavies as Wolves"* suggests #4 and #12 are one project, where this file had guessed #10 and #12 |
| **Delivery counts** | any creator, about their own | Still 11 of 65 — the one column nothing has widened, because a drop leaves no trace and nobody tallies them |
| **The tallies for #51, #53, #54, #55, #56, #59 and #60** | a moderator, in the A9 shape | All seven closed or voted after the 08-30 data drop. Six have a destination from the creator's own release thread. Pastaslov went public (10-02). Rangers Lead The Way, GWOT Classics, Flash Point (10-19), JSOC (10-26) and Dealer's Choice (10-27) went to supporters. Spiritus Invictus's vote closed around 2026-11-28 with no release yet, so it is the one with no destination. ~~#51's destination~~ closed 2026-10-13; ~~#56's~~ closed 2026-11-29 |

The table below is now a *who-made-what* reference rather than an ask list.

| Modder | Crowdfunds with no turnout figure | Around? | Notes |
| --- | --- | --- | --- |
| **Modder B** | **#1, #7, #10, #15, #16, #19, #23, #26, #43** | active | ⭐ **By far the highest-value single conversation** — eighteen crowdfunds, nearly a third of everything the server has run. Two things only this person can settle: the **name of #7**, and the **destination of #5 and #10**, the only closed crowdfunds of theirs with no public trace. #53 Rangers Lead The Way went to supporters (09-01), and so did #60 JSOC (10-26). #64 Quartermaster, their nineteenth, is live |
| **Modder J** | #18, #21, #25, #28 | quiet since spring | Four, including **#28 Steyr**, whose name we only have via The Bivouac |
| **Modder E** | #2, #6, #8 | active | Also the one person who can confirm the **#6 ≡ #8** inference — that the GZW assortment and the "new gear pack" are one crowdfund counted twice. That is currently our strongest *inferred* claim in System 1 |
| **Modder A** | #9, #11 | active again | #38 is already measured, so this is a short conversation. #62 Crewmen is live. **The catalogue's "Modder F" was this same account**, folded in 2026-11-29. This row had it right all along |
| **Modder G** | #13, #20 | around recently | — |
| **Modder I** | #17, #24 | occasionally | Both destinations known; turnout only |
| **Modder K** | #22, #41, #51 | active | #22 and #41 have votes. ~~#51 Pastaslov's destination~~ went public 2026-10-02 from their own `#mod-releases` posts, so nothing is left to ask them. #61 The Great Pasta Heist is live |
| **Modder P** | #55 | active | #55 Dealer's Choice went to supporters (10-27, their own release thread). #63 Hold My Bear is live, with its payments taken by another member |
| **Modder L** | #39, #46 | active | Both recent, both his own, both already named by his own posts |
| **Modder O** | #40, #45, #52, #56 | active | #56 Flash Point went to supporters (10-19). #65 Diehard is live, their sixth. **#45 Wolf Pack was attributed to them on 2026-08-30** (msg `1502850378373271692`) |
| **Modder M + Modder R** | #42 | both active | The tag-team crowdfund; either could answer. Modder M's #54 GWOT Classics went to supporters from their own release thread (09-08); its tally is unknown |
| **Modder N** | #48 | active | Plus #57 WMD, live and now the board's largest |
| **Modder H** | #14 | long quiet | Lowest expected reply rate; one crowdfund |
| **Modder D** | ~~**#3**~~ | — | ✅ Closed 2026-08-30 from the moderator's list — #3 is the MCX Spear LT, public, 10 of 14 voted. Nothing left to ask |
| **Modder S** | #59 | active | #59 Spiritus Invictus, their first crowdfund. Its vote closed around 2026-11-28 and its post is down, with no release yet. Wait for the release thread before asking anything |

### Six crowdfunds have no creator recorded at all

**#4, #5, #12** (System 1) and **#44, #49** (System 2) — five, since **#45 was attributed to
Modder O** on 2026-08-30. These need *attribution* before there is anyone to ask, so they belong
with A1/A2/A5 or with any long-standing member. #12 additionally carries the open question of
whether it is the same project as #10.

### Suggested wording

> Hey — I keep a public archive of every Tier 1 crowdfund (dates, who ran them, where the mods ended
> up). It's at <https://dataterminals.github.io/t1-crowdfunds/> and you're credited on it. I've got
> **\<name\>** in there but no idea how big the vote was — do you remember roughly how many people
> voted, and which way it went? Not after the files, just the numbers.

Short, one question, names what it is for, and makes clear it is not a request for content.

---

## Do not ask for

- **Read access to the `*-confirmed` channels, in any form.** Asked and declined 2026-08-25. A
  second, larger pitch would get a firmer no and would spend goodwill that sections A and B need.
- **Anything from the `*-unconfirmed` channels.** They are the confirmation channels and hold
  proof-of-support screenshots — a moderator disabled images there on 2026-03-20 *"because users
  keep on posting personal info in their crowdfund payment posts"* (msg `1484600258473496628`), and
  on 2026-09-10 staff removed file attachments and link embeds there too, for the same reason
  (msg `1547725287847100446`). Nothing the archive needs is in them.
- **Mod files, exclusives, or armoury content.** The archive records *that* something exists and
  where it went. It has never needed the thing itself, and asking would recast every question above
  as an attempt to get supporter-only content for free.
