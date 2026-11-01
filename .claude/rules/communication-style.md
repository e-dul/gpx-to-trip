# COMMUNICATION STYLE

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
- Cite `src/gpx_to_trip/schedule.py:42` and requirement ids (R-02, A-05, D-06c) rather than pasting a block or paraphrasing the specification.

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
> - `ascent_m=None` against a hard limit now yields `max_ascent_unverifiable` instead of passing (R-02: an uncheckable limit must surface).
>
> ```python
> # src/gpx_to_trip/schedule.py
> if limits.max_ascent_m is not None and ascent_m is None:
>     issues.append(Issue("max_ascent_unverifiable", "error", ...))
> ```
>
> **Review:** `uv run pytest` passed; `uv run ruff check .` clean.
