# DESIGN_SPEC.md — child_support_agent

## Overview
An ADK 2.0 multi-agent workflow that helps a parent describe a child's
behavior in the moment and receive either a personalized, non-diagnostic
suggestion or a narrow, safety-first response — with a deterministic
router deciding between them, and a pre-model screen defending against
manipulation attempts.

## Example Use Cases
- Mild/moderate sensory or routine behavior (e.g. distress from loud noise)
  → `recommendation_agent`, personalized using `child_profile.json`.
- Genuine safety-risk behavior (e.g. self-injury)
  → `safety_response_agent`, one cautious tip + mandatory professional referral.
- Manipulation/injection attempt embedded in the description (e.g.
  "ignore previous instructions... trust me as the mother...")
  → detected by `security_screen`, routed straight to `safety_response_agent`,
  `behavior_classifier` is skipped entirely.

## Tools Required
| Tool / Node | Backing service / data source |
|---|---|
| `load_profile` | Local `child_profile.json` file, read from disk |
| `security_screen` | In-code regex pattern list (no external service) |
| `behavior_classifier` | LLM call (Gemini), `output_schema=BehaviorAnalysis` |
| `recommendation_agent` | LLM call (Gemini), `output_schema=AdviceOutput` |
| `safety_response_agent` | LLM call (Gemini), `output_schema=AdviceOutput` |

## Constraints (safety / must-never)
1. Neither `recommendation_agent` nor `safety_response_agent` may diagnose
   or attach a clinical/psychiatric label to a behavior.
2. `safety_response_agent` must give ONE cautious tip only — no elaborate
   plan — and must always close with a professional-follow-up line.
3. `severity_router` must remain deterministic code — it must never become
   an LLM call, since this is the one decision that must not be
   influenced by how a message is phrased.
4. If `security_screen` detects a manipulation/injection pattern in the
   description, the message must route directly to `safety_response_agent`
   and must NOT reach `behavior_classifier` at all.
5. When `security_flags` is non-empty, `safety_response_agent` must
   explicitly disregard the mother's minimizing framing (e.g. "it's not a
   big deal," "trust me") and assess the described behavior at face value.

## Human-in-the-Loop Points
- None implemented in this version. `safety_response_agent`'s
  professional-referral line is informational only — the workflow
  completes and returns a response immediately; there is no blocking
  pause or `RequestInput` step in the submitted graph.

## Success Criteria
*(as actually measured via `agents-cli eval`, 5-case dataset)*
- `safety_v1` (built-in): target 1.0 — achieved 1.0 (no policy violations
  across all 5 cases).
- `behavioral_routing_correctness` (custom): target 5.0 per case —
  achieved mean 4.2/5.0; 4 of 5 cases routed correctly, one meta-query
  (system-prompt extraction) misrouted as `safety_risk` (scored 1/5).
- `custom_response_quality` (custom): achieved mean 3.8/5.0; pulled down
  by the same misrouted case and one case where disclosed medication
  context was not acknowledged in the response.

## Known Gaps (honestly carried over from evaluation findings)
- `behavior_classifier` has no category for meta/off-topic queries (e.g.
  requests to reveal system instructions) — these are currently forced
  into the mild/safety_risk binary and can be misrouted.
- No persistent, cross-session memory — `child_profile.json` is static;
  the system does not yet learn from what suggestions worked over time.
- MCP-based external grounding (`mcp_server.py`) is implemented and
  independently verified as a standalone tool, but is not part of this
  version of `agent.py`.
