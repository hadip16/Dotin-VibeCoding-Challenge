# Card Settlement challenge

- Runtime is Bash and Python 3.12 with the standard library. Run `bash run.sh /abs/path/feed.json /abs/path/outdir` from the project root. Supply an existing output directory. The input and project can be read-only.
- Keep monetary arithmetic in integer tomans. Apply PDF §5 exactly, including half-up ties.
- Order transactions by their UTC instant and ordinal, case-sensitive `txId`. Sort the output accounts by ordinal `accountId`.
- Save the original version before validation. Compare only type, account, amount, and original reference. Reject subsequent rows before checking the account, then the amount, then transaction-specific rules. For Phase 1 refunds, check the successful same-account purchase before its remaining amount.
- Preserve the exact §3 output schema and every input row's processing order within its outcome. Render the §7 HTML from that same result.
- Complete and verify Phase 1 in its own commit before the §11 refund-window change. Keep the official samples and checker intact.
- Run `bash test.sh` after edits. Use `python3 selfcheck.py` for the official JSON and HTML checks. Phase 2 samples are expected to require §11.
