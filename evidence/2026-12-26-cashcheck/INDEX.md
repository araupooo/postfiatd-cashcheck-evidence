# Claim index — CashCheck

Pinned upstream commit `0085a1ff885d6a446369cf73a4430f75af22be55`. One row per harness case in `harness/model.py`, in harness order. The harness is synthetic and does not execute postfiatd.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| C1 | `include/xrpl/protocol/detail/transactions.macro:269-271`; `format_required_fields_present` | format ok | verified |
| C2 | `include/xrpl/protocol/detail/transactions.macro:269-271; src/libxrpl/protocol/STTx.cpp:88-93`; `format_missing_check_id_rejected` | format_rejected (modelling label, no TER) | verified |
| C3 | `include/xrpl/protocol/detail/transactions.macro:269-271`; `format_both_optional_absent_still_format_ok` | format ok; preflight rejects | verified |
| C4 | `include/xrpl/protocol/detail/transactions.macro:266; src/xrpld/app/tx/detail/Transactor.h:416-420`; `gate_checks_off_tem_disabled` | temDISABLED | verified |
| C5 | `src/xrpld/app/tx/detail/Transactor.h:416-434`; `gate_off_precedes_invalid_flag_and_both_amounts` | temDISABLED, flag/preflight not reached | verified |
| C6 | `src/xrpld/app/tx/detail/CashCheck.h:36-43; src/xrpld/app/tx/detail/Transactor.cpp:302-306`; `flags_zero_and_canonical_sig_pass_base_mask` | tesSUCCESS | verified |
| C7 | `src/xrpld/app/tx/detail/Transactor.cpp:234-235`; `flags_inner_batch_without_batch_feature_invalid` | temINVALID_FLAG; passes with featureBatch | verified |
| C8 | `include/xrpl/protocol/TxFlags.h:60-63; src/xrpld/app/tx/detail/Transactor.cpp:87-93`; `flags_low_bit_invalid` | temINVALID_FLAG | verified |
| C9 | `src/xrpld/app/tx/detail/CashCheck.cpp:38-48`; `preflight_neither_amount_nor_deliver_min_tem_malformed` | temMALFORMED | verified |
| C10 | `src/xrpld/app/tx/detail/CashCheck.cpp:38-48`; `preflight_both_amount_and_deliver_min_tem_malformed` | temMALFORMED | verified |
| C11 | `src/xrpld/app/tx/detail/CashCheck.cpp:50-57`; `preflight_zero_amount_tem_bad_amount` | temBAD_AMOUNT | verified |
| C12 | `src/xrpld/app/tx/detail/CashCheck.cpp:50-57`; `preflight_negative_deliver_min_tem_bad_amount` | temBAD_AMOUNT | verified |
| C13 | `src/xrpld/app/tx/detail/CashCheck.cpp:52-57; include/xrpl/protocol/STAmount.h:632-636,76`; `preflight_illegal_native_mantissa_tem_bad_amount` | temBAD_AMOUNT above cMaxNativeN; edge passes | verified |
| C14 | `src/xrpld/app/tx/detail/CashCheck.cpp:59-63`; `preflight_bad_currency_tem_bad_currency` | temBAD_CURRENCY | verified |
| C15 | `src/xrpld/app/tx/detail/CashCheck.cpp:38-63`; `preflight_bad_amount_precedes_bad_currency` | temMALFORMED / temBAD_AMOUNT before temBAD_CURRENCY | verified |
| C16 | `src/xrpld/app/tx/detail/CashCheck.cpp:38-65`; `preflight_single_valid_field_passes` | tesSUCCESS | verified |
| C17 | `src/xrpld/app/tx/detail/CashCheck.cpp:71-76`; `preclaim_no_check_tec_no_entry` | tecNO_ENTRY | verified |
| C18 | `src/xrpld/app/tx/detail/CashCheck.cpp:71-84`; `preclaim_no_check_precedes_wrong_destination` | tecNO_ENTRY (no_check branch) | verified |
| C19 | `src/xrpld/app/tx/detail/CashCheck.cpp:78-84`; `preclaim_wrong_destination_tec_no_permission` | tecNO_PERMISSION | verified |
| C20 | `src/xrpld/app/tx/detail/CashCheck.cpp:85-94`; `preclaim_self_check_tec_internal` | tecINTERNAL | verified |
| C21 | `src/xrpld/app/tx/detail/CashCheck.cpp:95-104`; `preclaim_missing_src_or_dst_account_tec_no_entry` | tecNO_ENTRY | verified |
| C22 | `src/xrpld/app/tx/detail/CashCheck.cpp:106-114`; `preclaim_require_dest_tag_without_tag_tec_dst_tag_needed` | tecDST_TAG_NEEDED; tag present passes | verified |
| C23 | `src/xrpld/app/tx/detail/CashCheck.cpp:117-121; src/libxrpl/ledger/View.cpp:174-181`; `preclaim_expired_at_parent_close_edge_tec_expired` | tecEXPIRED (edge inclusive) | verified |
| C24 | `src/xrpld/app/tx/detail/CashCheck.cpp:117-121; src/libxrpl/ledger/View.cpp:174-181`; `preclaim_unexpired_and_absent_expiration_pass` | tesSUCCESS | verified |
| C25 | `src/xrpld/app/tx/detail/CashCheck.cpp:106-137`; `preclaim_expired_precedes_currency_mismatch` | tecDST_TAG_NEEDED / tecEXPIRED before amount checks | verified |
| C26 | `src/xrpld/app/tx/detail/CashCheck.cpp:131-137`; `preclaim_currency_mismatch_tem_malformed` | temMALFORMED | verified |
| C27 | `src/xrpld/app/tx/detail/CashCheck.cpp:131-143`; `preclaim_issuer_mismatch_tem_malformed` | temMALFORMED, currency first | verified |
| C28 | `src/xrpld/app/tx/detail/CashCheck.cpp:144-148`; `preclaim_value_above_send_max_tec_path_partial` | tecPATH_PARTIAL | verified |
| C29 | `src/xrpld/app/tx/detail/CashCheck.cpp:144-148`; `preclaim_value_equal_send_max_passes` | tesSUCCESS (strict greater-than) | verified |
| C30 | `src/xrpld/app/tx/detail/CashCheck.cpp:152-172`; `preclaim_insufficient_funds_tec_path_partial` | tecPATH_PARTIAL | verified |
| C31 | `src/xrpld/app/tx/detail/CashCheck.cpp:160-172`; `preclaim_native_increment_covers_shortfall` | native +increment passes; issued fails | verified |
| C32 | `src/xrpld/app/tx/detail/CashCheck.cpp:167-172`; `preclaim_funds_equal_available_passes` | tesSUCCESS (strict greater-than) | verified |
| C33 | `src/xrpld/app/tx/detail/CashCheck.cpp:175-177`; `preclaim_native_skips_trust_line_block` | tesSUCCESS, block skipped | verified |
| C34 | `src/xrpld/app/tx/detail/CashCheck.cpp:175-177`; `preclaim_issuer_is_destination_skips_block` | tesSUCCESS, block skipped | verified |
| C35 | `src/xrpld/app/tx/detail/CashCheck.cpp:178-187`; `preclaim_no_trust_line_feature_off_tec_no_line` | tecNO_LINE | verified |
| C36 | `src/xrpld/app/tx/detail/CashCheck.cpp:178-187`; `preclaim_no_trust_line_feature_on_passes` | tesSUCCESS | verified |
| C37 | `src/xrpld/app/tx/detail/CashCheck.cpp:178-196`; `preclaim_no_issuer_tec_no_issuer` | tecNO_ISSUER; tecNO_LINE first when feature off | verified |
| C38 | `src/xrpld/app/tx/detail/CashCheck.cpp:198-205`; `preclaim_require_auth_no_trust_line_tec_no_auth` | tecNO_AUTH | verified |
| C39 | `src/xrpld/app/tx/detail/CashCheck.cpp:207-222`; `preclaim_require_auth_unauthorized_tec_no_auth` | tecNO_AUTH | verified |
| C40 | `src/xrpld/app/tx/detail/CashCheck.cpp:198-222`; `preclaim_require_auth_authorized_passes` | tesSUCCESS | verified |
| C41 | `src/xrpld/app/tx/detail/CashCheck.cpp:230-234`; `preclaim_frozen_destination_tec_frozen` | tecFROZEN | verified |
| C42 | `src/xrpld/app/tx/detail/CashCheck.cpp:198-234`; `preclaim_auth_precedes_frozen` | tecNO_AUTH before tecFROZEN | verified |
| C43 | `src/xrpld/app/tx/detail/CashCheck.cpp:247-265`; `apply_missing_check_or_account_tec_failed_processing` | tecFAILED_PROCESSING, no effects | verified |
| C44 | `src/xrpld/app/tx/detail/CashCheck.cpp:286-325,478-513`; `apply_native_amount_success_effects` | tesSUCCESS, transfer, owner -1, erase | verified |
| C45 | `src/xrpld/app/tx/detail/CashCheck.cpp:296-316`; `apply_native_deliver_min_capped_by_send_max_or_liquid` | delivers min(sendMax, liquid) raised to DeliverMin | verified |
| C46 | `src/xrpld/app/tx/detail/CashCheck.cpp:298-312`; `apply_native_deliver_min_above_liquid_tec_unfunded` | tecUNFUNDED_PAYMENT | verified |
| C47 | `src/xrpld/app/tx/detail/CashCheck.cpp:298-312`; `apply_native_amount_above_liquid_tec_unfunded` | tecUNFUNDED_PAYMENT; equal liquid passes | verified |
| C48 | `src/xrpld/app/tx/detail/CashCheck.cpp:318-325`; `apply_native_transfer_failure_passthrough` | transfer result unchanged, no cleanup | verified |
| C49 | `src/xrpld/app/tx/detail/CashCheck.cpp:410-475,478-513`; `apply_iou_amount_flow_success_effects` | tesSUCCESS, flow, metadata, erase | verified |
| C50 | `src/xrpld/app/tx/detail/CashCheck.cpp:329-339,433-447`; `apply_iou_deliver_min_flow_target_half_max` | flow target cMaxValue/2 at cMaxOffset, partial | verified |
| C51 | `src/xrpld/app/tx/detail/CashCheck.cpp:455-463`; `apply_iou_deliver_min_below_min_tec_path_partial` | tecPATH_PARTIAL; equal passes | verified |
| C52 | `src/xrpld/app/tx/detail/CashCheck.cpp:449-453`; `apply_iou_flow_failure_passthrough` | flow result unchanged, no erase | verified |
| C53 | `src/xrpld/app/tx/detail/CashCheck.cpp:351-370; include/xrpl/protocol/Fees.h:48-53`; `apply_iou_create_trust_line_reserve_boundary` | tecNO_LINE_INSUF_RESERVE below; equal creates | verified |
| C54 | `src/xrpld/app/tx/detail/CashCheck.cpp:377-396`; `apply_iou_trust_create_failure_passthrough` | creation result unchanged | verified |
| C55 | `src/xrpld/app/tx/detail/CashCheck.cpp:410-412`; `apply_iou_no_trust_line_feature_off_tec_no_line` | tecNO_LINE | verified |
| C56 | `src/xrpld/app/tx/detail/CashCheck.cpp:314-316,464-472`; `apply_delivered_metadata_feature_matrix` | metadata per fix1623/feature matrix | verified |
| C57 | `src/xrpld/app/tx/detail/CashCheck.cpp:478-504`; `apply_cleanup_dir_remove_failures_tef_bad_ledger` | tefBAD_LEDGER, no owner change/erase | verified |
| C58 | `src/xrpld/app/tx/detail/CashCheck.cpp:281-282,478-513`; `apply_self_branch_skips_transfer_still_erases` | tesSUCCESS, no transfer, owner -1, erase | verified |
| C59 | `src/xrpld/app/tx/detail/CashCheck.cpp:38-48,117-121`; `flow_preflight_and_preclaim_failures_no_effects` | temMALFORMED / tecEXPIRED, no effects | verified |
| C60 | `src/xrpld/app/tx/detail/CashCheck.cpp:241-513`; `never_creates_check_or_raises_owner_count` | no check creation or owner-count increase | verified |
