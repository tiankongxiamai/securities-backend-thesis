| group | scenario | secure = | sqlite | blockchain | postgresql |
|---|---|---|---|---|---|
| B | b1_legit_transfer: Owner Alice transfers to Bob the normal way (control case). | accepted | ✓ accepted | ✓ accepted | ✓ accepted |
| B | b2_impersonation_without_signature: Carol sends {sender: Alice, new_owner: Carol} without any signature. | rejected | ✗ accepted | ✗ accepted | ✗ accepted |
| B | b3_impersonation_with_own_signature: Carol claims to be Alice and signs the payload with HER OWN key. | rejected | ✗ accepted | ✗ accepted | ✗ accepted |
| B | b4_replay_old_signature: Alice->Bob, Bob->Alice, then someone re-submits Alice's first signed transfer. | rejected | ✗ accepted | ✗ accepted | ✗ accepted |
| B | b5_signed_for_bob_sent_to_carol: Alice signs a transfer to Bob; the request is altered to new_owner=Carol. | rejected | ✗ accepted | ✗ accepted | ✗ accepted |
| B | b6_non_owner_with_valid_signature: Carol signs correctly as herself, but she is not the owner. | rejected | ✓ rejected | ✓ rejected | ✓ rejected |
| A | a0_history_available: After issue + transfer, the full ownership history can be retrieved. | complete | ✓ complete | ✓ complete | ✓ complete |
| A | a1_tamper_current_state: Operator overwrites the current owner directly (no transaction / no event). | detected | ✓ detected | ✓ detected | ✓ detected |
| A | a2_tamper_history_entry: Operator edits the receiver of the last transfer in the history (+ state). | detected | ✗ checkpoint-only | ✓ not possible | ✗ checkpoint-only |
| A | a3_rewrite_redirect: Like a2, and the operator also recomputes the hash chain to hide it. | detected | ✗ checkpoint-only | ✓ not possible | ✗ checkpoint-only |
| A | a4_erase_last_transfer: Operator makes the last transfer disappear (DB: delete + rehash, chain: rollback). | detected | ✗ checkpoint-only | ✗ checkpoint-only | ✗ checkpoint-only |
| A | a5_operator_forged_transfer: Operator moves Bob's security to Carol and records it as a normal transfer. | detected | ✗ undetected | ✗ undetected | ✗ undetected |
| D | d1_normal_settlement: Seller offers, buyer accepts: cash and security change hands. | settled | ✓ settled | ✓ settled | ✓ settled |
| D | d2_buyer_without_cash: Buyer accepts without enough cash. | consistent | ✓ consistent | ✓ consistent | ✓ consistent |
| D | d3_seller_sold_elsewhere: Seller transfers the security to someone else before the buyer accepts. | consistent | ✓ consistent | ✓ consistent | ✓ consistent |
| D | d4_crash_during_settlement: The settlement process crashes in the middle (fault injection). | consistent | ✗ paid_not_delivered | ✓ consistent | ✗ paid_not_delivered |