"""Render the settlement result as one self-contained offline HTML page."""

from collections import Counter
from html import escape


REASON_LABELS = {
    "duplicate": "تکراری",
    "conflict": "تعارض شناسه",
    "unknown_account": "حساب ناشناس",
    "invalid_amount": "مبلغ نامعتبر",
    "insufficient_funds": "موجودی ناکافی",
    "unknown_original": "خرید مرجع نامعتبر",
    "refund_exceeds": "بیشتر از مانده خرید",
    "out_of_window": "خارج از مهلت",
}
PERSIAN_DIGITS = str.maketrans("0123456789,-", "۰۱۲۳۴۵۶۷۸۹٬−")

STYLE = """
* { box-sizing: border-box; }
body { margin: 0; background: #f2f5f4; color: #172f2a; font: 16px/1.65 system-ui, sans-serif; }
main { width: min(100% - 2rem, 72rem); margin: 2rem auto; }
header { background: #103c32; color: #fff; padding: 1.5rem 2rem; border-radius: 1rem; }
h1, h2, p { margin: 0; }
header p { color: #d3ebe1; }
section { margin-block: 1.25rem; }
h2 { font-size: 1.2rem; margin-block-end: .6rem; }
dl, ul { list-style: none; padding: 0; margin: 0; }
.summary { display: grid; grid-template-columns: repeat(auto-fit, minmax(9rem, 1fr)); gap: .75rem; }
.summary div, .panel, .notice { background: #fff; border: 1px solid #d6e1de; border-radius: .75rem; }
.summary div, .notice { padding: .8rem 1rem; }
.summary dt { color: #405c53; }
dd { margin: 0; font-size: 1.3rem; font-weight: 700; }
.panel { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; white-space: nowrap; }
th, td { padding: .65rem 1rem; text-align: start; border-block-end: 1px solid #e1e9e6; }
thead { background: #e4efea; }
tbody tr:last-child > * { border-block-end: 0; }
bdi { font-variant-numeric: tabular-nums; }
.id { font-family: ui-monospace, monospace; }
.counts { display: flex; flex-wrap: wrap; gap: .5rem; margin-block-end: .7rem; }
.counts li { padding: .2rem .65rem; background: #f8e9de; color: #67341f; border-radius: .5rem; }
.rejected li { display: flex; flex-wrap: wrap; gap: .15rem 1rem; padding: .55rem 1rem; }
.rejected li + li { border-block-start: 1px solid #e1e9e6; }
"""


def number(value: int) -> str:
    return f"{value:,}".translate(PERSIAN_DIGITS)


def account_row(account: dict) -> str:
    account_id = escape(account["accountId"])
    opening = account["openingBalance"]
    balance = account["balance"]
    cells = "".join(
        f'<td><bdi dir="ltr">{number(value)}</bdi></td>'
        for value in (opening, balance - opening, balance, account["feesPaid"])
    )
    return (
        f'<tr data-account="{account_id}">'
        f'<th scope="row"><bdi class="id" dir="ltr">{account_id}</bdi></th>{cells}</tr>'
    )


def render_report(result: dict) -> str:
    rejected = result["rejected"]
    totals = result["totals"]
    summary = (
        ("fees.collected", "کارمزد جمع‌شده", result["fees"]["collected"]),
        ("totals.topup", "شارژ", totals["topup"]),
        ("totals.purchase", "خرید", totals["purchase"]),
        ("totals.refund", "استرداد", totals["refund"]),
        ("rejected.count", "تعداد ردشده", len(rejected)),
    )
    cards = "\n".join(
        f'<div><dt>{label}</dt><dd data-k="{key}" data-v="{value}">{number(value)}</dd></div>'
        for key, label, value in summary
    )
    rows = "\n".join(map(account_row, result["accounts"]))
    empty_note = ""
    if not result["applied"] and not rejected:
        empty_note = '<p class="notice" data-k="empty">داده‌ای نیست.</p>'

    rejections = '<p class="notice">تراکنش ردشده‌ای وجود ندارد.</p>'
    if rejected:
        counts = Counter(row["reason"] for row in rejected)
        badges = "\n".join(
            f'<li>{REASON_LABELS[code]} <bdi data-k="reason.{code}" data-v="{count}">'
            f'{number(count)}</bdi></li>'
            for code, count in counts.items()
        )
        items = "\n".join(
            f'<li><bdi class="id" dir="ltr">{escape(row["txId"])}</bdi>'
            f'<span>{REASON_LABELS[row["reason"]]}</span></li>'
            for row in rejected
        )
        rejections = f'<ul class="counts">{badges}</ul><ul class="panel rejected">{items}</ul>'

    return f"""<!doctype html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>گزارش تسویه کارت</title>
  <style>{STYLE}</style>
</head>
<body>
<main>
  <header>
    <h1>گزارش تسویه کارت</h1>
    <p>مبلغ‌ها به تومان</p>
  </header>
  <section aria-labelledby="summary-heading">
    <h2 id="summary-heading">خلاصه تسویه</h2>
    <dl class="summary">{cards}</dl>
  </section>
  {empty_note}
  <section aria-labelledby="accounts-heading">
    <h2 id="accounts-heading">حساب‌ها</h2>
    <div class="panel">
      <table>
        <thead><tr>
          <th scope="col">شناسه حساب</th><th scope="col">موجودی آغازین</th>
          <th scope="col">تغییر خالص</th><th scope="col">موجودی نهایی</th>
          <th scope="col">کارمزد پرداختی</th>
        </tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </div>
  </section>
  <section aria-labelledby="rejected-heading">
    <h2 id="rejected-heading">تراکنش‌های ردشده</h2>
    {rejections}
  </section>
</main>
</body>
</html>
"""
