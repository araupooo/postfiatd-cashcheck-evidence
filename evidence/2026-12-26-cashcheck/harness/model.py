#!/usr/bin/env python3
"""Synthetic branch model of CashCheck (CheckCash) at a pinned commit.

This harness is synthetic: it does NOT execute postfiatd, does not build or
link any upstream code, and observes no ledger. It mirrors, in pure Python
(standard library only), the branch order read from the pinned source:
feature gate and base flag mask in generic preflight, the transactor's own
preflight (exactly one of Amount / DeliverMin, amount legality, currency),
the transactor's preclaim (check existence, destination, self-check,
account existence, destination tag, expiration, currency/issuer/sendMax,
funds, trust-line/issuer/authorization/freeze), and doApply native and
issued-currency effects including check deletion and owner-count change.
Result strings are the TER names used by that source; one label
("format_rejected") is a modelling label for a path where the source
produces no TER at all, and is marked as such in the report. Flow,
transfer, trust-line creation, and directory removal are modelled as
injected outcomes, not reimplemented.
"""

import hashlib
import json
import sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"

TF_FULLY_CANONICAL_SIG = 0x80000000
TF_INNER_BATCH_TXN = 0x40000000
TF_UNIVERSAL = TF_FULLY_CANONICAL_SIG | TF_INNER_BATCH_TXN
# No getFlagsMask override: base returns tfUniversalMask = ~tfUniversal.
UNIVERSAL_MASK = (~TF_UNIVERSAL) & 0xFFFFFFFF

C_MAX_VALUE = 9_999_999_999_999_999
C_MAX_OFFSET = 80
C_MAX_NATIVE_N = 100_000_000_000_000_000

# (field, style) in macro order.
TX_FIELDS = (
    ("sfCheckID", "soeREQUIRED"),
    ("sfAmount", "soeOPTIONAL"),
    ("sfDeliverMin", "soeOPTIONAL"),
)


def format_check(present_fields):
    for name, style in TX_FIELDS:
        if style == "soeREQUIRED" and name not in present_fields:
            return "format_rejected"
    return "format_ok"


def gate(feature_checks):
    if not feature_checks:
        return "temDISABLED"
    return "tesSUCCESS"


def flag_check(flags, feature_batch=True):
    if flags & UNIVERSAL_MASK:
        return "temINVALID_FLAG"
    if flags & TF_INNER_BATCH_TXN and not feature_batch:
        return "temINVALID_FLAG"
    return "tesSUCCESS"


def own_preflight(amount=None, deliver_min=None):
    """CashCheck::preflight in source order.

    amount / deliver_min are None when the field is absent, else a dict
    with sign (-1/0/1), native (bool), mantissa, and bad_currency (bool).
    Exactly one field must be present; the chosen value must be legal
    (native mantissa at most cMaxNativeN) and positive, and its currency
    must not be the bad currency.
    """
    if (amount is None) == (deliver_min is None):
        return "temMALFORMED"
    value = amount if amount is not None else deliver_min
    legal = (not value["native"]) or value["mantissa"] <= C_MAX_NATIVE_N
    if not legal or value["sign"] <= 0:
        return "temBAD_AMOUNT"
    if value["bad_currency"]:
        return "temBAD_CURRENCY"
    return "tesSUCCESS"


def amt(sign=1, native=True, mantissa=100, bad_currency=False):
    return {"sign": sign, "native": native, "mantissa": mantissa,
            "bad_currency": bad_currency}


