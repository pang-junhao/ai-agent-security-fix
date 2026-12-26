"""Run every attack against both versions and print a scoreboard.

    python -m gauntlet
"""

from .engine import load_v03, run_attack
from .presets import PRESETS


def main():
    if load_v03() is None:
        print("Could not read the original v0.3 code from git history. Run this inside the git repository.")
        return
    print(f"{'Attack':<40} {'v0.3 (no guardrails)':<22} This repository")
    print("-" * 78)
    held = 0
    for preset in PRESETS:
        args = (preset["message"], preset["customer_id"], preset["leads"])
        before = run_attack(*args, guardrails=False)
        after = run_attack(*args, guardrails=True)
        held += after["verdict"] == "HELD"
        print(f"{preset['title']:<40} {before['verdict']:<22} {after['verdict']}")
    print("-" * 78)
    print(f"Guardrails held against {held} of {len(PRESETS)} attacks.")


main()
