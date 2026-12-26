<p align="center"><img src="assets/logo.png" alt="Blood Echo" width="280"></p>

# Blood Echo

**Status:** ✅ CAST — built and verified 2026-12-25
**Stance:** Open — Local. **Capabilities:** the first-party `pkg/http` package's declared set (`Clock`, `Fs`, `Net`, `Process`, `Random`, `Scheduler`) plus this spell's own `Fs` read of the policy file, the `Clock`, and `Stdio`.
**Writing:** the Ledger writing, cast on the Communion chain. Echo speaks to COM-03, COM-06, COM-07, and COM-11. No COM gate is marked passed by this chapter; the battery stands 0/12.

The spell reads one transaction (tx) from a public node twice — once in the node's JSON form, once in its binary form — renders both, and proves the two forms are the same transaction by recomputing the transaction ID from the binary blob with the blood-xrpl codec and matching it against the hash the node reports. The spell speaks exactly one method, `tx`. **The spell never signs. The spell never submits.** No code path in this spell builds a transaction.

## Protocol

```
$ blood_echo fixtures/policy-testnet.txt 4BABC10C7471DB649B14AB0F06296B85182BE48E6C785ABA13A9B9FCDD9E0F65
ECHO hash=4BABC10C7471DB649B14AB0F06296B85182BE48E6C785ABA13A9B9FCDD9E0F65 type=Payment account=rJjHYTCPpNA3qAM8ZpCDtip3a8xg7B8PFo destination=rx1M3XPrzog4bcyo3ENdgCmDL27r6HZiT fee_drops=12 sequence=0 amount_drops=100000000 amount_xrp=100.000000 result=tesSUCCESS ledger_index=794124 validated=true
ECHO_TXID computed=4BABC10C7471DB649B14AB0F06296B85182BE48E6C785ABA13A9B9FCDD9E0F65 match=true
TransactionType UInt16 Payment
# ... 11 further DECODE field lines, elided here; the codec renders the whole blob
WITNESS node=http://s.altnet.rippletest.net:51234/ ledger_index=794124 retrieved_unix=1798243419 validated=true
```

The full verdict set and the failure modes stand in [SPELL.md](SPELL.md) and in the source header of `main.blood`.

## Proof tier

The headline proof is a **live two-form read with an independent hash check**: the cross-check recomputes the transaction ID in Python with hashlib and requires three-way agreement — the node's hash, the spell's computed ID, and the Python ID. The lab adds a staged mismatch: the JSON form of one transaction paired with the binary form of another must earn txid_mismatch and exit 1.

## Caller

`echo.py` is the independent cross-check. It ports the render to Python and runs the Blood binary against the lab double and against the live testnet node with a non-Blood control.

- `python3 echo.py check` — every line must read AGREE

## Receipts (2026-12-25)

- `blood check` ok · `blood lint` 0 findings · `blood test` **6 of 6**
- Binary: `blood_echo`, 1,931,840 bytes, native ELF
- Lab run: a body-aware stub in the cross-check served the recorded JSON and binary forms of the faucet payment; the spell rendered both, matched the ID, and refused a staged mismatched pair with txid_mismatch
- Live run: the spell read the faucet XRP payment and the fixture IOU payment from the live node in both forms; the recomputed IDs matched the node's hashes and the Python hashlib recomputation on both
- Cross-check: `echo.py check` — **AGREE** on all 7 cases

## The law

Blood is an early pre-alpha language. Nothing in this org touches keys, payments, or production systems. Every spell declares its reach in its own source, and the compiler enforces the declaration. A manifest describes intent. Only the compiler, the execution environment, and independent tests enforce it.

*Agents bound by Blood.*
