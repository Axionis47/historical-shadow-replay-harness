# Historical Shadow Replay Harness

Build a repeatable evaluation pipeline for replaying 500 historical support tickets through an agent without taking actions on customer systems.

- Read a versioned ticket dataset with expected outcomes and documented redaction. Route tools to dry-run adapters and disable outbound messages and production writes.
- Measure outcome accuracy, escalation decisions, policy violations, and latency. Report results by ticket category and retain case-level failures.
- Verify the harness with 500 synthetic cases, including ambiguous and adversarial text, and record whether a run used customer history or fixtures. Keep customer tickets outside version control.

## Required architecture

Use hexagonal architecture (ports and adapters). Keep policy in the domain and coordinate use cases in the application. Keep external I/O in adapters. Dependencies point toward the domain.

Keep scoring, aggregation, and policy checks independent of the agent implementation. The replay use case coordinates dataset reads, dry-run agent execution, and report output through explicit ports. Wire only simulated action adapters into the shadow runner.

## Test data

Keep 500 synthetic tickets for reproducible regression checks. For a public realism check, sample 500 complaints from the dated CFPB narratives archive across five product queues. Treat product categories as starting labels for routing and leave escalation unscored. For actual customer-ticket evaluation, use an authorized, redacted export of closed tickets with reviewed outcomes. [CFPB narratives archive](https://www.consumerfinance.gov/foia-requests/foia-electronic-reading-room/cfpb-consumer-complaint-database-narratives-archive/), [Zendesk data export](https://support.zendesk.com/hc/en-us/articles/4408886165402-Exporting-ticket-user-or-organization-data-from-your-account)

## Repository demos

Use synthetic fixtures. Keep credentials and customer data out of version control. Record which checks ran and which integrations require a live environment.
