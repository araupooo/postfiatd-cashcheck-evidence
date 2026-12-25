# CashCheck — source evidence report

Pinned upstream: `postfiatorg/postfiatd` at commit `0085a1ff885d6a446369cf73a4430f75af22be55`. Every line citation
below was taken from a local checkout of that commit with `grep -n` / direct reading; no other source was used for
line numbers.

Labels: [FAKTA] is a fact read directly from the pinned source, with its citation (source-proven). [ANALISIS] is
modelled inference about how those facts compose. [ESTIMASI] is a numeric example computed from a stated rule, not a
measured value. The accompanying harness (`harness/model.py`) is synthetic: it does not execute postfiatd, builds and
links no upstream code, and observes no ledger. It mirrors branch order only, with flow, transfer, trust-line
creation, and directory removal as injected outcomes. Section A8 separates what is source-proven, what is only
modelled, and what is unproven / not executed.

## A1. Format, feature gates, and flags

- [FAKTA] The transaction type is `ttCHECK_CASH`, numeric type 17, handled by class `CheckCash`
  (`include/xrpl/protocol/detail/transactions.macro:264`), which is an alias for `CashCheck`
  (`src/xrpld/app/tx/detail/CashCheck.h:46`). The macro entry marks the type `Delegation::delegatable`
  (`include/xrpl/protocol/detail/transactions.macro:265`), gates it on `featureChecks`
  (`include/xrpl/protocol/detail/transactions.macro:266`), and assigns `noPriv`
  (`include/xrpl/protocol/detail/transactions.macro:267`).
- [FAKTA] The format lists one required field, `sfCheckID`, and two optional fields, `sfAmount` and `sfDeliverMin`
  (`include/xrpl/protocol/detail/transactions.macro:269-271`). Field types: `sfCheckID` UINT256 code 24
  (`include/xrpl/protocol/detail/sfields.macro:210`), `sfAmount` AMOUNT code 1
  (`include/xrpl/protocol/detail/sfields.macro:252`), and `sfDeliverMin` AMOUNT code 10
  (`include/xrpl/protocol/detail/sfields.macro:261`).
- [ANALISIS] Both amount fields being optional in the format means the format alone admits neither-present and
  both-present transactions; the exactly-one rule is enforced later, in own preflight (A2), not by the format.
  [FAKTA] Transaction construction applies the type template and may throw (`src/libxrpl/protocol/STTx.cpp:88-93`); a missing
  required field is therefore rejected before any result code exists.
- [ANALISIS] The harness labels that outcome `format_rejected`; it is a modelling label, not a TER from the source.
- [FAKTA] `featureChecks` is declared `Supported::yes` with `VoteBehavior::DefaultYes`
  (`include/xrpl/protocol/detail/features.macro:123`). Two further amendments are read inside this transactor:
  `featureCheckCashMakesTrustLine` (`Supported::yes`, `VoteBehavior::DefaultYes`,
  `include/xrpl/protocol/detail/features.macro:98`), read in preclaim and doApply, and `fix1623` (`Supported::yes`,
  `VoteBehavior::DefaultYes`, `include/xrpl/protocol/detail/features.macro:120`), read in doApply only.
- [FAKTA] Generic preflight looks up the transaction's feature and returns `temDISABLED` when that feature is not
  enabled (`src/xrpld/app/tx/detail/Transactor.h:416-420`), before the extra-features check, `preflight1`, the
  transactor's own `preflight`, and `preflight2` (`src/xrpld/app/tx/detail/Transactor.h:422-434`). A disabled feature
  therefore masks an invalid flag and a both-fields amount. The transactor defines no `checkExtraFeatures` override,
  so the base implementation returning `true` applies (`src/xrpld/app/tx/detail/Transactor.h:375-379`); there is no
  second feature gate specific to this type, and neither `featureCheckCashMakesTrustLine` nor `fix1623` can produce
  `temDISABLED` here.