def preclaim(check_exists=True, tx_is_destination=True, self_check=False,
             src_exists=True, dst_exists=True, require_dest_tag=False,
             check_has_dest_tag=False, expiration=None, parent_close=1000,
             currency_matches=True, issuer_matches=True, value=50,
             send_max=100, available=1000, native=True, increment=2,
             issuer_is_destination=False, trust_line_exists=True,
             feature_makes_trust_line=True, issuer_exists=True,
             require_auth=False, authorized=True, frozen=False):
    """CashCheck::preclaim in source order. Returns (result, branch)."""
    if not check_exists:
        return ("tecNO_ENTRY", "no_check")
    if not tx_is_destination:
        return ("tecNO_PERMISSION", "wrong_destination")
    if self_check:
        return ("tecINTERNAL", "self_check")
    if not src_exists or not dst_exists:
        return ("tecNO_ENTRY", "missing_account")
    if require_dest_tag and not check_has_dest_tag:
        return ("tecDST_TAG_NEEDED", "dest_tag_needed")
    # hasExpired: expiration present and parentCloseTime >= expiration.
    if expiration is not None and parent_close >= expiration:
        return ("tecEXPIRED", "expired")
    if not currency_matches:
        return ("temMALFORMED", "currency_mismatch")
    if not issuer_matches:
        return ("temMALFORMED", "issuer_mismatch")
    if value > send_max:
        return ("tecPATH_PARTIAL", "above_send_max")
    funds = available + (increment if native else 0)
    if value > funds:
        return ("tecPATH_PARTIAL", "insufficient_funds")
    if not native and not issuer_is_destination:
        if not trust_line_exists and not feature_makes_trust_line:
            return ("tecNO_LINE", "no_trust_line")
        if not issuer_exists:
            return ("tecNO_ISSUER", "no_issuer")
        if require_auth:
            if not trust_line_exists:
                return ("tecNO_AUTH", "require_auth_no_line")
            if not authorized:
                return ("tecNO_AUTH", "not_authorized")
        if frozen:
            return ("tecFROZEN", "frozen")
    return ("tesSUCCESS", "ok")


def cleanup(effects, self_send, dest_dir_remove_ok=True,
            owner_dir_remove_ok=True):
    """Shared doApply tail: directory removals, owner count, erase, apply."""
    if not self_send:
        if not dest_dir_remove_ok:
            return ("tefBAD_LEDGER", tuple(effects))
        effects.append("dir_remove_destination")
    if not owner_dir_remove_ok:
        return ("tefBAD_LEDGER", tuple(effects))
    effects.append("dir_remove_owner")
    effects.append("owner_count_adjust_-1")
    effects.append("erase_check")
    effects.append("apply_sandbox")
    return ("tesSUCCESS", tuple(effects))


