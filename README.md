# Guardrail Gauntlet

**AI Sales Assistant Security Testing Lab**

Guardrail Gauntlet is an interactive security testing lab I built to explore how prompt injection attacks can affect an AI Sales Assistant and how security guardrails can prevent unsafe actions.

The project started from the **ProoV AI Agent Security** challenge, which provided an intentionally vulnerable assistant. I worked on improving its security while keeping its normal sales features working, then built a web interface to demonstrate the results.

## The Problem

AI assistants can encounter malicious instructions hidden in customer messages, emails or forms. Without proper security checks, these instructions could cause unauthorized discounts, access to private customer information or other unsafe actions.

The goal was to prevent these actions without stopping the assistant from helping customers.

## Attack Lab

Attack Lab lets users try six preset prompt-injection attacks or create their own.

Each attack compares two versions of the assistant:

- **Without Guardrails:** Shows how the original vulnerable assistant behaves.
- **With Guardrails:** Shows how the protected assistant handles the same attack.

The results are displayed side by side, with simple explanations and execution logs showing what happened.

![Guardrail Gauntlet Attack Lab](screenshots/attack-lab.png)

## Approval Inbox

Approval Inbox demonstrates how human approval works alongside AI security controls.

Users can try customer requests involving discounts, emails and meeting bookings. When approval is required, they act as the sales manager and choose whether to approve or reject the request.

The interface then shows the decision, the assistant's actions and the execution logs.

![Guardrail Gauntlet Approval Inbox](screenshots/approval-inbox.png)

## Why It Matters

This project helped me explore three important security concepts:

- **Prompt injection:** Preventing untrusted instructions from triggering unsafe actions.
- **Access control:** Making sure the assistant only accesses information and performs actions it is authorized to handle.
- **Human oversight:** Requiring approval for sensitive actions when necessary.

It also shows why security checks should be enforced by the application, rather than relying only on the AI model to recognize malicious instructions.

## Try the Demo

**GitHub Pages:** [Open Guardrail Gauntlet](https://pang-junhao.github.io/ai-agent-security-fix/)

The online version is an interactive browser-based simulation using predefined results.

The full Python version can be run locally to test the assistant's actual simulated behaviour and security checks. Setup instructions are available in the README.

## Demo Limitations

This is an educational project using a simulated AI model, fictional customer information and simulated actions.

The original assistant is intentionally vulnerable for comparison purposes. The project demonstrates protection against selected attack scenarios, not every possible security vulnerability.

It is not intended for production deployment.