- [FAKTA] The transactor also defines no `getFlagsMask` override (its header declares only `preflight`, `preclaim`,
  and `doApply`, `src/xrpld/app/tx/detail/CashCheck.h:36-43`), so the base mask applies: `tfUniversalMask`
  (`src/xrpld/app/tx/detail/Transactor.cpp:302-306`), where `tfUniversal` is `tfFullyCanonicalSig | tfInnerBatchTxn`
  and `tfUniversalMask` is `~tfUniversal` (`include/xrpl/protocol/TxFlags.h:60-63`). [ANALISIS] No
  transaction-specific flag bit is therefore permitted: the only flag bits that can pass the mask are the two
  universal bits. [ESTIMASI] `tfUniversal` evaluates to `0xC0000000`, so the mask evaluates to `0x3FFFFFFF`; flags
  `0x00000001` and `0xFFFFFFFF` intersect the mask, while `0x00000000` and `0x80000000` do not.
- [FAKTA] Generic `preflight0` returns `temINVALID_FLAG` when `ctx.tx.getFlags() & flagMask` is nonzero
  (`src/xrpld/app/tx/detail/Transactor.cpp:87-93`). Separately, `preflight1` returns `temINVALID_FLAG` when
  `tfInnerBatchTxn` is set but `featureBatch` is not enabled (`src/xrpld/app/tx/detail/Transactor.cpp:234-235`).
- [FAKTA] The class uses the `Normal` consequences factory (`src/xrpld/app/tx/detail/CashCheck.h:30`).
- [FAKTA] The ledger entry it cashes and deletes is `ltCHECK`, code `0x0043`
  (`include/xrpl/protocol/detail/ledger_entries.macro:61`), with required `sfAccount`, `sfDestination`, `sfSendMax`,
  `sfSequence`, `sfOwnerNode`, `sfDestinationNode`, `sfPreviousTxnID`, and `sfPreviousTxnLgrSeq`, and optional
  `sfExpiration`, `sfInvoiceID`, `sfSourceTag`, and `sfDestinationTag`
  (`include/xrpl/protocol/detail/ledger_entries.macro:62-73`). The entry key is `keylet::check(sfCheckID)`, which
  wraps the supplied uint256 directly as an `ltCHECK` key (`include/xrpl/protocol/Indexes.h:182-186`); this transactor
  never derives the key from account and sequence, so `sfCheckID` alone selects the entry.
- [FAKTA] Check-entry field types read here: `sfAccount` ACCOUNT code 1
  (`include/xrpl/protocol/detail/sfields.macro:324`), `sfDestination` ACCOUNT code 3
  (`include/xrpl/protocol/detail/sfields.macro:326`), `sfSendMax` AMOUNT code 9
  (`include/xrpl/protocol/detail/sfields.macro:260`), `sfExpiration` UINT32 code 10
  (`include/xrpl/protocol/detail/sfields.macro:76`), `sfDestinationTag` UINT32 code 14
  (`include/xrpl/protocol/detail/sfields.macro:80`), `sfOwnerNode` UINT64 code 4
  (`include/xrpl/protocol/detail/sfields.macro:142`), and `sfDestinationNode` UINT64 code 9
  (`include/xrpl/protocol/detail/sfields.macro:147`). Numeric constants: `cMaxNativeN` is 100000000000000000
  (`include/xrpl/protocol/STAmount.h:76`), `cMaxValue` is 9999999999999999 (`include/xrpl/protocol/STAmount.h:71-72`),
  and `cMaxOffset` is 80 (`include/xrpl/protocol/STAmount.h:66`).

## A2. Preflight (own): exactly one amount field

- [FAKTA] `CashCheck::preflight` first reads both optional fields; if their presence booleans are equal — both present
  or both absent — the result is `temMALFORMED` (`src/xrpld/app/tx/detail/CashCheck.cpp:38-48`). This is the
  Amount/DeliverMin mutual-exclusion rule, and it is an exactly-one rule, not merely an at-most-one rule. The chosen
  value is `sfAmount` when present, otherwise `sfDeliverMin` (`src/xrpld/app/tx/detail/CashCheck.cpp:50-51`).
