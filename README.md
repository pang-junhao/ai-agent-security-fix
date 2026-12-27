# Guardrail Gauntlet

**AI Sales Assistant Security Testing Lab**

This project started with the practice AI Sales Assistant from the **ProoV AI Agent Security** challenge. The original assistant was intentionally vulnerable to prompt injection, so I worked on adding security checks without breaking its normal sales features.

I also built **Guardrail Gauntlet**, a simple web app where you can test attacks, compare results and try out approval decisions.

## Features

### Attack Lab

- Compare the assistant **with and without guardrails**.
- Try preset prompt-injection attacks or create your own.
- See whether an attack succeeded or was blocked.
- Expand **Advanced Details** to view actions and execution logs.

### Approval Inbox

- Try customer requests such as discounts, emails and demo bookings.
- Act as the sales manager by choosing **Approve** or **Reject** when approval is needed.
- See what the assistant did after your decision.
- Reset a scenario to test a different outcome.

## What I focused on

- Preventing access to another customer's private records.
- Requiring approval for sensitive actions, such as discounts above the standard 10% limit.
- Handling untrusted messages and hidden instructions more safely.
- Keeping the assistant useful for normal customer requests.
- Making the results and logs easy to understand.

## Project files

| Path | Purpose |
|---|---|
| `assistant/` | Sales assistant, tools, simulated model and customer records. |
| `gauntlet/` | Attack Lab and Approval Inbox web app. |
| `tests/` | Security and normal-use tests. |
| `REQUIREMENTS.md` | Project requirements. |
| `PLAN.md` | Implementation plan. |

## Run the tests

You'll need **Python 3.10 or newer**.

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install pytest
.\.venv\Scripts\python -m pytest
```

**macOS / Linux:**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install pytest
.venv/bin/python -m pytest
```

## A quick note

This is a **learning project**, not a production AI system. It uses a simulated model and fictional companies, customers and deals. The tests are designed to show how security checks affect the assistant's behaviour, not to prove it is secure against every possible attack.

## Credits

Based on the **ProoV AI Agent Security** challenge and its original practice sales assistant. Guardrail Gauntlet is my extension for testing and demonstrating the security improvements.