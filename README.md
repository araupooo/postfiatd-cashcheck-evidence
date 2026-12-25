# CashCheck evidence pack

Source evidence for the `CashCheck` (`CheckCash`, type 17) transaction in
`postfiatorg/postfiatd` at pinned commit
`0085a1ff885d6a446369cf73a4430f75af22be55`. The report covers the
transaction format and its required and optional fields, the
`featureChecks` gate plus the `featureCheckCashMakesTrustLine` and
`fix1623` amendments, the base flag mask (no transactor override), own
preflight exactly-one Amount/DeliverMin mutual exclusion and amount
legality, the ordered preclaim checks (check existence, destination,
destination tag, expiration, currency/issuer/sendMax agreement, funds
and liquidity, trust line, issuer, authorization, freeze), and the
native and issued-currency apply paths including check deletion and
the owner-count decrease, plus result codes, negative cases, and
limitations. A synthetic standard-library harness mirrors that branch
order in 60 cases; it does not execute postfiatd and observes no
ledger.

Evidence lives in `evidence/2026-12-26-cashcheck/`:
`REPORT.md` (cited analysis), `INDEX.md` (one row per harness case),
`harness/model.py`, `logs/harness.json` and `logs/harness.log` (unedited
harness output), `scripts/verify-upstream-pin.sh` (fresh-fetch anchor
check against the pinned commit), `clean-clone-transcript.txt`, and
`MANIFEST.sha256` covering seven files.

CI (`.github/workflows/ci.yml`) runs on push and manual dispatch: it
reruns the harness and asserts overall pass while printing
passed/total/digest, verifies the upstream pin anchors, checks the
manifest, confirms that a one-byte tamper of `REPORT.md` in a copy is
detected, and reruns the harness plus manifest check in a clean clone of
the pushed commit. `.github/workflows/tamper-abort.yml` is a manual
expected-failure workflow performing the same tamper check on its own.

See `ci-evidence.md` for the local verification record and the hosted
verification placeholder to be completed after push.