- [FAKTA] If that value is not legal net or its sign is zero or negative, the result is `temBAD_AMOUNT`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:52-57`). Legal net means a non-native value always qualifies and a native
  value qualifies only when its mantissa is at most `cMaxNativeN` (`include/xrpl/protocol/STAmount.h:632-636`). If the
  value's currency is the bad currency, the result is `temBAD_CURRENCY`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:59-63`); `badCurrency()` is declared in
  `include/xrpl/protocol/UintTypes.h:80`. Otherwise own preflight returns `tesSUCCESS`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:65`). It reads no ledger state and does not inspect `sfCheckID` beyond the
  format requirement.
- [ANALISIS] Ordering inside own preflight is fully observable because each step has a distinct code: mutual exclusion
  (`temMALFORMED`) masks amount legality (`temBAD_AMOUNT`), which masks bad currency (`temBAD_CURRENCY`). A zero
  amount in a bad currency therefore reports `temBAD_AMOUNT`, and a both-fields transaction with two bad amounts
  reports `temMALFORMED`. [ANALISIS] Preflight says nothing about whether the amount matches the check: currency,
  issuer, and sendMax agreement are preclaim matters (A4), so a well-formed amount in the wrong currency passes
  preflight.

## A3. Preclaim: check, destination, accounts, tag, expiration

- [FAKTA] Before the transactor's preclaim runs, generic dispatch performs sequence, prior-transaction/last-ledger,
  signature, fee, and permission checks, returning early on any failure
  (`src/xrpld/app/tx/detail/applySteps.cpp:196-221`).
- [ANALISIS] A generic failure therefore precedes and masks every check-specific outcome below; the harness models the
  flow ordering but does not reimplement those generic checks.
- [FAKTA] Step 1: the check entry is read by `keylet::check(sfCheckID)`; if absent, the result is `tecNO_ENTRY`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:71-76`). This precedes every destination, expiration, and amount check. Step
  2: if the transaction account differs from the check's `sfDestination`, the result is `tecNO_PERMISSION`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:78-84`). Only the named destination can cash.
- [FAKTA] Step 3: if the check's `sfAccount` (source) equals its destination, the result is `tecINTERNAL`, inside an
  `LCOV_EXCL` region whose comment says creation should already have caught it
  (`src/xrpld/app/tx/detail/CashCheck.cpp:85-94`). Step 4: the source and destination account entries are read; if
  either is absent, the result is `tecNO_ENTRY`, with a comment that this should never occur when the check exists
  (`src/xrpld/app/tx/detail/CashCheck.cpp:95-104`).
- [FAKTA] Step 5: if the destination account has `lsfRequireDestTag` (`0x00020000`,
  `include/xrpl/protocol/LedgerFormats.h:126-127`) and the check entry has no `sfDestinationTag`, the result is
  `tecDST_TAG_NEEDED` (`src/xrpld/app/tx/detail/CashCheck.cpp:106-114`). The tag is read from the check entry, not
  from this transaction, whose format has no tag field (A1). Step 6: if the check's optional `sfExpiration` has
  expired, the result is `tecEXPIRED` (`src/xrpld/app/tx/detail/CashCheck.cpp:117-121`). `hasExpired` is true exactly
  when an expiration is present and the parent close time is greater than or equal to it
  (`src/libxrpl/ledger/View.cpp:174-181`), so an expiration equal to the parent close time is already expired, and an
  absent expiration never expires.
- [ESTIMASI] With a model parent close time of 1000, expiration 999 and expiration 1000 both return `tecEXPIRED`,
  expiration 1001 passes this step, and no expiration passes at any close time. [ANALISIS] The destination-tag step
  precedes expiration, and expiration precedes every amount-agreement check in A4, so an expired check cashed for the
  wrong currency reports `tecEXPIRED`, not `temMALFORMED`.

## A4. Preclaim: amount agreement, funds, trust line, issuer, freeze

- [FAKTA] The requested value is recomputed as `sfAmount` when present, otherwise `sfDeliverMin`, relying on
  preflight's exactly-one guarantee (`src/xrpld/app/tx/detail/CashCheck.cpp:123-129`).
- [FAKTA] If the value's currency differs from the check's `sfSendMax` currency, the result is `temMALFORMED`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:131-137`); if its issuer differs from the `sfSendMax` issuer, the result is
  also `temMALFORMED`, checked second (`src/xrpld/app/tx/detail/CashCheck.cpp:138-143`).
- [FAKTA] If the value exceeds `sfSendMax`, the result is `tecPATH_PARTIAL`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:144-148`). Equality passes: the comparison is strict. [ANALISIS] For
  `sfDeliverMin` this caps the minimum itself at `sfSendMax`; a minimum above the check maximum can never be satisfied
  and is rejected here rather than in flow.
