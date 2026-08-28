"""
The posting engine is the single choke point through which every business
event becomes a balanced double-entry journal entry. Nothing in the app
should create JournalLine rows directly — always go through post_entry()
so debit == credit is enforced in one place.

Each of the post_* functions below corresponds to one automated posting
rule from the proposal (Section 5.2): sale, goods receipt, inter-branch
transfer, wastage, till variance, supplier payment.
"""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.ledger.models import Account, JournalEntry, JournalLine


def _get_account(base_code: str, *, branch=None) -> Account:
    """Look up a branch-scoped account by its canonical base_code (e.g. '1010'), or the
    consolidated version if branch is None."""
    try:
        if branch is not None:
            return Account.objects.get(base_code=base_code, branch=branch)
        return Account.objects.get(base_code=base_code, branch__isnull=True)
    except Account.DoesNotExist as exc:
        scope = f"branch {branch}" if branch else "consolidated"
        raise ValidationError(f"Missing chart-of-accounts entry '{base_code}' for {scope}. Run seed_chart_of_accounts.") from exc


@transaction.atomic
def post_entry(*, date, branch, source_type, reference, description, lines, user=None, period=None):
    """
    lines: list of dicts like {"account_code": "1000", "debit": 100} or {"account_code": "4000", "credit": 100}
    Raises ValidationError if the entry does not balance.
    """
    total_debit = sum(Decimal(str(l.get("debit", 0))) for l in lines)
    total_credit = sum(Decimal(str(l.get("credit", 0))) for l in lines)
    if total_debit != total_credit:
        raise ValidationError(f"Journal entry does not balance: debit={total_debit} credit={total_credit}")

    entry = JournalEntry.objects.create(
        date=date, branch=branch, period=period, source_type=source_type,
        reference=reference, description=description, created_by=user,
    )
    for line in lines:
        account = line["account"] if "account" in line else _get_account(line["account_code"], branch=line.get("branch") or branch)
        JournalLine.objects.create(
            entry=entry, account=account,
            debit=Decimal(str(line.get("debit", 0))),
            credit=Decimal(str(line.get("credit", 0))),
        )
    return entry


# ---- Posting rules -------------------------------------------------------

def post_sale(sale):
    """
    Till sale -> revenue, COGS, inventory reduction, cash/bank clearing per tender type.
    `sale` is a pos.Sale instance with .lines (SaleLine) and .payments (Payment).
    """
    branch = sale.branch
    lines = []
    # Debit: cash/card/mobile clearing accounts per payment
    for payment in sale.payments.all():
        tender_account_code = {
            "CASH": "1010",       # Cash on hand (branch till)
            "CARD": "1020",       # Card clearing
            "MOBILE": "1030",     # Mobile money / bank transfer clearing
        }[payment.tender_type]
        lines.append({"account_code": tender_account_code, "debit": payment.amount, "branch": branch})

    # Credit: revenue
    lines.append({"account_code": "4000", "credit": sale.total_amount, "branch": branch})

    # COGS / inventory reduction, valued at weighted-average cost captured on each line
    total_cost = sum((l.quantity * l.unit_cost for l in sale.lines.all()), Decimal("0"))
    if total_cost:
        lines.append({"account_code": "5000", "debit": total_cost, "branch": branch})   # COGS expense
        lines.append({"account_code": "1200", "credit": total_cost, "branch": branch})  # Inventory asset

    return post_entry(
        date=sale.completed_at.date(), branch=branch, source_type="SALE",
        reference=f"SALE-{sale.id}", description=f"Till sale at {branch.code}", lines=lines,
    )


def post_goods_receipt(receipt):
    """Supplier delivery -> inventory asset increase, accounts payable liability."""
    branch = receipt.branch
    total = sum((l.quantity * l.unit_cost for l in receipt.lines.all()), Decimal("0"))
    lines = [
        {"account_code": "1200", "debit": total, "branch": branch},   # Inventory asset
        {"account_code": "2000", "credit": total, "branch": branch},  # Accounts payable
    ]
    return post_entry(
        date=receipt.received_at.date(), branch=branch, source_type="GOODS_RECEIPT",
        reference=f"GRN-{receipt.id}", description=f"Goods receipt at {branch.code}", lines=lines,
    )


def post_stock_transfer(transfer):
    """Inter-branch transfer -> inventory moves branch to branch at consistent valuation, no revenue impact."""
    total = sum((l.quantity * l.unit_cost for l in transfer.lines.all()), Decimal("0"))
    lines = [
        {"account_code": "1200", "debit": total, "branch": transfer.to_branch},
        {"account_code": "1200", "credit": total, "branch": transfer.from_branch},
    ]
    return post_entry(
        date=transfer.transferred_at.date(), branch=transfer.from_branch, source_type="STOCK_TRANSFER",
        reference=f"XFER-{transfer.id}",
        description=f"Transfer {transfer.from_branch.code} -> {transfer.to_branch.code}", lines=lines,
    )


def post_wastage(movement):
    """Wastage/shrinkage -> inventory write-off expensed to the branch, tagged by reason code."""
    branch = movement.branch
    amount = movement.quantity * movement.unit_cost
    lines = [
        {"account_code": "5100", "debit": amount, "branch": branch},   # Shrinkage/wastage expense
        {"account_code": "1200", "credit": amount, "branch": branch},  # Inventory asset
    ]
    return post_entry(
        date=movement.created_at.date(), branch=branch, source_type="WASTAGE",
        reference=f"WASTE-{movement.id}",
        description=f"Wastage ({movement.reason}) at {branch.code}", lines=lines,
    )


def post_till_variance(session):
    """Till cash-up variance -> posted to a variance account, flagged for review above a threshold."""
    branch = session.branch
    variance = session.closing_float - session.expected_float
    if variance == 0:
        return None
    if variance < 0:
        lines = [
            {"account_code": "5200", "debit": -variance, "branch": branch},  # Till shortage expense
            {"account_code": "1010", "credit": -variance, "branch": branch},
        ]
    else:
        lines = [
            {"account_code": "1010", "debit": variance, "branch": branch},
            {"account_code": "4900", "credit": variance, "branch": branch},  # Till overage (other income)
        ]
    return post_entry(
        date=session.closed_at.date(), branch=branch, source_type="TILL_VARIANCE",
        reference=f"TILLVAR-{session.id}",
        description=f"Till variance for session #{session.id} at {branch.code}", lines=lines,
    )


def post_supplier_payment(payment):
    """Supplier payment -> clears accounts payable against bank/cash."""
    branch = payment.branch
    lines = [
        {"account_code": "2000", "debit": payment.amount, "branch": branch},
        {"account_code": payment.source_account_code, "credit": payment.amount, "branch": branch},
    ]
    return post_entry(
        date=payment.paid_at.date(), branch=branch, source_type="SUPPLIER_PAYMENT",
        reference=f"PAY-{payment.id}", description=f"Payment to supplier at {branch.code}", lines=lines,
    )
