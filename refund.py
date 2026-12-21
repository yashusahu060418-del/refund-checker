#!/usr/bin/env python3
"""
Chai Corner Cafe - Refund Checker

Implements the "Standard Operating Procedure: Customer Refunds" (Chai Corner Cafe).
Single-file CLI tool that decides whether a refund should be approved, rejected,
or escalated to a manager based on the SOP rules.

Usage examples:
    python refund.py --days 2 --bill yes --opened no --amount 500 --payment cash
    python refund.py --days 10 --bill yes --opened no --amount 200 --payment upi
    python refund.py --demo
    python refund.py            # interactive mode (yes/no questions)
"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass, field
from typing import List, Optional, Sequence

# ---------------------------------------------------------------------------
# SOP constants (source of truth: Cafe refund SOP.pdf)
# ---------------------------------------------------------------------------
MAX_REFUND_DAYS = 7
MANAGER_APPROVAL_THRESHOLD = 1500  # amounts ABOVE this need manager approval
ALLOWED_PAYMENT_METHODS = ("cash", "upi")


# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------
@dataclass
class RefundRequest:
    """A single customer refund request."""

    days_since_purchase: int
    has_bill: bool
    is_opened: bool
    amount: float
    payment_method: str  # "cash" or "upi" (normalized to lowercase)


@dataclass
class RefundDecision:
    """Result of evaluating a refund request against the SOP."""

    decision: str  # "APPROVE", "REJECT", or "ASK_MANAGER"
    reasons: List[str] = field(default_factory=list)
    payout_method: Optional[str] = None

    @property
    def approved(self) -> bool:
        return self.decision == "APPROVE"

    @property
    def needs_manager(self) -> bool:
        return self.decision == "ASK_MANAGER"


# ---------------------------------------------------------------------------
# Core decision logic (mirrors SOP exactly)
# ---------------------------------------------------------------------------
def evaluate_refund(request: RefundRequest) -> RefundDecision:
    """
    Apply the Chai Corner Cafe refund SOP and return a decision.

    SOP rules:
      1. A refund is allowed only within 7 days of purchase.
      2. The customer must show the bill.
      3. Food or drink that has been opened gets no refund.
      4. Refunds above Rs. 1500 need manager approval.

    Decision:
      - If any of rules 1 to 3 fails: Reject.
      - If rules 1 to 3 pass and the amount is above Rs. 1500: Ask manager.
      - Otherwise: Approve.

    Refunds are paid back the same way the customer paid (cash or UPI).
    """
    reasons: List[str] = []

    # Rule 1: within 7 days of purchase
    if request.days_since_purchase < 0:
        reasons.append("Rule 1 failed: days since purchase cannot be negative.")
    elif request.days_since_purchase > MAX_REFUND_DAYS:
        reasons.append(
            f"Rule 1 failed: purchase was {request.days_since_purchase} day(s) ago "
            f"(refund allowed only within {MAX_REFUND_DAYS} days)."
        )
    else:
        # Rule 1 passed (kept for clarity; no reason added on pass)
        pass

    # Rule 2: customer must show the bill
    if not request.has_bill:
        reasons.append("Rule 2 failed: customer did not show the bill.")

    # Rule 3: opened food/drink gets no refund
    if request.is_opened:
        reasons.append("Rule 3 failed: food or drink has been opened (no refund).")

    # If any of rules 1-3 fails -> Reject
    if reasons:
        return RefundDecision(decision="REJECT", reasons=reasons, payout_method=None)

    # Rules 1-3 passed. Check rule 4 (manager approval threshold).
    payout = request.payment_method.lower()

    if request.amount > MANAGER_APPROVAL_THRESHOLD:
        return RefundDecision(
            decision="ASK_MANAGER",
            reasons=[
                f"Rules 1-3 passed, but amount is Rs. {format_amount(request.amount)} "
                f"(above Rs. {MANAGER_APPROVAL_THRESHOLD}) - manager approval required (Rule 4)."
            ],
            payout_method=payout,
        )

    # All checks passed, no manager approval needed.
    return RefundDecision(
        decision="APPROVE",
        reasons=[
            f"Rules 1-3 passed and amount is Rs. {format_amount(request.amount)} "
            f"(within Rs. {MANAGER_APPROVAL_THRESHOLD} limit)."
        ],
        payout_method=payout,
    )


# ---------------------------------------------------------------------------
# Input helpers
# ---------------------------------------------------------------------------
def parse_yes_no(value: str) -> bool:
    """Parse a yes/no style string into a boolean."""
    normalized = value.strip().lower()
    if normalized in {"yes", "y", "true", "1"}:
        return True
    if normalized in {"no", "n", "false", "0"}:
        return False
    raise argparse.ArgumentTypeError(
        f"invalid value {value!r}: please answer yes or no (y/n)"
    )


def parse_payment_method(value: str) -> str:
    """Validate and normalize the payment method."""
    normalized = value.strip().lower()
    if normalized not in ALLOWED_PAYMENT_METHODS:
        raise argparse.ArgumentTypeError(
            f"invalid payment method {value!r}: expected cash or upi"
        )
    return normalized


def parse_non_negative_int(value: str) -> int:
    """Parse a non-negative integer (days)."""
    try:
        n = int(value.strip())
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid number {value!r}: enter whole days (e.g. 0, 2, 7)") from exc
    if n < 0:
        raise argparse.ArgumentTypeError("days since purchase cannot be negative")
    return n


def parse_amount(value: str) -> float:
    """Parse a positive amount. Accepts numbers with optional Rs/INR/₹ prefix."""
    cleaned = value.strip()
    for prefix in ("rs.", "rs", "inr", "₹"):
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix):].strip()
            break
    # allow comma as thousands separator
    cleaned = cleaned.replace(",", "")
    try:
        amount = float(cleaned)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid amount {value!r}: enter a number (e.g. 500)") from exc
    if amount <= 0:
        raise argparse.ArgumentTypeError("amount must be greater than 0")
    return amount


def format_amount(amount: float) -> str:
    """Format an amount nicely (no unnecessary decimal places)."""
    if amount == int(amount):
        return str(int(amount))
    return f"{amount:.2f}"


# ---------------------------------------------------------------------------
# Interactive prompt mode (yes/no form where applicable)
# ---------------------------------------------------------------------------
def prompt(text: str) -> str:
    """Prompt the user for input, handling EOF gracefully."""
    try:
        return input(text)
    except EOFError:
        print()  # newline after ^D/^Z
        sys.exit(1)


def prompt_yes_no(text: str) -> bool:
    while True:
        raw = prompt(text)
        try:
            return parse_yes_no(raw)
        except argparse.ArgumentTypeError as exc:
            print(f"  Please answer yes or no. ({exc})")


def prompt_days() -> int:
    while True:
        raw = prompt("1) How many days ago was the purchase? (enter number): ").strip()
        try:
            return parse_non_negative_int(raw)
        except argparse.ArgumentTypeError as exc:
            print(f"  {exc}")


def prompt_amount() -> float:
    while True:
        raw = prompt("4) What is the refund amount? (Rs.): ").strip()
        try:
            return parse_amount(raw)
        except argparse.ArgumentTypeError as exc:
            print(f"  {exc}")


def prompt_payment_method() -> str:
    while True:
        raw = prompt("5) Original payment method - cash or UPI? (cash/upi): ").strip()
        try:
            return parse_payment_method(raw)
        except argparse.ArgumentTypeError as exc:
            print(f"  {exc}")


def gather_request_interactively() -> RefundRequest:
    """Collect refund request details via interactive yes/no questions."""
    print("=" * 52)
    print("  CHAI CORNER CAFE - REFUND CHECKER")
    print("=" * 52)
    print("Answer the following questions:\n")

    days = prompt_days()
    has_bill = prompt_yes_no("2) Does the customer have the bill? (yes/no): ")
    is_opened = prompt_yes_no("3) Is the food or drink opened? (yes/no): ")
    amount = prompt_amount()
    payment_method = prompt_payment_method()

    return RefundRequest(
        days_since_purchase=days,
        has_bill=has_bill,
        is_opened=is_opened,
        amount=amount,
        payment_method=payment_method,
    )


# ---------------------------------------------------------------------------
# Output formatting
# ---------------------------------------------------------------------------
def format_decision(request: RefundRequest, result: RefundDecision) -> str:
    """Render a human-readable decision report."""
    lines: List[str] = []
    lines.append("")
    lines.append("=" * 52)
    lines.append("  CHAI CORNER CAFE - REFUND DECISION")
    lines.append("=" * 52)
    lines.append("")
    lines.append("Request details:")
    lines.append(f"  Days since purchase : {request.days_since_purchase}")
    lines.append(f"  Bill shown          : {'Yes' if request.has_bill else 'No'}")
    lines.append(f"  Item opened         : {'Yes' if request.is_opened else 'No'}")
    lines.append(f"  Amount              : Rs. {format_amount(request.amount)}")
    lines.append(f"  Payment method      : {request.payment_method.upper()}")
    lines.append("")

    label = {
        "APPROVE": "APPROVE",
        "REJECT": "REJECT",
        "ASK_MANAGER": "ASK MANAGER",
    }.get(result.decision, result.decision)
    lines.append(f"Decision: {label}")
    lines.append("")

    lines.append("Reason:")
    for reason in result.reasons:
        lines.append(f"  - {reason}")

    if result.payout_method:
        lines.append("")
        lines.append(
            f"Payout: Refund Rs. {format_amount(request.amount)} via "
            f"{result.payout_method.upper()} (same method as original payment)."
        )
    elif result.decision == "REJECT":
        lines.append("")
        lines.append("Payout: No refund.")

    lines.append("")
    lines.append("-" * 52)
    lines.append("SOP: Refunds within 7 days, bill required, unopened only.")
    lines.append("     Amounts above Rs. 1500 need manager approval.")
    lines.append("=" * 52)
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Demo mode (shows the key SOP cases)
# ---------------------------------------------------------------------------
def demo_cases() -> List[RefundRequest]:
    return [
        RefundRequest(days_since_purchase=2, has_bill=True, is_opened=False, amount=500, payment_method="cash"),
        RefundRequest(days_since_purchase=10, has_bill=True, is_opened=False, amount=200, payment_method="upi"),
        RefundRequest(days_since_purchase=2, has_bill=False, is_opened=False, amount=200, payment_method="cash"),
        RefundRequest(days_since_purchase=2, has_bill=True, is_opened=True, amount=200, payment_method="cash"),
        RefundRequest(days_since_purchase=3, has_bill=True, is_opened=False, amount=2000, payment_method="upi"),
    ]


def run_demo() -> int:
    print("CHAI CORNER CAFE - REFUND CHECKER (DEMO)")
    print("Running the 5 key SOP cases:\n")
    exit_code = 0
    for i, req in enumerate(demo_cases(), start=1):
        result = evaluate_refund(req)
        print(f"--- Case {i} ---")
        print(format_decision(req, result))
        print()
    return exit_code


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="refund.py",
        description=(
            "Chai Corner Cafe refund checker. "
            "Applies the cafe refund SOP to decide Approve / Reject / Ask manager."
        ),
        epilog=(
            "Examples:\n"
            "  python refund.py --days 2 --bill yes --opened no --amount 500 --payment cash\n"
            "  python refund.py --days 10 --bill yes --opened no --amount 200 --payment upi\n"
            "  python refund.py --days 3 --bill yes --opened no --amount 2000 --payment upi\n"
            "  python refund.py --demo\n"
            "\n"
            "Run with no arguments for interactive mode (yes/no questions)."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--days",
        type=parse_non_negative_int,
        metavar="N",
        help=f"Days since purchase (0-{MAX_REFUND_DAYS} allowed).",
    )
    parser.add_argument(
        "--bill",
        type=parse_yes_no,
        metavar="yes|no",
        help="Does the customer have the bill? (yes/no).",
    )
    parser.add_argument(
        "--opened",
        type=parse_yes_no,
        metavar="yes|no",
        help="Is the food/drink opened? (yes/no).",
    )
    parser.add_argument(
        "--amount",
        type=parse_amount,
        metavar="RS",
        help="Refund amount in rupees (e.g. 500 or 1500).",
    )
    parser.add_argument(
        "--payment",
        type=parse_payment_method,
        metavar="cash|upi",
        help="Original payment method (cash or upi). Refund is paid back the same way.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run 5 built-in demo cases that cover the SOP rules.",
    )
    return parser


def request_from_args(args: argparse.Namespace) -> RefundRequest:
    """Build a RefundRequest from parsed CLI args. Raises SystemExit if incomplete."""
    required = {
        "--days": args.days,
        "--bill": args.bill,
        "--opened": args.opened,
        "--amount": args.amount,
        "--payment": args.payment,
    }
    missing = [name for name, value in required.items() if value is None]
    if missing:
        print(
            f"Error: missing required argument(s): {', '.join(missing)}\n"
            "Provide all arguments, or run with no arguments for interactive mode.",
            file=sys.stderr,
        )
        sys.exit(2)

    return RefundRequest(
        days_since_purchase=args.days,
        has_bill=args.bill,
        is_opened=args.opened,
        amount=args.amount,
        payment_method=args.payment,
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.demo:
        return run_demo()

    # If no arguments were supplied at all, use interactive mode.
    any_arg_provided = any(
        value is not None for value in (args.days, args.bill, args.opened, args.amount, args.payment)
    )

    if any_arg_provided:
        request = request_from_args(args)
    else:
        request = gather_request_interactively()

    result = evaluate_refund(request)
    print(format_decision(request, result))

    # Exit codes: 0 = approve, 1 = reject, 2 = ask manager (useful for scripting).
    exit_codes = {"APPROVE": 0, "REJECT": 1, "ASK_MANAGER": 2}
    return exit_codes.get(result.decision, 0)


if __name__ == "__main__":
    raise SystemExit(main())
