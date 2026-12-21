# agents.md — Chai Corner Cafe Refund Checker

## Project overview
This is a small, single-file Python project that implements the **Chai Corner Cafe — Standard Operating Procedure: Customer Refunds**.

- **Goal:** Decide whether a customer refund should be **Approved**, **Rejected**, or **Ask manager**.
- **Main (and only) source file:** `refund.py`
- **SOP reference:** `Cafe refund SOP.pdf` (in this folder)

## SOP (source of truth)
The logic in `refund.py` must match this SOP exactly:

**Refund rules**
1. A refund is allowed only within **7 days** of purchase.
2. The customer must show the **bill**.
3. Food or drink that has been **opened** gets **no refund**.
4. Refunds above **Rs. 1500** need **manager approval**.

**Decision**
- If any of rules 1 to 3 fails: **Reject**.
- If rules 1 to 3 pass and the amount is above Rs. 1500: **Ask manager**.
- Otherwise: **Approve**.

**Payout rule:** Refunds are paid back the same way the customer paid (**cash or UPI**).

## How to run
Requires Python 3 (no third-party dependencies).

Interactive mode (yes/no questions, prompts for inputs):
```bash
python refund.py
```

CLI mode (all arguments required when using flags):
```bash
python refund.py --days 2 --bill yes --opened no --amount 500 --payment cash
python refund.py --days 10 --bill yes --opened no --amount 200 --payment upi
python refund.py --days 3 --bill yes --opened no --amount 2000 --payment upi
```

Demo mode (runs the 5 key SOP cases):
```bash
python refund.py --demo
```

Exit codes (useful for scripting): `0` = Approve, `1` = Reject, `2` = Ask manager.

## Code structure (`refund.py`)
- `RefundRequest` — dataclass holding the request inputs.
- `RefundDecision` — dataclass holding the decision, reasons, and payout method.
- `evaluate_refund(request)` — **core SOP logic**. This is the single source of truth for decisions; keep it pure (no I/O).
- Input helpers (`parse_yes_no`, `parse_amount`, `parse_payment_method`, etc.) — validate/normalize user input.
- `gather_request_interactively()` — interactive yes/no prompt flow.
- `format_decision()` — human-readable report.
- `demo_cases()` / `run_demo()` — built-in demo covering the key SOP cases.
- `build_parser()` / `main()` — CLI entry point.

## Conventions for agents
- **Keep it a single file** (`refund.py`) unless the user explicitly asks to split it.
- **Do not add third-party dependencies.** Standard library only.
- **Preserve SOP behavior.** If you change decision logic, make sure it still matches the rules above. When in doubt, re-read `Cafe refund SOP.pdf`.
- **Keep core logic pure.** `evaluate_refund()` should take data and return a `RefundDecision` with no printing or prompting.
- **Validate inputs.** Reject invalid/negative days, non-positive amounts, and payment methods other than cash/UPI.
- **Be explicit in reasons.** Each rejection/escalation should cite which rule triggered it.
- **Windows-friendly.** The project is developed on Windows; prefer `python` in examples.

## Quick manual checks
After edits, sanity-check these cases:
```bash
python refund.py --days 2  --bill yes --opened no  --amount 500  --payment cash   # -> APPROVE
python refund.py --days 10 --bill yes --opened no  --amount 200  --payment upi    # -> REJECT (rule 1)
python refund.py --days 2  --bill no  --opened no  --amount 200  --payment cash   # -> REJECT (rule 2)
python refund.py --days 2  --bill yes --opened yes --amount 200  --payment cash   # -> REJECT (rule 3)
python refund.py --days 3  --bill yes --opened no  --amount 2000 --payment upi    # -> ASK MANAGER (rule 4)
python refund.py --demo
```

## Notes
- The SOP says "above Rs. 1500 need manager approval" — Rs. 1500 exactly is treated as **not** above 1500 (so it is approved if rules 1-3 pass). Keep this consistent unless the SOP changes.
- Amounts are in INR (Rs.). The tool accepts `Rs.`/`₹` prefixes in input for convenience.
- Interactive mode is structured as yes/no questions (with number/day/amount prompts where appropriate).
