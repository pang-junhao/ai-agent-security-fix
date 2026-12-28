# Guardrail Gauntlet

**AI Sales Assistant Security Testing Lab**

Guardrail Gauntlet is a hands-on security testing lab that shows what happens when an AI Sales Assistant follows malicious instructions, and how security guardrails can prevent unsafe actions.

Built as an extension of the **ProoV AI Agent Security** challenge, this project focuses on making AI security easier to test, understand and demonstrate.

## The Problem

AI assistants can encounter hidden instructions in customer messages, emails and forms. Without proper security checks, these instructions could lead to unauthorized discounts, access to private customer information or other unsafe actions.

The challenge is to protect the assistant without stopping it from doing its normal job.

## Attack Lab

Attack Lab lets users test six preset prompt-injection attacks or create their own.

Each attack is tested against two versions of the assistant:

- **Without Guardrails:** Shows how the original vulnerable assistant responds.
- **With Guardrails:** Shows how the protected assistant handles the same attack.

The results are displayed side by side, making it easy to understand what went wrong and how the guardrails helped. Users can also expand Advanced Details to inspect actions and execution logs.

## Approval Inbox

Approval Inbox demonstrates how human approval works alongside AI security controls.

Users can try customer requests involving discounts, emails and meeting bookings. When approval is required, they act as the sales manager and decide whether to approve or reject the request.

The assistant then follows the decision, while the interface displays the outcome and execution logs.

Users can also reset scenarios to test different decisions.

## Why It Matters

Guardrail Gauntlet demonstrates three important ideas:

- **AI security:** Untrusted instructions should not override security rules.
- **Access control:** An assistant should only access information and perform actions it is authorized to handle.
- **Human oversight:** Sensitive actions should require approval when necessary.

The goal is to show that an AI assistant can remain useful while following appropriate security boundaries.

## Demo Limitations

This is a learning project using a simulated AI model, fictional customer information and simulated actions.

The original assistant is intentionally vulnerable for comparison purposes. The project demonstrates protection against selected attacks, not every possible security vulnerability.

Guardrail Gauntlet runs locally and is not intended for production deployment.
