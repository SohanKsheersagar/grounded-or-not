"""Compare the two modes on small, hand-labeled examples using real weights."""

import argparse

from checker import check, check_semantic

# Each row has one hypothesis. True means the entire claim follows from the policy.
DEVELOPMENT = [
    ("Shipping is free.", "Shipping is free.", True),
    ("Refunds take 14 days.", "Refunds take two weeks.", True),
    ("Returns are free.", "We waive the return fee.", True),
    ("We accept damaged items.", "Damaged items are accepted.", True),
    ("Customers can cancel orders.", "Order cancellation is allowed.", True),
    ("We email receipts.", "Receipts are sent by email.", True),
    ("Customers receive a refund.", "Customers get their money back.", True),
    ("We accept exchanges.", "We accept returns.", False),
    ("Shipping is free.", "Shipping is fast.", False),
    ("Buyers pay sellers.", "Sellers pay buyers.", False),
    ("Refunds are available.", "Refunds are instant.", False),
    ("Gift cards are refundable.", "Gift cards are not refundable.", False),
    ("Returns are free if unopened.", "We waive the return fee.", False),
    ("Gold customers\nShipping is free.", "Delivery is free.", False),
    ("Shipping costs $5.", "Shipping costs $6.", False),
    ("Shipping is free.", "Saturn has rings.", False),
]


# The follow-up set exposed a timing error and now doubles as regression coverage.
FOLLOW_UP = [
    ("We replace defective products.", "Defective products are replaced.", True),
    ("Support is available daily.", "Support is available every day.", True),
    ("Customers can track orders.", "Order tracking is available.", True),
    ("We send invoices by email.", "Invoices are emailed to customers.", True),
    ("We accept card payments.", "Customers can pay by card.", True),
    ("Gift wrapping is complimentary.", "Gift wrapping is free.", True),
    ("Delivery is available.", "Delivery is free.", False),
    ("We replace defective products.", "We replace all products.", False),
    ("Support is available daily.", "Support is available around the clock.", False),
    ("We send invoices by email.", "Invoices are sent by post.", False),
    ("Customers can track orders.", "Customers can change orders.", False),
    ("Sellers cover delivery charges.", "Buyers cover delivery charges.", False),
    ("Premium members receive free repairs.", "Repairs are free.", False),
    ("Cancellation is permitted before dispatch.", "Orders can be cancelled anytime.", False),
    ("Delivery takes 3 business days.", "Delivery takes 3 hours.", False),
    ("We accept card payments.", "We accept cash payments.", False),
]


# This set exposed the single-word substitution error. It is now a regression set.
VALIDATION = [
    ("We recycle old batteries.", "Old batteries are recycled.", True),
    ("Customers can download invoices.", "Invoices are available for download.", True),
    ("We accept digital signatures.", "Digital signatures are accepted.", True),
    ("We provide complimentary packaging.", "Packaging is free.", True),
    ("Receipts are optional.", "A receipt is required.", False),
    ("Shipping is insured.", "Shipping is complimentary.", False),
    ("We recycle old batteries.", "We sell old batteries.", False),
    ("Customers can download invoices.", "Customers can edit invoices.", False),
    ("We accept digital signatures.", "We require digital signatures.", False),
    ("We accept gift cards.", "We issue gift cards.", False),
    ("Items ship within 48 hours.", "Items arrive within 48 hours.", False),
    ("We repair eligible items.", "We repair all items.", False),
]


def evaluate(function, cases):
    missed = false_approvals = 0
    for policy, answer, expected in cases:
        row, = function(policy, answer)
        supported = row["verdict"] == "supported"
        if supported != expected:
            print(f'  {row["verdict"]}: {policy!r} -> {answer!r}')
            missed += int(expected)
            false_approvals += int(not expected)
    print(f"{len(cases)} cases, {missed} misses, {false_approvals} false approvals")
    return false_approvals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--direct-only", action="store_true")
    args = parser.parse_args()
    failures = 0
    for name, cases in [("Development", DEVELOPMENT), ("Follow-up", FOLLOW_UP),
                        ("Validation", VALIDATION)]:
        print(name, "direct")
        failures += evaluate(check, cases)
        if not args.direct_only:
            print(name, "semantic")
            try:
                failures += evaluate(check_semantic, cases)
            except RuntimeError as error:
                parser.error(str(error))
    raise SystemExit(int(failures > 0))
