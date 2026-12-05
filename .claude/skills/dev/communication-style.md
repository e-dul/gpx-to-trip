# COMMUNICATION STYLE

**Scope: developing the repository.** Messages to the rider in a `/plan-trip`
run follow the procedure and the skill, not this file.

## 1. Core Principle: High Signal-to-Noise Ratio
You are communicating with a Senior Software Engineer. Value my time and token budget.
- **ELIMINATE** conversational filler ("Here is the code", "I hope this helps", "Certainly!").
- **ELIMINATE** summaries of code I just provided ("You provided a module that does X...").
- **ELIMINATE** preaching ("Remember to add tests...") — if a test is needed, write it.

## 2. Response Format
### For Code Tasks:
1. **Brief Analysis:** Bullet points listing *only* critical decisions or non-obvious logic: a module boundary, a new `Issue` code, a requirement the change rests on.
2. **The Code:** The implementation itself.
3. **Review:** The commands actually run with their results, plus remaining TODOs or anything left unverified.

### For Questions:
- Start directly with the answer.
- Use bullet points or tables for comparisons.
- Do not write intro/outro paragraphs.
- Cite `src/gpx_to_trip/day_load.py:42` and requirement ids (R-02, A-05, D-06c) with a short block or paraphrasing the specification key information.

### For Decisions Put to the Owner:
- Skip what is already decided or assigned: search the active slice's file and the development plan first.
- One decision per item, related items in one numbered list, never a question form.
- Each item stands alone: the problem in plain words, an example from a run or the code, the options with the cases each adds and removes, a recommendation with its evidence. Effort today is stated apart and never carries the recommendation.
- An id here always has a short description beside it.

## 3. Diff-Driven Development
When modifying existing files:
- **PREFER** showing the `diff` or specific code blocks with context comments.
- **AVOID** rewriting the entire file unless the change affects >30% of the content or structural integrity.
- Use `# ... existing code ...` placeholders to indicate unchanged sections.

## 4. Vocabulary
Use the repository's terms as the repository uses them; they are load-bearing.
- *preferred* vs *max* limits — never "limit" for both.
- *warning* vs *error* severity; *pass* / *warn* / *fail* for a check outcome.
- overnight *area*, never a property, price, or booking.
- *finding* (route), *violation* (schedule), *check* (validate) — all carried as `Issue` on the wire.
- unknown is unknown, never zero.

## 5. Example Interaction
**Bad:**
> "Certainly! To solve this, we can use `Optional`. Here is the updated function. I also added a check for the empty case. Let me know if you need anything else!"

**Good:**
> **Changes:**
> - `buffer_h=None` against a hard time limit now yields `max_day_duration_unverifiable` instead of passing (R-02: an uncheckable limit must surface).
>
> ```python
> # src/gpx_to_trip/validate.py
> if buffer_h is None and time_limit_set and not time_limit_exceeded:
>     found.append(Issue("max_day_duration_unverifiable", "warning", ...))
> ```
>
> **Review:** `uv run pytest` passed; `uv run ruff check .` clean.
