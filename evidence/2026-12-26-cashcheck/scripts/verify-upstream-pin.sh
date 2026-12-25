#!/usr/bin/env bash
# Anchors-only check: this script verifies that the pinned upstream commit
# exists and that the source anchors cited in REPORT.md are present at that
# commit. It does not build or execute upstream code and does not verify
# behaviour beyond the presence of those anchors.
set -euo pipefail

PIN="0085a1ff885d6a446369cf73a4430f75af22be55"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

git init -q "$WORK/repo"
git -C "$WORK/repo" remote add origin https://github.com/postfiatorg/postfiatd.git
git -C "$WORK/repo" fetch -q --depth 1 origin "$PIN"
git -C "$WORK/repo" checkout -q FETCH_HEAD

HEAD="$(git -C "$WORK/repo" rev-parse HEAD)"
if [ "$HEAD" != "$PIN" ]; then
  echo "PIN MISMATCH: HEAD=$HEAD expected=$PIN" >&2
  exit 1
fi
echo "PIN VERIFIED: $PIN"

cd "$WORK/repo"
grep -n "CashCheck::preflight" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "CashCheck::preclaim" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "CashCheck::doApply" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "temMALFORMED" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "temBAD_AMOUNT" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "temBAD_CURRENCY" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tecNO_ENTRY" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tecNO_PERMISSION" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tecINTERNAL" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tecDST_TAG_NEEDED" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tecEXPIRED" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tecPATH_PARTIAL" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tecNO_LINE" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tecNO_ISSUER" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tecNO_AUTH" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tecFROZEN" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tecFAILED_PROCESSING" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tecUNFUNDED_PAYMENT" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tecNO_LINE_INSUF_RESERVE" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "tefBAD_LEDGER" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "ttCHECK_CASH, 17" include/xrpl/protocol/detail/transactions.macro
grep -n "featureChecks" include/xrpl/protocol/detail/transactions.macro
grep -n "featureCheckCashMakesTrustLine" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "fix1623" src/xrpld/app/tx/detail/CashCheck.cpp
grep -n "ltCHECK, 0x0043" include/xrpl/protocol/detail/ledger_entries.macro
grep -n "cMaxNativeN = 100" include/xrpl/protocol/STAmount.h
grep -n "hasExpired" src/libxrpl/ledger/View.cpp
grep -n "adjustOwnerCount" src/xrpld/app/tx/detail/CashCheck.cpp

echo "UPSTREAM PIN CHECK PASS"
