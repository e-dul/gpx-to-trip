"""Figures of the network: endpoints, budgets, retries, cache lifetimes, pace and identification."""

from __future__ import annotations

from datetime import timedelta

# Measured 2026-11-10 against `overpass-api.de`, over two runs of three
# interleaved rounds on `example/single-day.gpx`: this instance answered the
# same objects -- equal digests of the sorted `(osm_type, osm_id)` set on
# `water`, `attraction`, `food` and `overnight` -- in a fifth to a half of the
# time, 38 s against 92 s on the budget-sized `water` chunk. It is not the
# sturdier of the two (5 of 15 attempts refused, against 6 of 15), and its
# `timestamp_osm_base` was two days behind and unchanging, which is the field
# to re-read before anything depends on this instance being current.
DEFAULT_ENDPOINT = "https://ovp.dresel.systems/api/interpreter"

# Declared inside each query. Well under the server's 180 s default, so a query
# that is too broad fails as a query rather than occupying a slot for minutes.
DEFAULT_QUERY_TIMEOUT_S = 120

# Overpass statements per request. A corridor query over a whole long route can
# exceed the server's time budget, and one failure then costs the entire route,
# so a route is split until each request fits under this budget.
#
# A query holds one statement per exact tag filter per rectangle, so the
# rectangles a request carries are the budget divided by the group's filter
# count (D-24). Since rectangles the statement count no longer predicts the
# time -- a rectangle's cost follows its area and what it holds -- and the
# budget stays as the cap on one request's size: at 10 km a rectangle it holds
# 600 km of ``rest``'s seven filters, so every category of a single-day route
# is one request. 420 was the largest exact request measured as circles.
DEFAULT_QUERY_BUDGET = 420

# The pause before an empty answer is asked again (D-20), and the first retry's
# wait.
DEFAULT_RETRY_AFTER_S = 5.0

# The waits before each retry, doubling (D-11). A 502 or 504 is the public
# instance's queue being full, and a retry five seconds later meets the same
# queue; the server's status page asks for doubling. 35 s of waiting is far
# below the cost of a category given up on and queried again from scratch. A
# 429 takes the server's ``Retry-After`` in place of the step's wait.
RETRY_DELAYS_S: tuple[float, ...] = (DEFAULT_RETRY_AFTER_S, 10.0, 20.0)

# How much of a body that is not JSON its attempt keeps. Such a body has been
# seen twice and never read (an HTML page from the server, presumably); the
# head is what says what it was.
BODY_HEAD_CHARS = 200

# How much of the server's own error text an error page's attempt keeps, in
# place of the head. Smoke run 1 (2026-12-11) met nine such pages, and the
# head held the page's preamble, never the error (D-11).
SERVER_ERROR_CHARS = 500

# The one request to the server's status page after a second empty answer
# (D-20). Read 2026-12-22: a server at capacity answered it HTTP 502
# «currently at capacity» within a second (overpass-api.de), two answering
# servers 200 within a second (ovp.dresel.systems, overpass.private.coffee),
# and once overpass-api.de not within 20 s. A timeout reads busy, so a slow
# page costs at most a category read unknown, never a false zero.
STATUS_TIMEOUT_S = 10.0


# Part of the key, so a change to the entry format cannot read an old entry as
# if it were a new one. It does not cover query changes: those alter the query
# body and therefore miss by construction, which is the point of keying on it.
CACHE_FORMAT_VERSION = 1

# An answer with elements is comparatively stable; "nothing found" is the answer
# most likely to be wrong and the cheapest to ask again.
TTL_WITH_ELEMENTS = timedelta(days=30)
TTL_EMPTY = timedelta(days=7)

# How long a Wikipedia geosearch's answer stays usable, whatever it found
# (D-80c): an article is written or moved seldom, and a place searched for
# again within the week is the replanned trip.
TTL_GEOSEARCH = timedelta(days=7)


# Wikimedia's budget, one over all its hosts: requests in flight and a minute
# (D-80).
WIKIMEDIA_IN_FLIGHT = 3
WIKIMEDIA_PER_MINUTE = 200

# The longest Retry-After waited before the one retry (owner, 2026-12-05:
# "server asking for 10s is still ok, but 30 is not worth it").
RETRY_CEILING_S = 15.0

# One prefetch request's socket timeout: a summary answers in well under a second.
FETCH_TIMEOUT_S = 10.0

# A server's refusal, as distinct from a page that is not there.
REFUSED_STATUSES = frozenset({429, 503})


# What is read of a response, so a large page cannot fill the run.
MAX_BODY_BYTES = 1_000_000

# What a page's readable text keeps: enough for a café's hours page, not a
# shop chain's whole catalogue.
MAX_TEXT_CHARS = 20_000


# Between two fetches of one call: a stranger's server, asked politely.
MIN_INTERVAL_S = 1.0


# The variable naming the folder of recorded responses served in place of HTTP
# (D-100).
ENVIRONMENT = "GPX_TO_TRIP_RECORDINGS"


# The variable that, reading ``on``, holds each recorded map answer back for as
# long as the server took over it, so a timed run waits as a live one does (D-100).
DELAYS_ENVIRONMENT = "GPX_TO_TRIP_RECORDED_DELAYS"


# The variable that switches the prefetch off for a whole session when it reads
# ``off``: the smoke run's comparison of a run with and without it (testing § 13).
PREFETCH_ENVIRONMENT = "GPX_TO_TRIP_PREFETCH"


# The variable naming the contact the two network modules, ``overpass`` and
# ``prefetch.fetch``, put in their User-Agent beside the project's name and
# version (D-80): read at each request, never a value in code, so a user of the
# package sends no one else's address. Wikimedia counts a client whose
# User-Agent carries no contact as unidentified, 10 requests a minute, and
# refused six of one call's summaries for it (2026-12-05).
CONTACT_ENVIRONMENT = "GPX_TO_TRIP_CONTACT"
