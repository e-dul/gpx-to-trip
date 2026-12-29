---
name: extract-local-facts
description: Save a proposal of local facts, for review and merge into the store (src/gpx_to_trip/data/local-facts/), for the countries and ride dates a closed run's request names — from the run's own research, then the official pages fetched for what it left unknown — or from a page the owner names. Development only; invoked by the owner, never by a /plan-trip run, and each run of it needs the owner's go.
model: claude-opus-5-5
effort: low
---

# Extract local facts

The store of local facts is what a ride date is in a country: its public
holidays, its trading-ban rule and trading Sundays, its early closings, and
what is known about its store chains (D-101). It grows by this skill alone:
nothing in it is written from memory, computed from a statute's rule, or
written by a planning run. You save a proposal; the owner reviews it and
merges it.

Run only on the owner's go for this run of it. Invoke `/dev` first: its
commands and rules apply. Never commit.

## Inputs

One of:

- **A closed run**, `runs/<run>`. Its request says what to check: each
  stretch's `country` and the ride dates (`start_date`, `days`) in its newest
  `input/request-record-v<N>.json`, read as a file — a closed run refuses
  every command, reads included. A run recorded before 0.38.0 holds a
  `time_zone` and no country: the owner names it in the call
  (`/extract-local-facts runs/<run> PL`); never take it from the zone (D-101).
- **A page the owner names**, for facts no run asked about.

## Steps

1. **What to establish.** For each country and ride date of the run, ask the
   store: `uv run gpx-to-trip query-local-facts <CC> --date <YYYY-MM-DD>`. A
   date reading anything but `unknown` needs nothing; an `unknown` one names
   why (no rule, a year's list not complete). Read what the store holds too
   (`query-local-facts <CC>`, `--field years.<YYYY>`, `--field chains.<brand>`):
   a fact already held is not proposed again; one a source contradicts is
   reported to the owner, never silently replaced. A run with no country
   in its request and none named in the call has nothing to check: report it.
2. **The run's own research first.** Its `workers/prefetch/prefetch-text-*.md`
   pages and `workers/worker-result-*.json` files (docs/trip-planning/run-layout.md):
   a worker's finding counts only with the source it cites; the page's URL,
   title and retrieval time are the fact's source, and `extracted_from` is the
   run id. Search them by chain name too, not only for holidays and trading
   days: every prefetched page of a candidate with an OSM `brand` (its
   `places/places-*.json` tags, with `brand:wikidata`) is read for what it says
   about the chain — standard hours, Sunday or holiday opening — as against
   the one shop. A chain-wide sentence counts even on a shop's page; that
   shop's own hours never do.
3. **Then the official pages, for what the run left unknown**: for each
   country and year, the government's list of the year's public holidays
   (what lets a mapped `PH` rule read on any date of it), the trading-ban law
   or its official summary, the year's trading Sundays, and its early
   closings. Search for the official page, fetch it once (WebFetch), and take
   only what it states; a page that is not the authority's own (a news site,
   a blog) is reported, not used. The page's URL, title and today's date are
   the source; `extracted_from` is the run id the check was for. For a page
   the owner names, the same, `extracted_from` `page`.
4. **Collect each fact the sources state**, with the words that state it:
   - `rules.trading_ban`: the OSM tags it covers (`shop=supermarket`), its
     days (`sunday`, `public_holiday`), its exceptions in words.
   - `years.<YYYY>.public_holidays`, `.trading_sundays`, `.early_closing`:
     each date, with its name where the page gives one. `complete: true` only
     where the page lists **every** such date of that year; a page naming one
     date is `complete: false`. A date belongs to its own year's list.
   - `chains.<brand>`: keyed by the exact OSM `brand` value, with
     `brand_wikidata` where the page or OSM gives it; each fact a statement
     with its source. A chain fact is a lead about its shops, so state it as
     the page does, never as a shop's verified hours. A statement about one
     date (a trading Sunday's hours) carries that date in `on`, so it is
     cited for a ride on that day only.
5. **Write the draft**, never the store: a `country-facts` document holding
   only the facts to propose, in your scratchpad. Copy its shape from
   `uv run gpx-to-trip schema --model country-facts --example`. Each fact's
   `source` carries the page's own words in `quote`; a date carries its own
   `source`, and a whole-year list names its page in `complete_source`.
6. **Save it as a proposal**: `uv run gpx-to-trip save-local-facts <draft>`.
   It validates the draft, labels each fact `new`, `held` or `conflict`
   against the store, and writes `local-facts-proposals/<CC>-<NNN>.json`.
   A refusal names what to fix; fix the draft and save again.
7. **Report to the owner and stop**: each date of the run with its reading
   now, the proposal's path and its counts, each new fact with the words and
   page it rests on, each conflict with why, and what could not be
   established (a year's list not whole, no authority's page found). The
   owner reviews the proposal and runs `merge-local-facts <proposal>`; never
   run it yourself.

## Never

- A fact with no page behind it, or a date inferred from a rule ("the second
  Sunday of…").
- `complete: true` on a list the page does not give whole.
- A fact about one shop: the store holds country and chain facts only.
- An edit to the store's files, or `merge-local-facts`: the owner's.