- [FAKTA] Available funds are `accountFunds` for the check source with `fhZERO_IF_FROZEN`, so frozen funds count as
  zero (`src/xrpld/app/tx/detail/CashCheck.cpp:152-158`). For a native value, one reserve increment
  (`fees().increment`) is added to the available funds, because cashing frees the check's reserve
  (`src/xrpld/app/tx/detail/CashCheck.cpp:160-165`). If the value exceeds the resulting funds, the result is
  `tecPATH_PARTIAL` (`src/xrpld/app/tx/detail/CashCheck.cpp:167-172`); equality passes.
- [ESTIMASI] With available funds 48 and increment 2, a native value of 50 passes the funds step exactly (48 + 2 = 50)
  while 51 fails; an issued-currency value of 50 against the same 48 fails, because no increment is added off the
  native path. The remaining block runs only for a non-native value whose issuer is not the destination; the comment
  states an issuer can always accept its own currency (`src/xrpld/app/tx/detail/CashCheck.cpp:175-177`).
- [FAKTA] Inside the block, the destination-to-issuer trust line is read; if it is absent and
  `featureCheckCashMakesTrustLine` is not enabled, the result is `tecNO_LINE`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:178-187`). With the feature enabled, an absent line passes this step and is
  created in doApply (A6). The issuer account is then read; if absent, the result is `tecNO_ISSUER`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:189-196`). This is checked after the trust-line gate, so no-line with the
  feature off masks a missing issuer.
- [FAKTA] If the issuer has `lsfRequireAuth` (`0x00040000`, `include/xrpl/protocol/LedgerFormats.h:128-129`): an
  absent trust line returns `tecNO_AUTH` even when the makes-trust-line feature is on
  (`src/xrpld/app/tx/detail/CashCheck.cpp:198-205`); otherwise the authorization bit is `lsfLowAuth` (`0x00040000`,
  `include/xrpl/protocol/LedgerFormats.h:161`) or `lsfHighAuth` (`0x00080000`,
  `include/xrpl/protocol/LedgerFormats.h:162`) depending on whether the destination sorts above the issuer, and a
  clear bit returns `tecNO_AUTH` (`src/xrpld/app/tx/detail/CashCheck.cpp:207-222`). Finally, if the destination trust
  line is frozen, the result is `tecFROZEN` (`src/xrpld/app/tx/detail/CashCheck.cpp:224-234`). The source-side line is
  deliberately not freeze-checked, because the funds step already counted only non-frozen funds
  (`src/xrpld/app/tx/detail/CashCheck.cpp:224-226`). Otherwise preclaim returns `tesSUCCESS`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:237`).
- [ANALISIS] Two distinct conditions share `tecPATH_PARTIAL` in preclaim (above sendMax, above funds) and two share
  `temMALFORMED` (currency, issuer), so the code alone does not identify which rule fired; branch order is the only
  disambiguation, which is what the harness cases pin down.

## A5. Apply: guards and the native path

- [FAKTA] `doApply` operates on a `PaymentSandbox` over the view (`src/xrpld/app/tx/detail/CashCheck.cpp:243-245`) and
  peeks the check by `keylet::check(sfCheckID)`; absence returns `tecFAILED_PROCESSING` inside an `LCOV_EXCL` region
  (`src/xrpld/app/tx/detail/CashCheck.cpp:247-254`). If the source account or the cashing account does not exist in
  the sandbox, the result is likewise `tecFAILED_PROCESSING`, also `LCOV_EXCL`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:256-265`).
- [FAKTA] `optDeliverMin` and `doFix1623` are read once before the transfer branches
  (`src/xrpld/app/tx/detail/CashCheck.cpp:277-279`), and the whole transfer block runs only when the source differs
  from the cashing account (`src/xrpld/app/tx/detail/CashCheck.cpp:281-282`). [ANALISIS] The source-equals-casher
  branch is unreachable through preclaim, which returns `tecINTERNAL` for a self-check (A3); its doApply behaviour (A6
  cleanup only) is modelled from the code text, not from a reachable flow.
- [FAKTA] Native branch (selected by `sfSendMax` being native, `src/xrpld/app/tx/detail/CashCheck.cpp:283-287`):
  liquid funds are `xrpLiquid` with a `-1` owner-count adjustment, crediting the reserve about to be freed
  (`src/xrpld/app/tx/detail/CashCheck.cpp:288-296`).
