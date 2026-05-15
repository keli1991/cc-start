"""Delivery acceptance check hook for Claude Code Stop event.
Ensures code/config/doc changes are accompanied by verification before stopping.
"""
import sys
import os

# --- Config ---
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP_DIR = os.path.join(PROJECT_ROOT, ".claude", "tmp")
CHANGES_FLAG = os.path.join(TMP_DIR, ".changes_flag")
VERIFY_FLAG = os.path.join(TMP_DIR, ".verify_flag")

# Patterns that count as "verification performed"
VERIFY_PATTERNS = [
    # Test runners
    r"pytest", r"npm test", r"npm run test", r"npx jest", r"jest", r"vitest",
    r"mocha", r"go test", r"cargo test", r"python -m pytest",
    r"python -m unittest", r"unittest",
    # Linters
    r"eslint", r"pylint", r"ruff check", r"ruff\b", r"flake8",
    r"prettier --check", r"stylelint", r"shellcheck",
    # Type checkers
    r"mypy", r"tsc\b", r"tsc --noEmit", r"pyright", r"npx tsc",
    r"npm run typecheck", r"npm run type-check",
    # Generic lint/typecheck
    r"npm run lint", r"npm run lint:",
    # Pre-commit / CI
    r"pre-commit run", r"pre-commit\b",
    # Explicit verification keywords
    r"验证", r"测试", r"verify",
]


def ensure_tmp():
    os.makedirs(TMP_DIR, exist_ok=True)


def cleanup():
    """Remove all tracking flag files."""
    for f in (CHANGES_FLAG, VERIFY_FLAG):
        if os.path.exists(f):
            os.remove(f)


def cmd_track_changes():
    """Mark that code/config/doc changes were made."""
    ensure_tmp()
    with open(CHANGES_FLAG, "w") as f:
        f.write("1")


def cmd_track_verify():
    """Check if the bash command is a verification action."""
    # Try to get command from environment variable first (CLAUDE_CODE sets these)
    cmd = os.environ.get("CLAUDE_TOOL_INPUT_COMMAND", "")

    # Fallback: read from command line argument
    if not cmd and len(sys.argv) > 2:
        cmd = " ".join(sys.argv[2:])

    if not cmd:
        # Can't determine the command, skip
        return

    cmd_lower = cmd.lower()
    for pattern in VERIFY_PATTERNS:
        if pattern.lower() in cmd_lower:
            ensure_tmp()
            with open(VERIFY_FLAG, "w") as f:
                f.write("1")
            return


def cmd_check():
    """Stop hook: check if changes were verified before allowing stop."""
    changes_made = os.path.exists(CHANGES_FLAG)

    if not changes_made:
        cleanup()
        sys.exit(0)

    verified = os.path.exists(VERIFY_FLAG)

    if verified:
        cleanup()
        sys.exit(0)

    # Changes made but NOT verified — BLOCK
    cleanup()
    print("=" * 60)
    print("BLOCKER: Delivery acceptance check FAILED")
    print("=" * 60)
    print()
    print("Code/config/documentation changes were made in this turn,")
    print("but NO verification (test, lint, typecheck, etc.) was performed.")
    print()
    print("You MUST continue and complete the following before stopping:")
    print("  1. Tests        — pytest / npm test / go test / cargo test")
    print("  2. Lint         — eslint / pylint / ruff / shellcheck")
    print("  3. Typecheck    — mypy / tsc / pyright (if applicable)")
    print("  4. Functional   — confirm the changes work as expected")
    print("  5. TODO check   — verify no leftover TODOs or FIXMEs")
    print()
    print("After completing verification, report the results and then stop.")
    print("=" * 60)
    sys.exit(1)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(f"Usage: {sys.argv[0]} <track-changes|track-verify|check>")
        sys.exit(1)

    action = sys.argv[1]

    if action == "track-changes":
        cmd_track_changes()
    elif action == "track-verify":
        cmd_track_verify()
    elif action == "check":
        cmd_check()
    else:
        print(f"Unknown action: {action}")
        sys.exit(1)
