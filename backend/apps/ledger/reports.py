"""
Lightweight consolidated reporting: trial balance per branch and chain-wide.
This is intentionally simple — a real system would add date-range filtering,
caching, and a proper P&L/balance-sheet formatter, but this shows the
consolidation pattern: sum branch-level accounts by base_code, and separately
show the group total.
"""
from collections import defaultdict

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .models import Account


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def trial_balance(request):
    branch_id = request.query_params.get("branch")
    accounts = Account.objects.filter(branch_id=branch_id) if branch_id else Account.objects.filter(branch__isnull=False)

    consolidated = defaultdict(lambda: {"name": "", "type": "", "balance": 0})
    per_branch = []
    for account in accounts.select_related("branch"):
        per_branch.append({
            "branch": account.branch.code if account.branch else None,
            "code": account.code,
            "base_code": account.base_code,
            "name": account.name,
            "type": account.type,
            "balance": str(account.balance),
        })
        bucket = consolidated[account.base_code]
        bucket["name"] = account.name.split(" (")[0]
        bucket["type"] = account.type
        bucket["balance"] += account.balance

    return Response({
        "per_branch": per_branch,
        "consolidated": [
            {"base_code": code, **{k: (str(v) if k == "balance" else v) for k, v in data.items()}}
            for code, data in sorted(consolidated.items())
        ],
    })
