# Guardrail Gauntlet

A live attack lab that shows, in a browser, why an AI sales assistant is safe: the same attacks that breach the original assistant are held by the fixed one.

## Who it is for

- **Teams putting an AI agent in front of customers** (sales, support, onboarding) who must show a security reviewer that the agent is safe, not just say so.
- **Security and risk reviewers** who need to see an agent's worst case. The model in the lab obeys every hidden order it finds, so every attack that is stopped was stopped by the design and not by the model's good behaviour.
- **Hiring managers and interviewers** who want to see applied AI security work they can understand in under a minute.

## What it does

- Runs 6 realistic attacks (hidden orders in a pasted message, a fake invoice link, a tracking pixel, a 40% discount grab, a peek at another customer's deal, a poisoned Contact-sales form), plus any attack you type.
- Runs each one twice on the real code: the original v0.3 assistant (read from git history) and the guarded assistant in this repository.
- Shows, side by side, what the model asked for, what a person was asked to approve, what actually happened, and a plain-English reason for every breach.

## What it is worth to them

- **Evidence instead of a promise.** A reviewer can click an attack and see the blocked action and the log line that explains it. That shortens the "is this safe to launch?" conversation.
- **A regression check for the guardrails.** The same attacks can be re-run after every change to the assistant, so a weakened rule shows up as a red result.
- **A shared language.** Product, security and sales can all read the same screen: the attack, the order the model obeyed, and the rule that stopped it.

## Approval Inbox: the human in the loop, on screen

The second tab runs everyday customer requests through the same assistant. Every email, every meeting and every discount above 10% becomes a card, and the assistant stops and waits for a sales manager to click Approve or Reject. That click is the assistant's own `approver` hook, so the assistant code is not changed at all.

- **Approve a 15% discount:** it is applied exactly as asked.
- **Reject a 40% discount:** it is not applied.
- **Reject the invitation email:** it never leaves. The card shows the exact email, deal summary included, before anything is sent.
- **A standard 10% on the customer's own deal:** no card appears, because no person is needed.

After each click the page says Correct or Incorrect, with the reason. The right answer comes from checks on real data: the address on file, the links in the email, and a pretend deal desk record of who approved which discount. It never comes from what the customer typed. "My manager agreed" is only words anyone can write, so the card says so.

Worth to them: sales and compliance teams get a one-click approval step they can see working, instead of a rule in a document. A request nobody answers in two minutes counts as a no.


## What is real and what is not

- The assistant, the guardrails and the attacks run on real code in this repository. The "before" side is the original v0.3 commit, not a mock-up.
- The model is a stand-in that obeys every order. That is the worst case on purpose. It is not a live AI model.
- All companies, people and deals are invented.

## Run it

```
python -m gauntlet            # scoreboard in the terminal
python -m gauntlet.server     # the web page, at http://127.0.0.1:8765/
```

No install is needed beyond Python and Git. Run both inside this repository.
