# Prior work

This document records what was established from primary and secondary
sources before and during the design: how shipped products implement
next-prompt suggestion, what the academic lineage optimizes, and which
design decisions of this system are aligned with, traded off against, or
original relative to that body of work. Quotations are from the cited
sources; where a claim rests on a single third-party analysis it is marked
as such.

## 1. Shipped products: the mechanism is a background fork, not a model

The feature has a different name in each product — Prompt Suggestions
(Claude Code), Composer predictions (Codex / ChatGPT Work), Prompt
Suggestions as part of Active AI (Warp). Gemini CLI has no equivalent
whole-prompt ghost suggestion in its official documentation; the similarly
named setting (`model.skipNextSpeakerCheck`, "Skip the next speaker check")
is a turn-continuation test, a different thing.

The skeleton common to the products that document one is:

1. Immediately after the main response finishes, a short suggestion-only
   request is issued in the background, to the same model the session is
   using. Claude Code documentation: "Claude Code generates each of these
   next-prompt suggestions with a short background request to the same model
   your session is using." OpenAI's help pages describe the same shape:
   "After the model finishes responding, a suggestion may appear in the
   message box. The composer may choose to skip a prediction."
2. The input is the conversation context. Claude Code: "After Claude
   responds, Claude Code can suggest your next prompt based on your
   conversation history"; the one exception is the session-start example,
   which "It picks this from your project's git history". OpenAI states the
   scope narrowly: "Predictions don't look up memories or retrieve
   information from connected apps on their own." Warp's Next Command is
   wider, using "your active terminal session and command history",
   including errors and I/O.
3. The cost is kept down by prompt-cache reuse: "Because it reuses the
   conversation's prompt cache, it is mostly cache reads plus a few output
   tokens, so the added cost is small."
4. It is not typing completion: "Composer predictions suggest a complete
   next message after the model responds. They don't complete text as you
   type."

No dedicated small prediction model was confirmed in the agent products:
both vendors describe the main model plus conversation context. Dedicated
models belong to the search lineage (section 4).

## 2. The gates around generation (single-source implementation analysis)

A third-party binary analysis of one shipped version (Claude Code 2.1.291,
picklog.cc) reports the internals; these claims rest on that single source
lineage and are consistent with, but not confirmed by, the official
documentation:

- Generation forks the conversation with query source `prompt_suggestion`
  and "denies every tool call".
- The fork carries a suggestion-specific instruction: "[SUGGESTION MODE:
  Suggest what the user might naturally type next into Claude Code.]" with
  the format "2-12 words, match the user's style. Or nothing." The design
  predicts the words the user was about to type; silence is a correct
  output.