- [FAKTA] The native amount to deliver is `max(sfDeliverMin, min(sfSendMax, liquid))` when `sfDeliverMin` is present,
  otherwise exactly `sfAmount` (`src/xrpld/app/tx/detail/CashCheck.cpp:298-302`).
- [ESTIMASI] With `sfDeliverMin` 10 and `sfSendMax` 100: liquid 1000 delivers 100 (sendMax cap), liquid 60 delivers 60
  (liquid cap), and liquid 10 delivers 10 (the minimum exactly).
- [FAKTA] If liquid is below the amount to deliver, the result is `tecUNFUNDED_PAYMENT`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:304-312`). On the DeliverMin path this can only happen when `sfDeliverMin`
  itself exceeds liquid, since the delivered amount is otherwise capped by liquid. When `sfDeliverMin` is present and
  `fix1623` is enabled, the delivered-amount metadata is set to the delivered amount before the transfer
  (`src/xrpld/app/tx/detail/CashCheck.cpp:314-316`). Without `fix1623`, the native path sets no delivered metadata,
  and the `sfAmount` path never sets it here. The transfer itself is `transferXRP` from source to casher; a
  non-success result is returned unchanged (`src/xrpld/app/tx/detail/CashCheck.cpp:318-325`), before any check
  deletion.

## A6. Apply: issued-currency path, trust-line creation, cleanup

- [FAKTA] Issued branch: the flow target is `sfAmount`, or for `sfDeliverMin` an amount of `cMaxValue / 2` at
  `cMaxOffset` in the DeliverMin issue, because the transfer rate cannot exceed 200%
  (`src/xrpld/app/tx/detail/CashCheck.cpp:329-339`).
- [ESTIMASI] `cMaxValue / 2` evaluates to 4999999999999999 (integer division of 9999999999999999), at offset 80. The
  trust-line counterparty is the source when the issuer is the casher, otherwise the casher
  (`src/xrpld/app/tx/detail/CashCheck.cpp:341-346`), and `featureCheckCashMakesTrustLine` is re-read from the sandbox
  rules (`src/xrpld/app/tx/detail/CashCheck.cpp:348-349`).
- [FAKTA] If that feature is on and the trust line does not exist, the casher must first cover the reserve for one
  more owned object: prior balance below `accountReserve(ownerCount + 1)` returns `tecNO_LINE_INSUF_RESERVE`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:351-370`), where `accountReserve(n)` is `reserve + n * increment`
  (`include/xrpl/protocol/Fees.h:48-53`). Equality passes (strict less-than). The line is then created with
  `trustCreate` — zero initial balance, zero limit for the casher, no authorization, no freeze, and no-ripple set from
  the casher's `lsfDefaultRipple` flag (`src/xrpld/app/tx/detail/CashCheck.cpp:372-397`) — a creation failure is
  returned unchanged (`src/xrpld/app/tx/detail/CashCheck.cpp:393-396`), and the destination account entry is updated
  in the sandbox (`src/xrpld/app/tx/detail/CashCheck.cpp:399-403`). The trust line is peeked again; absence returns
  `tecNO_LINE` (`src/xrpld/app/tx/detail/CashCheck.cpp:410-412`). This is reachable in doApply when the feature is off
  and no line exists — a state preclaim rejects except when the issuer is the destination and the block was skipped
  (A4), in which case the relevant line is the source-to-issuer line.
- [FAKTA] The casher-side limit field (`sfLowLimit` or `sfHighLimit` by account ordering) is saved and restored by a
  scope-exit guard (`src/xrpld/app/tx/detail/CashCheck.cpp:414-422`); when the makes-trust-line feature is on, the
  limit is raised to the maximum amount while flow runs (`src/xrpld/app/tx/detail/CashCheck.cpp:424-431`). With the
  feature off, the stored limit is left untouched.
- [FAKTA] `flow` runs from source to casher with an empty path set, default path allowed, partial payment exactly when
  `sfDeliverMin` is present, owner-pays-transfer-fee, no offer crossing, and `sfSendMax` as the send cap
  (`src/xrpld/app/tx/detail/CashCheck.cpp:433-447`). A flow failure is returned unchanged
  (`src/xrpld/app/tx/detail/CashCheck.cpp:449-453`). With `sfDeliverMin`, flow output below the minimum returns
  `tecPATH_PARTIAL`; output exactly equal to the minimum passes (`src/xrpld/app/tx/detail/CashCheck.cpp:455-463`).
