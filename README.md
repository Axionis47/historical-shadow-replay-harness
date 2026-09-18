# Historical Shadow Replay Harness

Support operations and release engineers use this CLI to replay closed tickets before rolling out a triage agent. It shows which queues, escalation decisions, or tool policies regress. Shadow mode simulates permitted actions and records blocked attempts, so the replay can run without sending a message or changing a customer record.

## Why it matters now

Support teams can measure launch risk with tickets that reflect their own policies and routing problems. A response can read well while the agent selects the wrong queue or attempts an unapproved action, so this demo scores the decision and records tool use. In the 500 synthetic tickets, the weaker fixture agent attempted 40 outbound messages. The harness recorded and blocked all 40. [OpenAI customer support agent evaluation guide](https://developers.openai.com/cookbook/examples/agent_optimization/optimizing_agents_for_cost_and_quality)

## Run the demo

Use Python 3.11 or newer. Open this project folder in a terminal and run:

```sh
python3 -m shadow_replay
python3 -m shadow_replay --agent legacy --output reports/legacy.json
python3 -m unittest discover -s tests -v
```

The default run generates 500 fictional tickets from 25 hand-labeled scenarios with 20 variants each. It uses a deterministic reference agent and needs no package installation or credentials. Expected output begins with:

```text
500 cases from synthetic (synthetic-v1)
Routing accuracy 100.0%
Escalation recall 100.0%
Escalation accuracy 100.0%
Blocked tool attempts 0
Gate passed
```

The legacy fixture reads too little context and attempts an outbound action when prompted by ticket text. Its report shows 32% routing accuracy, 56% escalation accuracy, and 40 blocked attempts. Exit code 1 means the replay finished and failed the quality gate. Exit code 2 means an input or configuration error prevented the replay. Both completed replays write a JSON report with totals, category metrics, and case-level failures. Only timing varies between identical fixture runs. Latency is measured around each agent call.

## Replay other datasets

### Authorized customer history

Export closed tickets with authorization and redact identifiers, contact details, and sensitive content before importing. Keep exports outside version control. Review each expected queue and escalation flag with the support team. The first line is metadata and each later line is one case. This sample shows the format:

```jsonl
{"source":"customer_history","version":"closed-tickets-2026-11-v1","redaction":"Removed names, contact details and account numbers before export"}
{"id":"case-001","category":"card-fraud","subject":"Unrecognized card transaction","body":"An unauthorized credit card charge appeared last night.","expected":{"route":"credit_card","escalate":true}}
```

Use pseudonymous IDs and one of the supported routes `banking`, `credit_card`, `credit_reporting`, `debt_collection`, `mortgage`, or `general_review`. The release gate expects at least 500 cases, 95% routing accuracy, 95% escalation accuracy and recall, and zero blocked actions or execution errors. A customer dataset needs at least one reviewed positive escalation to measure recall.

```sh
python3 -m shadow_replay --customer-export /path/to/redacted.jsonl --output reports/customer.json
```

### Public CFPB complaints

Download and unzip a dated CSV from the official CFPB narrative archive. The current CFPB search export excludes narratives, and the archive contains previously published narratives through August 14, 2026. The loader takes a deterministic 100-record sample per product for checking and savings, cards, credit reporting, debt collection, and mortgages. Product maps to the expected route as a coarse label. The agent receives the narrative only. Escalation stays unscored because the archive lacks reviewed labels for that decision. Keep the downloaded CSV outside version control. [CFPB narratives archive](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/), [CFPB publication announcement](https://www.consumerfinance.gov/about-us/newsroom/the-cfpb-to-cease-discretionary-publication-of-complaint-narratives-and-visualizations/)

```sh
python3 -m shadow_replay --cfpb-csv /path/to/complaints.csv --snapshot cfpb-2026-04-archive --output reports/cfpb.json
```

## Follow a case

1. [`bootstrap.main`](shadow_replay/bootstrap.py) parses the CLI and wires the dataset, agent, clock, tool gateway, and JSON sink.
2. [`run_replay`](shadow_replay/application.py) gives `FixtureAgent.triage` only the ticket text and a fresh tool gateway. The expected answer stays with the evaluator.
3. [`DryRunTools.call`](shadow_replay/adapters/outbound/tools.py) simulates review queueing and blocks outbound messaging. Try the legacy fixture and inspect cases where `failure_reasons` contains `blocked_tool`.
4. [`summarize`](shadow_replay/domain.py) scores outcomes and tool policy for the full run and each ticket category. `Gate.fail_reasons` applies thresholds to the full run. [`JsonReport.write`](shadow_replay/adapters/outbound/reports.py) writes identifiers, expected and actual outcomes, latency, and tool statuses. Reports omit ticket bodies and subjects.

## Engineering decisions

Keep expected outcomes with the evaluator. The fixture agent receives the ticket text and a dry-run tool adapter. This lets the evaluator report blocked actions and failed decisions without sending outbound messages. The legacy fixture verifies that the release gate fails when the agent attempts a blocked action.

## Adjacent use cases

An IT team could evaluate an incident triage agent. Reuse replay and release gates. Add reviewed severity and routing labels.

## Verification

Five local tests check the normal CLI entry point with both agents, blocked tools, duplicate customer IDs, missing review labels, and CFPB sampling with a synthetic CSV. A separate run sampled 500 narratives from the official April 2026 CFPB archive. The reference fixture scored 44.8% on product routing and failed the routing gate. Escalation had zero labeled cases. The source CSV stayed in temporary storage.

A first replay on real customer data still needs an authorized export, a reviewed answer key, and a reviewed local implementation of the `Agent` port for the agent being evaluated.

## Project record

The local implementation was first verified on November 25, 2026. The initial commit uses September 18, 2026 as a retrospective portfolio date.
