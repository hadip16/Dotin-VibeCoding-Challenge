"""Deterministic, integer-only settlement of a valid card feed."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta


UTC_EPOCH = datetime(1970, 1, 1, tzinfo=UTC)


@dataclass
class Purchase:
    account_id: str
    remaining: int
    instant: timedelta


def purchase_fee(amount: int, bps: int, rounding: int) -> int:
    return ((2 * amount * bps + 10_000 * rounding) // (20_000 * rounding)) * rounding


def utc_instant(timestamp: str) -> timedelta:
    # Subtracting a UTC epoch normalizes offsets without rounding or local TZ.
    return datetime.fromisoformat(timestamp) - UTC_EPOCH


def settle(feed: dict) -> dict:
    accounts = {
        row["accountId"]: {**row, "balance": row["openingBalance"], "feesPaid": 0}
        for row in feed["accounts"]
    }
    fee_bps = feed["feeBps"]
    fee_rounding = feed["feeRounding"]
    window_days = feed.get("refundWindowDays")
    refund_window = timedelta(days=window_days) if window_days is not None else None
    first_versions = {}
    purchases = {}
    applied = []
    rejected = []
    totals = {"topup": 0, "purchase": 0, "refund": 0}

    def reject(tx_id: str, reason: str) -> None:
        rejected.append({"txId": tx_id, "reason": reason})

    dated_rows = [(utc_instant(tx["at"]), tx) for tx in feed["txs"]]
    dated_rows.sort(key=lambda row: (row[0], row[1]["txId"]))
    for instant, tx in dated_rows:
        tx_id = tx["txId"]
        kind = tx["type"]
        account_id = tx["accountId"]
        amount = tx["amount"]
        original_id = tx.get("originalTxId")
        fingerprint = (kind, account_id, amount, original_id)

        if tx_id in first_versions:
            reason = "duplicate" if fingerprint == first_versions[tx_id] else "conflict"
            reject(tx_id, reason)
            continue
        first_versions[tx_id] = fingerprint

        account = accounts.get(account_id)
        if account is None:
            reject(tx_id, "unknown_account")
            continue
        if amount <= 0:
            reject(tx_id, "invalid_amount")
            continue

        fee = 0
        if kind == "topup":
            account["balance"] += amount
        elif kind == "purchase":
            fee = purchase_fee(amount, fee_bps, fee_rounding)
            debit = amount + fee
            if account["balance"] < debit:
                reject(tx_id, "insufficient_funds")
                continue
            account["balance"] -= debit
            account["feesPaid"] += fee
            purchases[tx_id] = Purchase(account_id, amount, instant)
        else:
            purchase = purchases.get(original_id)
            if purchase is None or purchase.account_id != account_id:
                reject(tx_id, "unknown_original")
                continue
            if refund_window is not None and instant - purchase.instant > refund_window:
                reject(tx_id, "out_of_window")
                continue
            if amount > purchase.remaining:
                reject(tx_id, "refund_exceeds")
                continue
            purchase.remaining -= amount
            account["balance"] += amount

        totals[kind] += amount
        applied.append({"txId": tx_id, "type": kind, "amount": amount, "fee": fee})

    return {
        "accounts": [accounts[account_id] for account_id in sorted(accounts)],
        "fees": {"collected": sum(account["feesPaid"] for account in accounts.values())},
        "applied": applied,
        "rejected": rejected,
        "totals": totals,
    }