- [FAKTA] Delivered-amount metadata on this branch: with `sfDeliverMin`, `fix1623` on, and the makes-trust-line
  feature off, it is set to the actual output (`src/xrpld/app/tx/detail/CashCheck.cpp:464-466`); with the
  makes-trust-line feature on, it is set to the actual output in all cases, including `sfAmount`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:469-472`). The check entry is then re-peeked
  (`src/xrpld/app/tx/detail/CashCheck.cpp:474-475`). [ANALISIS] The metadata matrix is therefore: native DeliverMin
  records only under `fix1623`; issued DeliverMin records under either amendment; issued `sfAmount` records only under
  the makes-trust-line feature; native `sfAmount` never records in this transactor.
- [FAKTA] Cleanup, reached on every transfer success and on the self branch: when source differs from casher, the
  check link is removed from the destination directory at `sfDestinationNode`, failure returning `tefBAD_LEDGER`
  (`LCOV_EXCL`, `src/xrpld/app/tx/detail/CashCheck.cpp:478-491`); the link is then removed from the source (owner)
  directory at `sfOwnerNode`, failure likewise returning `tefBAD_LEDGER`
  (`src/xrpld/app/tx/detail/CashCheck.cpp:493-504`). The source owner count is adjusted by exactly -1
  (`src/xrpld/app/tx/detail/CashCheck.cpp:506-507`), the check entry is erased
  (`src/xrpld/app/tx/detail/CashCheck.cpp:509-510`), the sandbox is applied to the raw view, and the result is
  `tesSUCCESS` (`src/xrpld/app/tx/detail/CashCheck.cpp:512-513`).
- [ANALISIS] Negative space: this transactor never creates a check, never raises any owner count (the only adjustment
  is -1, and a created trust line's reserve is charged through the prior-balance check rather than an explicit
  adjustment here), never partially cashes in the sense of leaving a remainder entry — success always erases the whole
  check — and never writes `sfPreviousTxnID`/`sfPreviousTxnLgrSeq` itself. Whether partial sandbox effects persist
  after a failing step is a property of the surrounding apply machinery (A8).

## A7. Result codes and negative cases

- [FAKTA] `tesSUCCESS` is code 0 (`include/xrpl/protocol/TER.h:244`); `temMALFORMED` is -299
  (`include/xrpl/protocol/TER.h:87`), followed by `temBAD_AMOUNT` and `temBAD_CURRENCY`
  (`include/xrpl/protocol/TER.h:89-90`); `temINVALID_FLAG` and `temDISABLED` are tem codes at
  `include/xrpl/protocol/TER.h:111` and `include/xrpl/protocol/TER.h:114`. Tec codes used here: `tecPATH_PARTIAL` 101
  (`include/xrpl/protocol/TER.h:282`), `tecUNFUNDED_PAYMENT` 104 (`include/xrpl/protocol/TER.h:285`),
  `tecFAILED_PROCESSING` 105 (`include/xrpl/protocol/TER.h:286`), `tecNO_LINE_INSUF_RESERVE` 126
  (`include/xrpl/protocol/TER.h:292`), `tecNO_ISSUER` 133 (`include/xrpl/protocol/TER.h:299`), `tecNO_AUTH` 134
  (`include/xrpl/protocol/TER.h:300`), `tecNO_LINE` 135 (`include/xrpl/protocol/TER.h:301`), `tecFROZEN` 137
  (`include/xrpl/protocol/TER.h:303`), `tecNO_PERMISSION` 139 (`include/xrpl/protocol/TER.h:305`), `tecNO_ENTRY` 140
  (`include/xrpl/protocol/TER.h:306`), `tecDST_TAG_NEEDED` 143 (`include/xrpl/protocol/TER.h:309`), `tecINTERNAL` 144
  (`include/xrpl/protocol/TER.h:310`), and `tecEXPIRED` follows at `include/xrpl/protocol/TER.h:314`. `tefBAD_LEDGER`
  sits in the tef range (`include/xrpl/protocol/TER.h:170`).
- [ANALISIS] Complete negative-case map, in the order the checks can first fire: missing `sfCheckID` (construction
  rejection, no TER); `featureChecks` off (`temDISABLED`); any non-universal flag bit, or inner-batch bit without
  `featureBatch` (`temINVALID_FLAG`); neither or both of Amount/DeliverMin (`temMALFORMED`); non-positive or
  illegal-native amount (`temBAD_AMOUNT`); bad currency (`temBAD_CURRENCY`); generic preclaim failure (passthrough);
  no such check (`tecNO_ENTRY`); casher not the destination (`tecNO_PERMISSION`); self-check (`tecINTERNAL`); missing
  source/destination account (`tecNO_ENTRY`); destination tag required but absent on the check (`tecDST_TAG_NEEDED`);
  expired (`tecEXPIRED`); currency or issuer mismatch (`temMALFORMED`); value above sendMax or above available funds
  (`tecPATH_PARTIAL`); no trust line with the makes-trust-line feature off (`tecNO_LINE`); no issuer (`tecNO_ISSUER`);
  require-auth without a line or without authorization (`tecNO_AUTH`); frozen destination line (`tecFROZEN`); then in
  doApply, missing check/accounts (`tecFAILED_PROCESSING`), native liquid shortfall (`tecUNFUNDED_PAYMENT`),
  trust-line reserve shortfall (`tecNO_LINE_INSUF_RESERVE`), trust-line creation or flow or transfer failure
  (passthrough), flow output below DeliverMin (`tecPATH_PARTIAL`), missing trust line at the peek (`tecNO_LINE`), and
  directory removal failure (`tefBAD_LEDGER`). [ANALISIS] One code, `temMALFORMED`, covers three distinct conditions
  across preflight and preclaim (mutual exclusion, currency mismatch, issuer mismatch), and `tecPATH_PARTIAL` covers
  three (above sendMax, above funds, flow below DeliverMin); a caller seeing only the code cannot tell which condition
  fired.
- [FAKTA] The upstream test suite exercises headline paths including cashing by a non-destination giving
  `tecNO_PERMISSION` (`src/test/app/Check_test.cpp:1508-1510`), an expired check giving `tecEXPIRED`
  (`src/test/app/Check_test.cpp:1551`), over-sendMax and over-balance cashes giving `tecPATH_PARTIAL`
  (`src/test/app/Check_test.cpp:1532-1537`), a missing trust line giving `tecNO_LINE`
  (`src/test/app/Check_test.cpp:741`), and require-auth cases giving `tecNO_AUTH`
  (`src/test/app/Check_test.cpp:973-981`).

## A8. Limitations: proven, modelled, unproven

- Source-proven [FAKTA]: format, gates, mutual exclusion, branch order, result codes, funds and reserve arithmetic as
  written, transfer/flow call parameters, metadata conditions, and cleanup effects as cited above, at the single
  pinned commit named at the top. Behaviour at any other commit is out of scope.
- Modelled only [ANALISIS]/[ESTIMASI]: the harness mirrors that branch order in Python with synthetic inputs. It does
  not execute postfiatd, does not serialize transactions, and observes no ledger, so it cannot evidence consensus,
  fee, signature, sequence, delegation, or reserve behaviour beyond the arithmetic stated in the source.
  `accountFunds`, `xrpLiquid`, `transferXRP`, `flow`, `trustCreate`, `isFrozen`, and directory removal are injected
  outcomes or boolean inputs, not reimplementations; their internal semantics (path finding, transfer rates, freeze
  rules, directory pages) are not modelled. All numeric examples are computed from the cited formulas, not measured on
  a ledger.
- Unproven / not executed: paths the source marks `LCOV_EXCL` (self-check `tecINTERNAL`, both `tecFAILED_PROCESSING`
  guards, both `tefBAD_LEDGER` directory failures) and the missing-account `tecNO_ENTRY` the comment says should never
  occur are modelled from the code text; no claim is made that upstream tests reach them. The doApply self branch is
  unreachable through preclaim as read. Partial-effect persistence after a failing doApply step, sandbox rollback, and
  invariant enforcement are not analysed. The missing-required-field path produces no TER in the source; its harness
  label is a modelling label, flagged wherever it appears.
