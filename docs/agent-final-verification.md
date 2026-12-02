# AI agent verification

The terminal agent and private web assistant use the existing approved tool contract. The LLM selects one function and typed arguments; Python validates the call; fixed parameterized SQL runs through the dedicated read-only `music_insights_agent` login. The app renderer receives results locally. It does not send result rows back to OpenAI. The model is not provided arbitrary SQL execution.

The terminal tool families cover track rankings by hours/events, monthly summaries, device summaries, and skip rates. Date and device arguments are constrained by the schemas and validation code. Clarification/refusal handles unsupported intent. The private web page reuses the terminal planner and tools after the user opts in to a live request; model calls can incur cost, so the toggle is off by default. The synthetic demo has deterministic logic only, displays that limitation, and does not require an API key.

## Evidence and limits

- Existing recorded live evaluation: 24 synthetic routing/evidence cases run twice (48/48 checks) on October 26, 2026. This historical result is described in [Milestone 5](milestone-5-agent.md); it was not rerun in this task, and is not a broad natural-language accuracy measure.
- Current recorded-plan offline evaluation: 24/24 fixed cases passed on December 2, 2026 against a disposable PostgreSQL fixture; no LLM calls were made.
- Existing recorded real-data verification: 8/8 questions on October 24, 2026, using a private read-only database. The private outputs remain local.
- This task ran offline unit tests and the deterministic demo app test; no OpenAI request or paid API usage occurred.
- Demo deterministic coverage is intentionally narrow: top tracks, monthly listening, device usage, and overall skip-rate summary. It is not an LLM implementation and does not implement robust natural-language date or device filter extraction.
- Multi-turn session state is isolated by Streamlit session and can be reset. Context passed to the LLM consists only of the last validated tool and typed filters; query rows are not included. Full cross-session, browser-concurrency, and adversarial live-provider testing has not been run.

## Security boundaries

The model receives only the question, approved tool definitions, and minimal typed prior filters. SQL is fixed in Python and parameters are bound. The database session is read-only with statement/lock timeouts. Do not expose the private application publicly without authentication and access controls. See [security and privacy](security-and-privacy.md).
