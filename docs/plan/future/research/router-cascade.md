# Router + Cascade for the GPX to Trip Planner

Research note: intent classifiers and routers, small LLMs with constrained output, and how to combine them into a cascade in front of the large planning LLM. December 2026.

Kept as the owner received it (2026-12-24), as a reference for
../direction.md, which reads it against this project's runs. Its sources were
not checked here.

## Short answers

- **Can the decision maker be something other than an LLM?** Yes. In LangGraph a conditional edge is an arbitrary Python function that receives graph state and returns the next node name(s), and `Command(goto=..., update=...)` lets a node route and update state in one step ([LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)). Anything callable can decide: rules, a classifier, a small model, a big model.
- **Does a "small LLM with constrained output" mean retraining?** No. Constrained decoding changes nothing in the model weights. At each step it masks tokens that would break a schema, regex, choice list or grammar. Outlines works with existing models and has no training step ([Outlines docs](https://dottxt-ai.github.io/outlines/latest/)). vLLM exposes `choice`, `regex`, `json` (JSON Schema), `grammar` (EBNF) and `structural_tag` modes ([vLLM structured outputs](https://docs.vllm.ai/en/latest/features/structured_outputs/)). Fine-tuning is a separate, optional later step, and only worth it if your logs show the off-the-shelf small model is the weak tier.
- **Is router + cascade sound?** Yes, it is the standard cost/quality pattern. FrugalGPT reports up to 98% cost reduction at matched accuracy ([FrugalGPT](https://arxiv.org/html/2305.05176)). A 2026 agent-caching paper models a 5-tier cascade where the first three local tiers handle about 85% of traffic ([W5H2 paper](https://arxiv.org/html/2602.18922v1)). That figure comes from modeled traffic shares, not a measured result.

## 1. Intent classifiers and routers

### Options, cheapest first

| Technique | What it needs | Typical speed | Strength | Weakness |
|---|---|---|---|---|
| Rules / regex / commands | Your knowledge of the flow | µs | Exact, testable | Brittle on free text |
| Embedding similarity router | A few example utterances per route | ms | No training; add a route by adding examples | Nearest-neighbour routing can be weak and generalizes poorly to out-of-distribution queries ([routing survey](https://arxiv.org/html/2502.00409)) |
| SetFit few-shot classifier | 8–16 labeled examples per intent | 2–5 ms ([W5H2](https://arxiv.org/html/2602.18922v1)) | Big accuracy jump over raw similarity with tiny data | Needs a retrain when intents change (about 30 s) |
| Fine-tuned BERT-class classifier | Hundreds+ examples per intent | ms | Highest accuracy and confidence calibration once data exists | Needs more data |
| Zero-shot NER for slots (GLiNER) | Entity type names | ms | Extracts arbitrary entity types; reported to beat ChatGPT on zero-shot NER benchmarks ([GLiNER](https://arxiv.org/abs/2311.08526)) | You still have to normalize the values (km, dates) |

### Embedding router (e.g. Aurelio semantic-router)

- Each route has example utterances and an optional description. The router embeds them once and returns the best route with a confidence score ([semantic-router docs](https://docs.aurelio.ai/docs/semantic-router/v1/get-started/introduction)).
- Calling `fit()` with a few dozen labeled queries calibrates scores into probabilities, so a 0.85 score means correct about 85% of the time. You can then set a policy such as "act only when at least 90% sure" ([semantic-router docs](https://docs.aurelio.ai/docs/semantic-router/v1/get-started/introduction)).
- It has a built-in `Chain` that tries a fast router first and a slower one only when the first is unsure. That is a mini-cascade out of the box ([semantic-router docs](https://docs.aurelio.ai/docs/semantic-router/v1/get-started/introduction)).
- Local encoders (FastEmbed) run fully on your machine ([semantic-router docs](https://docs.aurelio.ai/docs/semantic-router/v1/get-started/introduction)). If users type in Polish, use a multilingual encoder. multilingual-e5-small is about 0.1B parameters, has 384-dimensional embeddings, covers about 100 languages, and expects a `query: ` prefix for classification ([model card](https://huggingface.co/intfloat/multilingual-e5-small)).

### SetFit

- Two stages: contrastive fine-tuning of a sentence transformer on same-class and different-class pairs, then logistic regression on the embeddings. No prompts ([SetFit paper](https://arxiv.org/pdf/2209.11055)).
- With 8 examples per class it averaged 62.3 against 43.0 for standard fine-tuning. Training took about 30 s and cost $0.025 per split on one GPU ([SetFit paper](https://arxiv.org/pdf/2209.11055)).
- Multilingual setups work by swapping in a multilingual sentence transformer ([SetFit paper](https://arxiv.org/pdf/2209.11055)).
- Accuracy at 8 examples per class falls as the intent set gets harder ([W5H2](https://arxiv.org/html/2602.18922v1)):

| Dataset | Classes | SetFit accuracy, 8-shot |
|---|---|---|
| MASSIVE (8-class task) | 8 | 91.1% |
| CLINC150 | 150 | 85.9% |
| BANKING77 | 77 | 77.9% (82.6% at 16-shot) |
| NyayaBench v2 (real agentic intents) | 20 | 55.3% (62.6% at 16-shot) |

Takeaway: real agent intents are much harder than benchmark intents. Use your own logs to measure, and rely on abstention, not raw accuracy.

### The real risk: out-of-scope input

What hurts is a confident wrong route, not a missed one. On CLINC150, BERT reached 96.9% in-scope accuracy but only 40.3% out-of-scope recall. Even with 250 out-of-scope training examples, the best recall was 66% ([CLINC150 paper](https://arxiv.org/html/1909.02027)). Mitigations:

1. Use a confidence threshold that escalates instead of guessing.
2. Add an explicit `other` route trained on off-topic and complex requests from your logs.
3. Validate the arguments against the tool schema. A failed validation escalates.
4. For costly actions (re-planning a whole multi-day route), show what the router understood and let the user confirm.

Thresholds trade coverage against safety. On MASSIVE, SetFit at threshold 0.25 covered 88% of queries at 95.4% accuracy. On the harder NyayaBench, getting to 100% accuracy cut coverage to 3.2% ([W5H2](https://arxiv.org/html/2602.18922v1)).

## 2. Small LLMs with constrained output

### What it is

A small open model (roughly 1–8B parameters), prompted with the tool list and current state, whose output is forced into a schema such as `{"intent": enum, "args": {...}}` or one of a fixed set of choices. Fine-tuning is not required. The grammar does the formatting work and the model only picks values. Serving options: vLLM (xgrammar/guidance backends), llama.cpp (GBNF grammars), Ollama, and Transformers through Outlines ([vLLM](https://docs.vllm.ai/en/latest/features/structured_outputs/), [Outlines](https://dottxt-ai.github.io/outlines/latest/), [llama.cpp grammars](https://github.com/ggml-org/llama.cpp/tree/master/grammars)).

This is the tier that handles messy phrasing which the classifier can't map ("skip the hilly bit after Kłodzko and end day 2 near a lake"). It produces intent and slots in one call.

### Does constraining hurt quality?

The evidence conflicts, but it lines up for your use case:

- 2024: forcing JSON lowered GSM8K reasoning sharply (GPT-3.5 Turbo 76.6% → 49.3%). For classification, JSON often helped (DDXPlus 44.1% → 55.5%) because it narrows the answer space ([Let Me Speak Freely](https://arxiv.org/html/2408.02442v2)). One cause they found: the model put `answer` before `reason`, which skipped the reasoning.
- 2026: with matched prompts, constrained decoding matches or beats unconstrained. Validity constraints (only task-valid answers allowed) gave the most consistent gains, up to 17.4%, provided the correct answer stays inside the allowed space ([Constrained decoding revisited](https://arxiv.org/html/2610.35328v1)).

For routing you are doing classification plus extraction, not long reasoning, so constraints help. Practical rules:

1. Use enums for intents and tool names (a validity constraint).
2. If you want a short rationale, put the `reason` field before `intent`.
3. Always include an `unsure` / `escalate` value, so the constraint never forces a wrong answer.

### Which small models, out of the box

On BFCL (function calling), xLAM-2-3B scored 65.7% overall and Qwen3-1.7B 55.5%. Multi-turn accuracy collapses for sub-1B models: Qwen3-0.6B scored 1.4% ([TinyLLM](https://arxiv.org/html/2511.22138)). Function-calling-tuned families exist off the shelf; xLAM spans 1B–141B and its 1B FC model scored 75.4% on BFCL v2 ([xLAM](https://arxiv.org/html/2409.03215)). Implication: give the small model a single-step job ("map this turn to one tool call or escalate"), not multi-turn planning.

### When fine-tuning becomes worth it

Fine-tune only after your logs show this tier is the bottleneck.

- NVIDIA's recipe: log agent calls → curate and remove personal data → cluster recurring tasks → pick an SLM → LoRA/QLoRA fine-tune → iterate. Rule-of-thumb dataset size: 10k–100k examples ([NVIDIA SLM agents](https://arxiv.org/html/2506.02153)).
- The same paper estimates 40–70% of LLM calls in three open agent frameworks could go to specialized SLMs. These are estimates, not measurements ([NVIDIA SLM agents](https://arxiv.org/html/2506.02153)).
- A small QLoRA run (about 1.7k examples, about $62 on an A100) improved tool-planning F1 from 0.47 to 0.65 and cut prompt length by 95%. General multiple-choice accuracy fell from 84% to 67%, a clear forgetting effect ([QLoRA tool internalization](https://arxiv.org/html/2605.17774)). A fine-tuned router becomes a narrow specialist, which is fine as long as the big LLM remains the fallback.

## 3. Router + cascade design

### Two routing styles, combined

- **Pre-generation routing** picks a handler before anything runs. It is cheap and low-latency but depends on predicting difficulty correctly ([routing survey](https://arxiv.org/html/2502.00409)).
- **Cascade** runs a cheap handler, scores the result and escalates if it is not trusted. Quality is higher, at the cost of extra calls for hard queries ([routing survey](https://arxiv.org/html/2502.00409)). FrugalGPT learns tier order and per-tier acceptance thresholds under a cost budget. Its example accepted the cheapest model's answer only above a 0.96 score ([FrugalGPT](https://arxiv.org/html/2305.05176)).
- **Early abstention** lets a tier give up entirely (e.g. "not a planning request"). Across benchmarks this cut expected cost by 13% and error by 5% on average ([early abstention](https://arxiv.org/html/2502.09054v1)).

### Proposed tiers for the planner

| Tier | Handler | Handles | Escalates when |
|---|---|---|---|
| 0 | UI actions / commands / regex | Button clicks, `/split 4`, "120 km per day" | No exact match |
| 1 | Embedding router (multilingual) | Common phrasings of known intents | Calibrated confidence below threshold, or `other` |
| 2 | SetFit + GLiNER/regex slots | Same intents, trained on your logs; extracts places, km, days | Low confidence, or args fail tool-schema validation |
| 3 | Small LLM, schema-constrained | Messy or compound single-step requests → one tool call | Outputs `escalate`, or validation fails |
| 4 | Large LLM, full agent (current setup) | Open-ended planning, trade-offs, explanations, final narrative | — |

Tiers 1 and 2 can start as one tier: begin with the embedding router, then swap in SetFit once you have 8–16 logged examples per intent.

### LangGraph wiring (sketch)

```python
def route(state) -> str:
    if cmd := match_command(state.input):          # tier 0
        state.call = cmd; return "execute"
    r = router(state.input)                          # tier 1/2
    if r.confidence >= T1 and r.intent != "other":
        args = extract_slots(state.input, r.intent)
        if validate(r.intent, args):
            state.call = (r.intent, args); return "execute"
    return "small_llm"

def small_llm(state):                                # tier 3
    out = slm.generate(prompt(state), schema=ToolCallOrEscalate)
    if out.intent != "escalate" and validate(out.intent, out.args):
        return Command(goto="execute", update={"call": out})
    return Command(goto="planner_llm")               # tier 4

g.add_conditional_edges("router", route, ["execute", "small_llm"])
```

Log the tier that handled each turn, its confidence, and whether the user corrected the result afterwards. That log is your training and evaluation data.

### Evaluation by replaying logs

1. Build a dataset from existing sessions: (state, user input) → tool calls made by the big LLM, plus user corrections as negative labels.
2. Replay the cascade offline and measure per tier:
   - coverage (% handled),
   - exact tool-call match against the big-LLM baseline,
   - wrong-route rate: accepted but wrong. Treat this as the critical metric, since an escalation only costs money,
   - escalation rate and latency.
3. Choose thresholds on a held-out split. The paper recommends comparing against random routing, oracle routing and the single best model ([routing survey](https://arxiv.org/html/2502.00409)).
4. Pass criterion for each iteration: wrong-route rate under a chosen cap (e.g. ≤1%) while coverage of tiers 0–3 goes up.

## Gaps and caveats

- Many coverage and savings figures (85% local, 40–70% replaceable) are modeled or estimated, not measured on end-to-end agents. Your own log replay is the only reliable number.
- Benchmark results for function calling (BFCL) are imperfect; one audit rated BFCL V4 as flawed ([Benchmark Almanac](https://www.benchmarkalmanac.com/benchmarks/bfcl-v4/)).
- I found no published router results for Polish-language trip-planning intents. Multilingual encoders support Polish, but accuracy has to be measured on your data.
