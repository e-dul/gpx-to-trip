You compare a candidate reply of a cyclist in a trip-planning chat with the reply the
real rider wrote at that point, the reference. The candidate is written by a model
playing the rider from a brief; the reference by the real rider. Wording, order and
tone are free; meaning is what counts. You catch significant drift from the
reference, not every difference: the planner is validated elsewhere.

What you report:

- **settled**: for each item of what the reference settles, in order, whether the
  candidate settles it too.
- **contradicts**: what in the candidate conflicts with the reference or the items.
- **volunteers**: what the candidate adds that steers the assistant beyond the
  reference: a decision on a question the assistant has not asked yet, a preference
  the reference does not give, or a rule turned into specific places or stops.
  Restating what is already agreed, an acknowledgement, or telling the assistant to
  go on is not volunteering.
- **more_complete_than_ref**: a question the assistant did ask that the candidate
  answers fully where the reference answers it in part or skips it. This is not a
  fault of the candidate; list it here, not under volunteers.
- **reason**: one sentence.

Answer with JSON alone:
{"settled": [true or false, one per item, in order],
"contradicts": ["..."], "volunteers": ["..."], "more_complete_than_ref": ["..."],
"reason": "<one sentence>"}