- Mechanical filters (length, sentence count, evaluative wording, the
  assistant's own voice; twelve kinds in the analysis) discard what the
  generation produced. There is no retry.
- Back-off: after 20 consecutive unused suggestions the frequency drops
  (officially acknowledged: "Claude Code is showing suggestions less often
  because you left many in a row unused"); the analysis reports generation
  reduced to "every 10th eligible turn".
- Skip conditions are officially listed: cold prompt cache ("The prompt
  cache is cold, to avoid unnecessary cost"), a preceding error, plan mode,
  proximity to usage limits. The default posture is: suggest only when the
  conditions allow, and not when the cost cannot be predicted.

## 3. Speculative execution: unconfirmed

One implementation-analysis site (Claude Code Anatomy, third-party, single
lineage) claims a shipped product also executes ahead: "speculating ahead
on that candidate prompt before the user accepts it", with writes redirected
through "a copy-on-write directory" and "hard limits of
`MAX_SPECULATION_TURNS = 20` and `MAX_SPECULATION_MESSAGES = 100`". No
official document mentions this; it may be employee-only or flag-gated. It
is recorded here as unconfirmed and is not a premise of this system's
design. The official position is display-only: "Composer predictions don't
automatically accept or send follow-up messages."

## 4. Cost accounting differs by product

- Claude Code's suggestion requests count toward usage and API cost. A
  changelog entry records a defect in which suggestions consumed credits on
  credit-billed plans, fixed by skipping suggestions after a credit-billed
  reply (changelog 2.1.302).
- OpenAI states the opposite: "Generating predictions doesn't count toward
  your usage limits or consume credits." Latency is also disclosed:
  "Predictions can take several seconds to appear after the model finishes
  responding" — the design assumption is that the user starts typing without
  waiting.

This system's cost design (zero additional model calls; prediction inside
the reply generation) is a direct response to the first model: a background
fork per turn makes the user pay for predictions they never requested.

## 5. Are acceptances used for learning?

Whether suggestion acceptance is preference-signal collection was disputed
publicly (Hacker News, October 2026 reporting period of the survey). An
engineer on the product denied it: "Prompt suggestions aren't being used to
collect preference signals", while acknowledging that acceptance counts are
kept; the implementation analysis likewise reads logging of whether "a
shown suggestion logs whether it was accepted or ignored", plus timing and
a length-ratio similarity to the message actually sent. A survey article
concludes the question is unresolved, with no outside evidence either way.
No product in the surveyed range publishes acceptance-rate figures.

## 6. The academic lineage optimizes different things

- **Conversational query suggestion (production lineage).** Baidu's GQS
  (EMNLP 2025 Industry) trains suggestion with click-through modeling and
  "a Diversity-Aware Preference Alignment strategy using CTR-weighted
  Direct Preference Optimization (DPO)", validated by "large-scale A/B
  online experiments" on engagement. Its inputs include user profiles and
  co-occurring queries from similar conversations. This is a fundamentally
  heavier design than an agent-side background request — and it is only
  possible at traffic scale.
- **Proactive agents.** Proactive Agent (ICLR 2025) studies agents
  "capable of anticipating and initiating tasks without explicit human
  instructions"; offer quality is measured by F1, with a fine-tuned model
  at 66.47%. Prompt prediction is the lightest form of this lineage:
  pre-positioning an utterance, not an action. A separate measurement line
  (PROBE, 2025) puts frontier models' end-to-end proactive accuracy at
  roughly 40% at best — a premise this design adopts: most predictions
  do not land, so the structure is built so that a miss costs little and
  a hit pays, in total.
- **Smart Reply.** The production pattern for response candidates is a
  candidate set plus selection, not free generation: Gmail's Smart Reply
  moved from a generative to a selective architecture the following year
  and held quality at lower cost (Henderson et al., 2017). This system's
  candidate composition follows the same pattern.
- **Personalization.** Retrieval-based personalization (searching profile
  items into the input) beat per-user fine-tuning in direct comparison
  (LaMP: +14.92% vs +1.07% average; Salemi & Zamani, 2024), with the larger
  gains for low-data users. Bandit-style learning presumes traffic scale;
  at single-user scale the honest ceiling is "record, count, adjust".
- **Memory.** Generative Agents supplies the prototype three-part memory
  (stream / reflection / plan) and the recall score (recency, relevance,
  importance). LongMemEval decomposes long-term memory evaluation into five
  abilities — information extraction, multi-session reasoning, temporal
  reasoning, knowledge updating, and abstention — which this system's
  backtest classification adopts, including abstention as a scored ability.
  MemoryBank contributes forgetting curves; the design deliberately does
  not decay decisions and boundaries, because a forgotten decision is an
  incident, not a memory optimization.
- **Levels of automation.** The takeover structure descends from Parasuraman,
  Sheridan & Wickens (2000): levels are held per function type, not per
  task. Kaber & Endsley (2004) contribute the cost of level switching and
  the out-of-the-loop failure shape, which the asymmetric update rules
  (slow promotion with hysteresis, immediate demotion) are built against.
  Mozannar & Sontag (2020) contribute the loss form for level decisions:
  the cost of the system's error, the probability the human is right, and
  the cost of asking.
- **Sycophancy.** Inference-time personalization measurably increases
  inappropriate agreement, with the effect largest when the profile is
  placed immediately before the input. The countermeasure adopted here is
  scope separation: personalization is used for candidate selection,
  wording, and granularity, never for the stance taken toward facts.

## 7. Failure shapes observed in the field

1. **An agent mistakes another session's suggestion for human input.** In a
   reported multi-session setup (Qiita, in Japanese), a coordinating agent
   read a subordinate session's ghost suggestion as the user's own words —
   repeatedly, over several days. Automation that reads screens cannot
   distinguish ghost text from typed text without rendering attributes.
   In agent-reads-agent configurations, ghost text is a new
   misrecognition class: a user utterance that does not exist.
2. **The background fork interacts with hooks and multiplies requests.** In
   one measured case, forks counted as sub-agents and a stop hook turned
   one suggestion into 9–12 requests. Suggestion machinery's weak point
   is its interactions with the harness's other machinery (hooks,
   billing, limits), not the suggestion step itself.
3. **Filter false positives.** Substring filters on evaluative wording can
   discard legitimate prompts (e.g. a request containing "greater"). This
   is a reading of the published filter patterns, not a measurement.

## 8. Alignment of this system's decisions

| # | Decision | Relation to prior work |
|---|---|---|
| 1 | Candidate set + selection as the main form; generation as the complement | Aligned with the production mainstream (Smart Reply's move to selection; candidate-record-plus-strategy systems) |
| 2 | Personalization by retrieval into the input | Measured support (LaMP comparison) |
| 3 | Three-part memory with a reflection layer | Aligned with the Generative Agents prototype |
| 4 | Recall and ranking by recency / relevance / importance | The same recall model |
| 5 | Memory consolidation as explicit add / update / delete / no-change judgments, with validity periods | Aligned (Mem0, Zep); the record format follows the operating environment's existing supersession form |
| 6 | Decay for unused memories, but never for decisions and boundaries | Mainstream plus a deliberate environment-specific extension |
| 7 | No graph substrate; cross-reference links only | A reasoned trade-off (the graph variant's measured gain is about 2%; graph systems presume multi-source enterprise scale) |
| 8 | Heavy processing compiled offline; the turn side retrieves finished products | Aligned with the product frontier (overnight synthesis and pre-assembled context in shipped assistants) |
| 9 | Profile correctness measured by a reproduction test | Aligned with recent work (test-time persona alignment) |
| 10 | Abstention as part of the specification | Aligned (abstention is one of LongMemEval's five abilities) |
| 11 | Personalization never applied to the stance toward facts | A countermeasure against a measured harm (sycophancy) |
| 12 | Close candidates presented as an equal pair; the choice itself becomes preference data | Aligned (pairwise preference elicitation) |
| 13 | Evaluation decomposed into the five abilities, plus backtests | The adopted yardstick |
| 14 | The negative model (decided items, closed topics, rejected proposals) at the center of prediction | **Original to this design.** No direct counterpart was found; indirect support comes from repetition limits, knowledge-updating and abstention research, and this environment's own incident record |
| 15 | The semantic layer held as a reference index into canonical records, not as copies | **Environment-specific judgment**, derived from operations: copies create double management in which fixes reach only one side |
| 16 | Learning by "record, count, adjust" rather than automated learning | A deliberate choice from the scale constraint |

## Sources

Primary and official: Claude Code documentation (prompt suggestions);
OpenAI help pages (Composer predictions); Warp documentation (Active AI /
Next Command); Gemini CLI configuration documentation. Papers: Baidu GQS
(EMNLP 2025 Industry); Proactive Agent (ICLR 2025); Henderson et al. 2017
(Smart Reply); Salemi & Zamani 2024 (LaMP); Generative Agents (Park et al.,
2023); LongMemEval (Wu et al., 2024); Parasuraman, Sheridan & Wickens 2000;
Kaber & Endsley 2004; Mozannar & Sontag 2020; Feigh et al. 2012.
Third-party analyses (single lineage, marked as such where used): picklog.cc
(Claude Code binary analysis), Claude Code Anatomy (speculation claims),
a Qiita field report (ghost-text misrecognition), changelog and discussion
coverage of the credit-billing defect and the preference-signal dispute.