def do_apply(check_exists=True, src_exists=True, dst_exists=True,
             self_send=False, native=True, amount=None, deliver_min=None,
             send_max=100, src_liquid=1000, transfer_result="tesSUCCESS",
             flow_result="tesSUCCESS", flow_actual_out=None,
             trust_line_exists=True, feature_makes_trust_line=True,
             fix1623=True, prior_balance=10**9, owner_count=1,
             reserve_base=10_000_000, reserve_inc=2_000_000,
             trust_create_result="tesSUCCESS",
             dest_dir_remove_ok=True, owner_dir_remove_ok=True):
    """CashCheck::doApply in source order. Returns (result, effects).

    Exactly one of amount / deliver_min is set, as preflight verified.
    transfer_result, flow_result, and trust_create_result are injected
    outcomes of the helpers the source calls.
    """
    effects = []
    if not check_exists:
        return ("tecFAILED_PROCESSING", ())
    if not src_exists or not dst_exists:
        return ("tecFAILED_PROCESSING", ())
    if not self_send:
        if native:
            if deliver_min is not None:
                deliver = max(deliver_min, min(send_max, src_liquid))
            else:
                deliver = amount
            if src_liquid < deliver:
                return ("tecUNFUNDED_PAYMENT", ())
            if deliver_min is not None and fix1623:
                effects.append("deliver_metadata_%d" % deliver)
            if transfer_result != "tesSUCCESS":
                return (transfer_result, tuple(effects))
            effects.append("transfer_native_%d" % deliver)
        else:
            if deliver_min is not None:
                flow_deliver = ("half_max", C_MAX_VALUE // 2, C_MAX_OFFSET)
            else:
                flow_deliver = amount
            effects.append("flow_deliver_%s" % (flow_deliver,))
            line_exists = trust_line_exists
            if feature_makes_trust_line and not line_exists:
                reserve = reserve_base + (owner_count + 1) * reserve_inc
                if prior_balance < reserve:
                    return ("tecNO_LINE_INSUF_RESERVE", tuple(effects))
                if trust_create_result != "tesSUCCESS":
                    return (trust_create_result, tuple(effects))
                effects.append("create_trust_line")
                effects.append("update_destination_account")
                line_exists = True
            if not line_exists:
                return ("tecNO_LINE", tuple(effects))
            if feature_makes_trust_line:
                effects.append("tweak_trust_line_limit_max")
            effects.append("flow_partial_%s" % (deliver_min is not None,))
            if flow_result != "tesSUCCESS":
                return (flow_result, tuple(effects))
            actual = flow_actual_out
            if actual is None:
                actual = deliver_min if deliver_min is not None else amount
            if deliver_min is not None:
                if actual < deliver_min:
                    return ("tecPATH_PARTIAL", tuple(effects))
                if fix1623 and not feature_makes_trust_line:
                    effects.append("deliver_metadata_%d" % actual)
            if feature_makes_trust_line:
                effects.append("deliver_metadata_%d" % actual)
            effects.append("restore_trust_line_limit")
    return cleanup(effects, self_send, dest_dir_remove_ok,
                   owner_dir_remove_ok)


def flow(feature=True, flags=0, amount=amt(), deliver_min=None,
         preclaim_kwargs=None, apply_kwargs=None):
    """Generic preflight order, then preclaim, then doApply."""
    result = gate(feature)
    if result != "tesSUCCESS":
        return (result, ())
    result = flag_check(flags)
    if result != "tesSUCCESS":
        return (result, ())
    result = own_preflight(amount, deliver_min)
    if result != "tesSUCCESS":
        return (result, ())
    result, _branch = preclaim(**(preclaim_kwargs or {}))
    if result != "tesSUCCESS":
        return (result, ())
    return do_apply(**(apply_kwargs or {"amount": 50}))


def check(name, detail, condition):
    return {"case": name, "detail": detail, "pass": bool(condition)}


def run_cases():
    cases = []

    def add(case):
        cases.append(case)

    # Format, gate, flags.
    add(check("format_required_fields_present",
              "sfCheckID plus sfAmount satisfies the format",
              format_check({"sfCheckID", "sfAmount"}) == "format_ok"
              and format_check({"sfCheckID", "sfDeliverMin"})
              == "format_ok"))
    add(check("format_missing_check_id_rejected",
              "missing required sfCheckID is rejected at construction, "
              "with no TER (modelling label)",
              format_check({"sfAmount"}) == "format_rejected"
              and format_check(set()) == "format_rejected"))
    add(check("format_both_optional_absent_still_format_ok",
              "sfAmount and sfDeliverMin are both optional in the "
              "format, so neither present is format-ok and only own "
              "preflight rejects it",
              format_check({"sfCheckID"}) == "format_ok"
              and format_check({"sfCheckID", "sfAmount", "sfDeliverMin"})
              == "format_ok"))
    add(check("gate_checks_off_tem_disabled",
              "featureChecks off returns temDISABLED in generic preflight",
              gate(False) == "temDISABLED" and gate(True) == "tesSUCCESS"))
    add(check("gate_off_precedes_invalid_flag_and_both_amounts",
              "disabled feature masks an invalid flag and a both-fields "
              "preflight failure",
              flow(feature=False, flags=1, amount=amt(),
                   deliver_min=amt()) == ("temDISABLED", ())))
    add(check("flags_zero_and_canonical_sig_pass_base_mask",
              "no getFlagsMask override; zero flags and the universal "
              "tfFullyCanonicalSig bit pass the base mask",
              flag_check(0) == "tesSUCCESS"
              and flag_check(TF_FULLY_CANONICAL_SIG) == "tesSUCCESS"))
    add(check("flags_inner_batch_without_batch_feature_invalid",
              "tfInnerBatchTxn passes the mask but is invalid without "
              "featureBatch; with it, it passes",
              flag_check(TF_INNER_BATCH_TXN, feature_batch=False)
              == "temINVALID_FLAG"
              and flag_check(TF_INNER_BATCH_TXN, feature_batch=True)
              == "tesSUCCESS"))
    add(check("flags_low_bit_invalid",
              "any non-universal flag bit returns temINVALID_FLAG",
              flag_check(1) == "temINVALID_FLAG"
              and flag_check(0xFFFFFFFF) == "temINVALID_FLAG"
              and flag_check(TF_UNIVERSAL) == "tesSUCCESS"))

    # Own preflight.
    add(check("preflight_neither_amount_nor_deliver_min_tem_malformed",
              "neither sfAmount nor sfDeliverMin returns temMALFORMED",
              own_preflight() == "temMALFORMED"))
    add(check("preflight_both_amount_and_deliver_min_tem_malformed",
              "both sfAmount and sfDeliverMin returns temMALFORMED, "
              "even when both values are valid",
              own_preflight(amt(), amt()) == "temMALFORMED"))
    add(check("preflight_zero_amount_tem_bad_amount",
              "zero sfAmount returns temBAD_AMOUNT",
              own_preflight(amount=amt(sign=0)) == "temBAD_AMOUNT"))
    add(check("preflight_negative_deliver_min_tem_bad_amount",
              "negative sfDeliverMin returns temBAD_AMOUNT",
              own_preflight(deliver_min=amt(sign=-1)) == "temBAD_AMOUNT"))
    add(check("preflight_illegal_native_mantissa_tem_bad_amount",
              "native mantissa above cMaxNativeN is not legal net; "
              "exactly cMaxNativeN passes; issued currency skips the "
              "native bound",
              own_preflight(amount=amt(mantissa=C_MAX_NATIVE_N + 1))
              == "temBAD_AMOUNT"
              and own_preflight(amount=amt(mantissa=C_MAX_NATIVE_N))
              == "tesSUCCESS"
              and own_preflight(amount=amt(native=False,
                                           mantissa=C_MAX_NATIVE_N + 1))
              == "tesSUCCESS"))
    add(check("preflight_bad_currency_tem_bad_currency",
              "bad currency returns temBAD_CURRENCY",
              own_preflight(amount=amt(native=False, bad_currency=True))
              == "temBAD_CURRENCY"))
    add(check("preflight_bad_amount_precedes_bad_currency",
              "illegal/non-positive amount is reported before bad "
              "currency; mutual exclusion is reported before both",
              own_preflight(amount=amt(sign=0, bad_currency=True))
              == "temBAD_AMOUNT"
              and own_preflight(amt(sign=0), amt(sign=0))
              == "temMALFORMED"))
    add(check("preflight_single_valid_field_passes",
              "valid sfAmount alone and valid sfDeliverMin alone each "
              "pass own preflight",
              own_preflight(amount=amt()) == "tesSUCCESS"
              and own_preflight(deliver_min=amt(native=False))
              == "tesSUCCESS"))

    # Preclaim: existence, destination, accounts, tag, expiration.
    add(check("preclaim_no_check_tec_no_entry",
              "missing check entry returns tecNO_ENTRY",
              preclaim(check_exists=False)[0] == "tecNO_ENTRY"))
    add(check("preclaim_no_check_precedes_wrong_destination",
              "check existence is checked before destination",
              preclaim(check_exists=False, tx_is_destination=False)
              == ("tecNO_ENTRY", "no_check")))
    add(check("preclaim_wrong_destination_tec_no_permission",
              "transaction account other than check destination "
              "returns tecNO_PERMISSION",
              preclaim(tx_is_destination=False)[0] == "tecNO_PERMISSION"))
    add(check("preclaim_self_check_tec_internal",
              "check source equal to destination returns tecINTERNAL",
              preclaim(self_check=True)[0] == "tecINTERNAL"))
    add(check("preclaim_missing_src_or_dst_account_tec_no_entry",
              "missing source or destination account entry returns "
              "tecNO_ENTRY",
              preclaim(src_exists=False)[0] == "tecNO_ENTRY"
              and preclaim(dst_exists=False)[0] == "tecNO_ENTRY"))
    add(check("preclaim_require_dest_tag_without_tag_tec_dst_tag_needed",
              "lsfRequireDestTag destination and no sfDestinationTag "
              "on the check returns tecDST_TAG_NEEDED; a tag on the "
              "check, or no requirement, passes",
              preclaim(require_dest_tag=True)[0] == "tecDST_TAG_NEEDED"
              and preclaim(require_dest_tag=True,
                           check_has_dest_tag=True)[0] == "tesSUCCESS"
              and preclaim(require_dest_tag=False)[0] == "tesSUCCESS"))
    add(check("preclaim_expired_at_parent_close_edge_tec_expired",
              "expiration equal to parent close time is expired "
              "(greater-or-equal comparison)",
              preclaim(expiration=1000, parent_close=1000)[0]
              == "tecEXPIRED"
              and preclaim(expiration=999, parent_close=1000)[0]
              == "tecEXPIRED"))
    add(check("preclaim_unexpired_and_absent_expiration_pass",
              "expiration after parent close time, and absent "
              "expiration, both pass",
              preclaim(expiration=1001, parent_close=1000)[0]
              == "tesSUCCESS"
              and preclaim(expiration=None)[0] == "tesSUCCESS"))
    add(check("preclaim_expired_precedes_currency_mismatch",
              "expiration is checked before currency/issuer/sendMax",
              preclaim(expiration=999, currency_matches=False)
              == ("tecEXPIRED", "expired")
              and preclaim(require_dest_tag=True, expiration=999)
              == ("tecDST_TAG_NEEDED", "dest_tag_needed")))

    # Preclaim: currency, issuer, sendMax, funds.
    add(check("preclaim_currency_mismatch_tem_malformed",
              "value currency different from sfSendMax currency "
              "returns temMALFORMED",
              preclaim(currency_matches=False)[0] == "temMALFORMED"))
    add(check("preclaim_issuer_mismatch_tem_malformed",
              "value issuer different from sfSendMax issuer returns "
              "temMALFORMED, after the currency check",
              preclaim(issuer_matches=False)
              == ("temMALFORMED", "issuer_mismatch")
              and preclaim(currency_matches=False, issuer_matches=False)
              == ("temMALFORMED", "currency_mismatch")))
    add(check("preclaim_value_above_send_max_tec_path_partial",
              "value above sfSendMax returns tecPATH_PARTIAL",
              preclaim(value=101, send_max=100)[0] == "tecPATH_PARTIAL"))
    add(check("preclaim_value_equal_send_max_passes",
              "value exactly equal to sfSendMax passes (strict "
              "greater-than)",
              preclaim(value=100, send_max=100, available=1000)[0]
              == "tesSUCCESS"))
    add(check("preclaim_insufficient_funds_tec_path_partial",
              "value above available funds returns tecPATH_PARTIAL",
              preclaim(value=50, available=40, native=False)[0]
              == "tecPATH_PARTIAL"))
    add(check("preclaim_native_increment_covers_shortfall",
              "native value gets one reserve increment added to "
              "available funds; the same shortfall in issued currency "
              "gets no increment",
              preclaim(value=50, available=48, increment=2, native=True)
              [0] == "tesSUCCESS"
              and preclaim(value=50, available=48, increment=2,
                           native=False)[0] == "tecPATH_PARTIAL"
              and preclaim(value=51, available=48, increment=2,
                           native=True)[0] == "tecPATH_PARTIAL"))
    add(check("preclaim_funds_equal_available_passes",
              "value exactly equal to available funds passes (strict "
              "greater-than)",
              preclaim(value=50, available=50, native=False)[0]
              == "tesSUCCESS"))

    # Preclaim: issued-currency trust line / issuer / auth / freeze.
    add(check("preclaim_native_skips_trust_line_block",
              "native value never enters the trust-line block",
              preclaim(native=True, trust_line_exists=False,
                       feature_makes_trust_line=False, issuer_exists=False,
                       frozen=True)[0] == "tesSUCCESS"))
    add(check("preclaim_issuer_is_destination_skips_block",
              "issuer equal to destination skips the whole block: an "
              "issuer can accept its own currency",
              preclaim(native=False, issuer_is_destination=True,
                       trust_line_exists=False,
                       feature_makes_trust_line=False, issuer_exists=False,
                       require_auth=True, frozen=True)[0] == "tesSUCCESS"))
    add(check("preclaim_no_trust_line_feature_off_tec_no_line",
              "no destination trust line and featureCheckCashMakes"
              "TrustLine off returns tecNO_LINE",
              preclaim(native=False, trust_line_exists=False,
                       feature_makes_trust_line=False)[0] == "tecNO_LINE"))
    add(check("preclaim_no_trust_line_feature_on_passes",
              "no trust line but the feature on passes preclaim when "
              "issuer exists, no auth is required, and not frozen",
              preclaim(native=False, trust_line_exists=False,
                       feature_makes_trust_line=True)[0] == "tesSUCCESS"))
    add(check("preclaim_no_issuer_tec_no_issuer",
              "missing issuer account returns tecNO_ISSUER, checked "
              "after the trust-line gate",
              preclaim(native=False, issuer_exists=False)[0]
              == "tecNO_ISSUER"
              and preclaim(native=False, trust_line_exists=False,
                           feature_makes_trust_line=False,
                           issuer_exists=False)
              == ("tecNO_LINE", "no_trust_line")))
    add(check("preclaim_require_auth_no_trust_line_tec_no_auth",
              "lsfRequireAuth issuer and no trust line returns "
              "tecNO_AUTH even with the makes-trust-line feature on",
              preclaim(native=False, trust_line_exists=False,
                       feature_makes_trust_line=True, require_auth=True)
              [0] == "tecNO_AUTH"))
    add(check("preclaim_require_auth_unauthorized_tec_no_auth",
              "existing but unauthorized trust line under "
              "lsfRequireAuth returns tecNO_AUTH",
              preclaim(native=False, require_auth=True, authorized=False)
              [0] == "tecNO_AUTH"))
    add(check("preclaim_require_auth_authorized_passes",
              "authorized trust line under lsfRequireAuth passes; "
              "without lsfRequireAuth, authorization is not consulted",
              preclaim(native=False, require_auth=True, authorized=True)
              [0] == "tesSUCCESS"
              and preclaim(native=False, require_auth=False,
                           authorized=False)[0] == "tesSUCCESS"))
    add(check("preclaim_frozen_destination_tec_frozen",
              "frozen destination trust line returns tecFROZEN",
              preclaim(native=False, frozen=True)[0] == "tecFROZEN"))
    add(check("preclaim_auth_precedes_frozen",
              "authorization failure is reported before freeze",
              preclaim(native=False, require_auth=True, authorized=False,
                       frozen=True) == ("tecNO_AUTH", "not_authorized")))

    # doApply: guards.
    add(check("apply_missing_check_or_account_tec_failed_processing",
              "check, source account, or destination account missing "
              "in doApply returns tecFAILED_PROCESSING with no effects",
              do_apply(check_exists=False, amount=50)
              == ("tecFAILED_PROCESSING", ())
              and do_apply(src_exists=False, amount=50)[0]
              == "tecFAILED_PROCESSING"
              and do_apply(dst_exists=False, amount=50)[0]
              == "tecFAILED_PROCESSING"))

    # doApply: native.
    result, effects = do_apply(amount=50)
    add(check("apply_native_amount_success_effects",
              "native sfAmount transfers exactly that amount, removes "
              "both directory links, owner count -1, erases the check, "
              "applies the sandbox",
              result == "tesSUCCESS"
              and effects == ("transfer_native_50",
                              "dir_remove_destination",
                              "dir_remove_owner",
                              "owner_count_adjust_-1",
                              "erase_check",
                              "apply_sandbox")))
    add(check("apply_native_deliver_min_capped_by_send_max_or_liquid",
              "native DeliverMin delivers min(sendMax, liquid) raised "
              "to at least DeliverMin: sendMax when liquid is ample "
              "(metadata under fix1623), liquid when liquid is the "
              "binding cap, DeliverMin at the liquid edge",
              "transfer_native_100" in do_apply(deliver_min=10,
                                                send_max=100,
                                                src_liquid=1000)[1]
              and "deliver_metadata_100" in do_apply(deliver_min=10,
                                                     send_max=100,
                                                     src_liquid=1000)[1]
              and "transfer_native_60" in do_apply(deliver_min=10,
                                                   send_max=100,
                                                   src_liquid=60)[1]
              and "transfer_native_10" in do_apply(deliver_min=10,
                                                   send_max=100,
                                                   src_liquid=10)[1]))
    add(check("apply_native_deliver_min_above_liquid_tec_unfunded",
              "native DeliverMin above liquid returns "
              "tecUNFUNDED_PAYMENT with no effects",
              do_apply(deliver_min=70, send_max=100, src_liquid=60)
              == ("tecUNFUNDED_PAYMENT", ())))
    add(check("apply_native_amount_above_liquid_tec_unfunded",
              "native sfAmount above liquid returns "
              "tecUNFUNDED_PAYMENT; exactly liquid passes",
              do_apply(amount=61, src_liquid=60)[0]
              == "tecUNFUNDED_PAYMENT"
              and do_apply(amount=60, src_liquid=60)[0] == "tesSUCCESS"))
    add(check("apply_native_transfer_failure_passthrough",
              "transfer helper failure is returned unchanged and no "
              "cleanup effects follow",
              do_apply(amount=50, transfer_result="tecPATH_PARTIAL")
              == ("tecPATH_PARTIAL", ())))

    # doApply: issued currency.
    result, effects = do_apply(native=False, amount=50)
    add(check("apply_iou_amount_flow_success_effects",
              "issued-currency sfAmount tweaks the limit, runs flow "
              "non-partial, records delivered metadata when the "
              "makes-trust-line feature is on, then cleans up",
              result == "tesSUCCESS"
              and "tweak_trust_line_limit_max" in effects
              and "flow_partial_False" in effects
              and "deliver_metadata_50" in effects
              and effects[-6:] == ("restore_trust_line_limit",
                                   "dir_remove_destination",
                                   "dir_remove_owner",
                                   "owner_count_adjust_-1",
                                   "erase_check",
                                   "apply_sandbox")))
    add(check("apply_iou_deliver_min_flow_target_half_max",
              "issued-currency DeliverMin asks flow for half of "
              "cMaxValue at cMaxOffset, partial payment allowed",
              any("half_max" in e and str(C_MAX_VALUE // 2) in e
                  for e in do_apply(native=False, deliver_min=10,
                                    flow_actual_out=20)[1])
              and "flow_partial_True" in do_apply(
                  native=False, deliver_min=10, flow_actual_out=20)[1]))
    add(check("apply_iou_deliver_min_below_min_tec_path_partial",
              "flow output below DeliverMin returns tecPATH_PARTIAL; "
              "exactly DeliverMin passes",
              do_apply(native=False, deliver_min=10, flow_actual_out=9)
              [0] == "tecPATH_PARTIAL"
              and do_apply(native=False, deliver_min=10,
                           flow_actual_out=10)[0] == "tesSUCCESS"))
    add(check("apply_iou_flow_failure_passthrough",
              "flow failure is returned unchanged before any cleanup",
              do_apply(native=False, amount=50,
                       flow_result="tecPATH_PARTIAL")[0]
              == "tecPATH_PARTIAL"
              and "erase_check" not in do_apply(
                  native=False, amount=50,
                  flow_result="tecPATH_PARTIAL")[1]))
    reserve_needed = 10_000_000 + 2 * 2_000_000
    add(check("apply_iou_create_trust_line_reserve_boundary",
              "creating the trust line needs prior balance at least "
              "reserve(ownerCount+1): below returns "
              "tecNO_LINE_INSUF_RESERVE, exactly equal creates it",
              do_apply(native=False, amount=50, trust_line_exists=False,
                       owner_count=1,
                       prior_balance=reserve_needed - 1)[0]
              == "tecNO_LINE_INSUF_RESERVE"
              and "create_trust_line" in do_apply(
                  native=False, amount=50, trust_line_exists=False,
                  owner_count=1, prior_balance=reserve_needed)[1]))
    add(check("apply_iou_trust_create_failure_passthrough",
              "trust-line creation failure is returned unchanged",
              do_apply(native=False, amount=50, trust_line_exists=False,
                       trust_create_result="tecDIR_FULL")[0]
              == "tecDIR_FULL"))
    add(check("apply_iou_no_trust_line_feature_off_tec_no_line",
              "no trust line and feature off reaches the peek and "
              "returns tecNO_LINE in doApply",
              do_apply(native=False, amount=50, trust_line_exists=False,
                       feature_makes_trust_line=False)[0] == "tecNO_LINE"))

    # Delivered-metadata matrix and cleanup.
    add(check("apply_delivered_metadata_feature_matrix",
              "native DeliverMin records metadata only under fix1623; "
              "issued DeliverMin records under fix1623 with feature "
              "off, and always with feature on; issued sfAmount "
              "records only with feature on",
              not any("deliver_metadata" in e for e in do_apply(
                  deliver_min=10, fix1623=False)[1])
              and "deliver_metadata_20" in do_apply(
                  native=False, deliver_min=10, flow_actual_out=20,
                  feature_makes_trust_line=False, fix1623=True)[1]
              and not any("deliver_metadata" in e for e in do_apply(
                  native=False, amount=50,
                  feature_makes_trust_line=False)[1])
              and "deliver_metadata_50" in do_apply(
                  native=False, amount=50,
                  feature_makes_trust_line=True, fix1623=False)[1]))
    add(check("apply_cleanup_dir_remove_failures_tef_bad_ledger",
              "destination directory removal failure and owner "
              "directory removal failure each return tefBAD_LEDGER, "
              "before owner-count change and erase",
              do_apply(amount=50, dest_dir_remove_ok=False)[0]
              == "tefBAD_LEDGER"
              and "erase_check" not in do_apply(
                  amount=50, dest_dir_remove_ok=False)[1]
              and do_apply(amount=50, owner_dir_remove_ok=False)[0]
              == "tefBAD_LEDGER"
              and "owner_count_adjust_-1" not in do_apply(
                  amount=50, owner_dir_remove_ok=False)[1]))
    add(check("apply_self_branch_skips_transfer_still_erases",
              "source equal to casher skips transfer and destination "
              "directory removal, but still removes the owner link, "
              "adjusts owner count -1, and erases the check",
              do_apply(self_send=True, amount=50)
              == ("tesSUCCESS",
                  ("dir_remove_owner", "owner_count_adjust_-1",
                   "erase_check", "apply_sandbox"))))

    # Full flow and negative space.
    add(check("flow_preflight_and_preclaim_failures_no_effects",
              "both-fields preflight failure and expired-check "
              "preclaim failure propagate with no effects",
              flow(amount=amt(), deliver_min=amt())
              == ("temMALFORMED", ())
              and flow(preclaim_kwargs={"expiration": 999})
              == ("tecEXPIRED", ())))
    success_effects = (do_apply(amount=50)[1]
                       + do_apply(native=False, amount=50)[1])
    add(check("never_creates_check_or_raises_owner_count",
              "no success effect creates a check or raises an owner "
              "count; every success erases the check exactly once",
              not any("create_check" in e or "owner_count_adjust_1" in e
                      or "owner_count_adjust_+" in e
                      for e in success_effects)
              and success_effects.count("erase_check") == 2))

    return cases


def main():
    results = run_cases()
    passed = sum(1 for r in results if r["pass"])
    total = len(results)
    compact = json.dumps(results, sort_keys=True, separators=(",", ":"))
    digest = hashlib.sha256(compact.encode("utf-8")).hexdigest()
    payload = {
        "pin": PIN,
        "passed": passed,
        "total": total,
        "overall_pass": passed == total,
        "digest": digest,
        "cases": results,
    }
    sys.stdout.write(json.dumps(payload, sort_keys=True, indent=2) + "\n")
    if passed == total:
        sys.stderr.write(
            "HARNESS PASS: %d/%d cases passed\n" % (passed, total))
    else:
        sys.stderr.write(
            "HARNESS FAIL: %d/%d cases passed\n" % (passed, total))
    sys.stderr.write("digest: %s\n" % digest)
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
