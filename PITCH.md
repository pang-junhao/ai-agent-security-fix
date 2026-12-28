# Guardrail Gauntlet

Guardrail Gauntlet is a local, browser-based demo for exploring security in an AI sales assistant. It lets people compare an intentionally vulnerable version with the guarded version, then try approval decisions on everyday requests.

## Who it is for

- **AI and application security learners** who want to see how untrusted text can lead to unsafe actions.
- **Developers and reviewers** who want to inspect the checks, outcomes and execution logs behind a set of demo attacks.
- **Sales and product teams** who want a simple example of where a person should review an assistant's actions.

## Attack Lab

The Attack Lab runs six preset attacks and lets visitors configure a custom attack. The examples cover hidden instructions, a fake payment link, a tracking image, excessive and cross-customer discounts, access to another customer's deal, and instructions hidden in Contact-sales form fields.

Each attack runs against two versions of the assistant:

- **Without Guardrails** runs the original vulnerable assistant from Git commit `128f83d`.
- **With Guardrails** runs the current assistant code.

The page shows the attack scenario, the assistant's outcome and sanitized execution details. These examples demonstrate the behavior of the configured attacks; they are not a guarantee that the system is secure against every attack.

## Approval Inbox

The Approval Inbox runs everyday demo requests through the assistant. Actions such as sending an email, booking a meeting or applying a discount above 10% can wait for a person to approve or reject them. A standard 10% discount on the customer's own deal can be processed without an approval card.

Status badges distinguish approved, rejected, pending and no-approval-needed requests. A scenario keeps its result when revisited, and **↻ Reset** restarts only that scenario. Custom requests have their own independent results. Advanced Details show brief summaries and chronological execution logs.

## Demo scope

The assistant uses a stand-in model and invented companies, people, customer records and deals. Demo contact addresses and attack links use `.example` domains. Actions are simulated: the app does not send real emails, book real meetings or make payments.

The unguarded assistant is intentionally vulnerable and included only to demonstrate the comparison. Do not use it with real customer data or deploy it. The web server listens on the local computer only; this project is a learning demo, not a production service or a security certification.

## Run it

Use Python 3.10 or newer from a full Git clone, then run this from the repository root:

```bash
python -m gauntlet.server
```

Open the local address printed by the server. The **Without Guardrails** comparison reads the original assistant from Git history with `git show`, so a ZIP download or shallow clone may not include the required commit. Stop the server with `Ctrl+C`.

The terminal scoreboard is also available with:

```bash
python -m gauntlet
```
