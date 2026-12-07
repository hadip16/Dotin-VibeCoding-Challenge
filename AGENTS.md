# Card Settlement challenge

- Runtime is Bash and Python 3.12 with the standard library. Run `bash run.sh /abs/path/feed.json /abs/path/outdir` from the project root. Supply an existing output directory. The input and project can be read-only.
- Keep monetary arithmetic in integer tomans. Apply PDF §5 exactly, including half-up ties.
- Order transactions by their UTC instant and ordinal, case-sensitive `txId`. Sort the output accounts by ordinal `accountId`.
- Save the original version before validation. Compare only type, account, amount, and original reference. Reject subsequent rows before checking the account, then the amount, then transaction-specific rules. For refunds, check the successful same-account purchase first, the optional elapsed-time window second, and the remaining amount last. The exact window boundary is inclusive.
- Preserve the exact §3 output schema and every input row's processing order within its outcome. Render the §7 HTML from that same result.
- Preserve the separate Phase 1 and §11 milestones. Changes to the refund window must preserve Phase 1 results for feeds that omit it. Keep the official samples and checker intact.
- Run `bash test.sh` after edits and `python3 selfcheck.py` for the official JSON, HTML, and submission structure checks.
