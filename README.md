# Guardrail Gauntlet

**AI Sales Assistant Security Testing Lab**

This project started with the practice AI Sales Assistant from the **ProoV AI Agent Security** challenge. The repository keeps the original intentionally vulnerable version in Git history for the Attack Lab comparison. I added security checks to the original assistant while keeping its normal sales features working.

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

## Run Guardrail Gauntlet

Use Python 3.10 or newer. From the repository root, start the local web app:

```bash
python -m gauntlet.server
```

Open the local address printed by the server in your browser. Stop the server with `Ctrl+C`.

The Attack Lab's **Without Guardrails** panel loads the original assistant from commit `128f83d` using `git show`. Run the app from a full Git clone that includes this history. A ZIP download or shallow clone may not contain the required commit, so that comparison may be unavailable.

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

## Demo scope and limitations

This is a **learning project**, not a production AI system. The companies, people, customer records, deals and contact details are invented; demo email addresses and attack links use reserved `.example` domains. The app simulates assistant actions and does not send real emails, book real meetings or make real payments.

The original vulnerable assistant is deliberately included in Git history and run by the Attack Lab's comparison panel. It is there to demonstrate the attacks and is not suitable for real customer data or deployment. The web server listens on this computer only. The tests and demo illustrate selected security checks; they do not prove the assistant is secure against every attack.

## Credits

Based on the **ProoV AI Agent Security** challenge and its original practice sales assistant. Guardrail Gauntlet is my extension for testing and demonstrating the security improvements.
