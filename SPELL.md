# Blood Echo — the spell

**Status:** Cast

## Purpose

The spell reads one transaction (tx) from a public node twice — once in the node's JSON form, once in its binary form — renders both, and proves the two forms are the same transaction by recomputing the transaction ID from the binary blob with the blood-xrpl codec and matching it against the hash the node reports. The spell speaks exactly one method: `tx`. The methods change nothing on any ledger. The spell stands on the Communion chain: Blood Gate's policy judges the node, the policy configures the transport, and `pkg/http` carries the read that rides POST.

## The law of this spell

Echo never signs. Echo never submits. The spell holds no keys. The spell's requests are reads, and reads are all the spell can express: no code path in this spell builds a transaction, a signature, or a submission.

## Stance

- **Stance:** Open — Local.
- **Declared capabilities:** the first-party `pkg/http` package declares Clock, Fs, Net, Process, Random, and Scheduler. This spell's own source adds an Fs read of the policy file, the Clock for the witness line, and Stdio. The declared set is wide because the package's set is wide. The fact is reported, not hidden.
- **Enforced restriction:** three mechanisms bind this spell, and each is named. The Gate judgement runs before the request is built, and a DENY ends the run with no wire contact. The parsed policy becomes the `ClientFetchConfig`, so judge and client read the same document in the same run. The response limit is enforced by `pkg/http` while the body arrives.
- **Stated plainly:** the spell reads only the policy file named in its first argument and queries only the node the policy admits. Those are disciplines of this spell's code. The capability grant itself is the wide one above, and no narrower grant is claimed.

## Protocol

Usage: `blood_echo <policy-file> <tx-hash> [node-url]`. The node defaults to `http://s.altnet.rippletest.net:51234/`, a public XRPL testnet node in its plain-HTTP form. The verdict set stands in the source header of `main.blood`, and the protocol block in README.md shows a real run.

- Exit 0 on a rendered result.
- Exit 1 on a Gate denial, a node error, or a transport failure.
- Exit 2 on a shape, policy, or usage error, before any wire contact.

## The rendering

- The codec files in this repo (amounts.blood, codec.blood, decode.blood, fields.blood, keys.blood, ripemd160.blood, types.blood) are byte-for-byte copies of the blood-xrpl package files. The cross-check proves the pinning with diffs on every run. The spell adds no codec code of its own beyond a hex reader for the node's blob.
- The codec's hex renderer speaks lowercase; the node's hashes speak uppercase. The spell folds both sides before it compares, and prints the computed ID in the node's uppercase form. The first build compared raw cases and reported a false mismatch; the cross-check caught it, and the fix stands in the code.
- A txid mismatch is a hard failure with its own exit. If the blob the node served does not hash to the ID the node claims, the spell says so and trusts neither form.
- The node's word for a missing transaction is txnNotFound on this build. The spell renders the node's word verbatim, whichever build answers.

## Limits

One transaction, one node, two reads per run. The response limit is 1,048,576 bytes: a binary transaction carries its metadata as hex, and the pair of reads is heavy. The response limit is 1048576 bytes at the wire. The request timeout is 20 seconds. Plain HTTP only: `pkg/tls` stays unaudited and unused.

## Failure modes

- A denied node earns no wire contact.
- A malformed argument earns no wire contact and no policy judgement.
- A node error renders in the node's own word. The spell never invents a friendlier one.
- An undecodable reply earns `bad_response`. The spell never renders a partial result as if it were whole.

## Proof tier

The headline proof is a **live two-form read with an independent hash check**: the cross-check recomputes the transaction ID in Python with hashlib and requires three-way agreement — the node's hash, the spell's computed ID, and the Python ID. The lab adds a staged mismatch: the JSON form of one transaction paired with the binary form of another must earn txid_mismatch and exit 1.

## Communion battery

This spell speaks to COM-03 (destination policy), COM-06 (resource limits), COM-07 (response validation), and COM-11 (execution evidence). This chapter marks no COM gate passed. The battery stands 0/12 until a dedicated qualification run.
