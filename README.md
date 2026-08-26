# Evidence Adjudicator — GenLayer Builder Project

A substantive GenLayer Intelligent Contract that uses nondeterministic
validator consensus to adjudicate whether a real-world claim is supported
by a public web source.

## Why this is different from a normal smart contract

The previous version only stored and returned a number. This version uses
GenLayer's core capability:

1. A leader fetches a public web page.
2. The leader asks an AI model to judge a user-provided claim against that
   source.
3. Each validator independently fetches the same source and performs the
   same analysis.
4. Validators compare the substantive `verdict` and allow only a small
   confidence-score tolerance.
5. The result is stored only after GenLayer reaches consensus.

This is an actual real-world judgment workflow rather than a deterministic
setter/getter demo.

## Example

Source:
https://example.com/

Claim:
"Example Domain is presented as an example website."

The transaction calls:

`adjudicate(url, claim)`

The contract stores:

- source URL
- claim
- consensus verdict
- confidence score
- short evidence-based reason

## Consensus design

The contract uses:

`gl.vm.run_nondet_unsafe(leader_fn, validator_fn)`

The validator DOES NOT trust the leader output. It independently runs the
web + LLM analysis and compares the meaningful decision fields.

- `verdict` must match exactly.
- `score` may differ by at most 15 points.
- free-form reasoning is intentionally not compared because different AI
  validators can express the same conclusion in different words.

Storage writes occur only after the nondeterministic consensus operation.

## Important security/design notes

- Validators independently inspect the source.
- The prompt explicitly tells the model not to use facts outside the source.
- The page content is bounded before it is placed into the prompt.
- Only compact decision fields are stored on-chain.
- If validators cannot reach consensus, the transaction should not update
  the stored result.

## Files

- `contract.py` — complete Intelligent Contract
- `README.md` — project explanation and submission context

## Suggested Studio demo

Use a stable public page and a simple claim that can be verified from that
page. Then show the transaction execution and the resulting stored verdict.

For the reviewer, the important code is `adjudicate()`:
the leader and validators both execute `_analyze()`, and the validator
independently checks the leader's substantive result.
