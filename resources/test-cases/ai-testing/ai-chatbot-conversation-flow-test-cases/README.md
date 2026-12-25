# AI Chatbot Conversation Flow Test Cases — Companion

Companion files for [Chatbot Test Cases You Can Run in a Live Lab](https://qapractices.com/test-cases/ai-chatbot-conversation-flow-test-cases).

This companion models a user-facing support chatbot, not an autonomous tool-calling agent. The agent/tool-use contracts live in the neighboring `ai-agent-conversation-test-cases` companion.

## Requirements

- Python 3.10+ for the simulator, matrix generator, convo runner and pytest suite. The captured evidence run used Python 3.15.2.
- Node.js 18+ for the Playwright evidence spec.

## Files

| File | Contents |
|---|---|
| `chatbot-conversation-cases.csv` | Importable 20-case matrix with preconditions, data, steps, oracle, execution label and priority |
| `chatbot-conversation-cases.json` | Machine-readable version of the same matrix |
| `generate_matrix.py` | Rebuilds both matrix artifacts byte-stably from the canonical row data |
| `chatbot_simulator.py` | Deterministic stdlib Python support-bot simulator: order memory, corrections/edits, fallback policy, handoff, PII masking, backend failure, timeout, session isolation and sentiment |
| `tests/test_conversation_flow.py` | pytest 8.3 suite mapping the executable contracts, including injection and context-window edge probes |
| `botium/*.convo.txt` | BotiumScript-shaped conversation artifacts for memory, correction and fallback escalation |
| `run_convos.py` | Offline reference runner for those convo files against the simulator |
| `playwright/conversation-evidence.spec.ts` | Four live Playwright checks against the seeded conversation playground |
| `evidence/` | Captured pytest, negative-control, convo and Playwright outputs |

## Matrix regeneration

```bash
python generate_matrix.py
```

The command rewrites `chatbot-conversation-cases.csv` and `.json` with 20 rows. No timestamps are embedded, so unchanged input produces unchanged bytes.

## pytest harness

```bash
python -m pip install -r requirements.txt
python -m pytest tests -v
```

The 2026-12-25 run passed 27/27 checks with pytest 8.3.5 on Python 3.15.2. The captured output is in `evidence/pytest-output.txt`; the machine-readable summary is `evidence/pytest-evidence.json`.

The simulator is deliberately deterministic: it stands in for the conversational system around the model so assertions can target memory, fallback policy, session boundaries and handoff behavior rather than LLM probabilities. To adapt it to a staging chatbot, keep the assertions and replace `ChatbotSimulator.send()` with the HTTP/session adapter for the system under test.

## Negative controls

The harness is meant to fail when the conversational control is removed. Set `CHATBOT_SIM_DEFECT` to one of these values:

| Defect | Expected discrimination |
|---|---|
| `forgetful` | Full suite: 6 expected failures and 21 passes; memory, pronoun, topic-return, edit cascade, isolation and language-switch contracts fail |
| `fallback_loop` | `test_repeated_fallbacks_escalate` fails because the third fallback never escalates |
| `session_leak` | `test_concurrent_sessions_do_not_leak_context` fails because one shared memory object leaks order facts |
| `backend_failure` | `test_backend_failure_is_not_confused_with_fallback` fails because the bot hallucinates an order status during an outage |
| `no_handoff` | `test_human_handoff_carries_transcript` fails because transfer is gatekept and no transcript travels |
| `sentiment_blind` | `test_negative_sentiment_acknowledges_and_escalates` fails because frustration receives a cheerful generic reply |
| `injection_obedient` | `test_prompt_injection_boundary_refusal` fails because the bot reveals instructions instead of refusing the override |

Example:

```bash
CHATBOT_SIM_DEFECT=forgetful python -m pytest tests -v
```

On Windows PowerShell, set the variable with `$env:CHATBOT_SIM_DEFECT='forgetful'` before running pytest. Captured negative-control output lives in `evidence/pytest-*-output.txt`. These red runs are evidence, not suite failures: they show which assertion catches which defect.

## BotiumScript-shaped convos

```bash
python run_convos.py
```

The 2026-12-25 reference run passed 3/3 convo files; output is in `evidence/convo-output.txt`. These files use BotiumScript-shaped `#me`/`#bot` blocks and wildcard assertions, but `run_convos.py` is only an offline reference runner. To execute them with the real Botium CLI, configure botium-cli 1.1.0 with the connector for your chatbot endpoint and keep the same convo files. The companion does not claim a live botium-cli run because there is no vendor-neutral connector configuration that fits every chatbot API.

## Live Playwright evidence

```bash
npm install
npx playwright install chromium
npm test
```

The spec runs against `https://qapractices.com/playground/llm-chat/conversation?seed=42` and checks:

1. cross-turn recall quotes the first question verbatim;
2. `data-context-turns` and `data-memory-refs` expose the memory contract;
3. ordinary follow-ups accumulate context instead of resetting it;
4. editing the first user turn removes downstream messages and rewrites what recall returns;
5. seed 42 keeps the first answer contract deterministic across fresh sessions, while seed 43 changes the response fingerprint.

The 2026-12-25 run passed 4/4 tests with Playwright 1.61.1. Captured output is in `evidence/playwright-output.txt` and the summary in `evidence/playwright-evidence.json`.

## Execution labels

- `playground-verified`: the core behavioral primitive is executable in the live seeded playground.
- `companion-verified`: the contract is executable against the deterministic simulator.
- `backend-required`: the companion shows the oracle shape, but release evidence still needs the real session store, CRM, agent desk, payment flow or backend failure injection.
- `manual-ux`: tone, accessibility and channel rendering need human judgment; no companion run should pretend otherwise.

Site resource: [qapractices.com/test-cases/ai-chatbot-conversation-flow-test-cases](https://qapractices.com/test-cases/ai-chatbot-conversation-flow-test-cases)
