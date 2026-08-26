# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h" }

import json
from genlayer import *


class EvidenceAdjudicator(gl.Contract):
    """
    GenLayer Intelligent Contract:
    Validators independently inspect a public web source and judge
    whether a user-provided claim is supported by that source.

    The important part is the leader/validator consensus:
      1. Leader fetches the web page and asks an LLM for a structured verdict.
      2. Every validator independently repeats the same web+LLM analysis.
      3. Validators compare the decision fields, not just the leader's formatting.
      4. State is written only after GenLayer consensus succeeds.
    """

    last_url: str
    last_claim: str
    last_verdict: bool
    last_score: u256
    last_reason: str

    def __init__(self):
        self.last_url = ""
        self.last_claim = ""
        self.last_verdict = False
        self.last_score = u256(0)
        self.last_reason = ""

    def _analyze(self, url: str, claim: str):
        # This function is intentionally non-deterministic.
        # It is called independently by the leader and every validator.
        response = gl.nondet.web.get(url)
        page_text = response.body.decode("utf-8")

        # Keep the prompt bounded while preserving enough source context
        # for a meaningful judgment.
        page_text = page_text[:12000]

        prompt = f"""
You are an evidence adjudicator.

Claim to verify:
{claim}

Public source URL:
{url}

Source content:
{page_text}

Decide whether the source supports the claim.

Return ONLY valid JSON with exactly these fields:
{{
  "verdict": true or false,
  "score": integer from 0 to 100,
  "reason": "brief evidence-based explanation"
}}

Rules:
- verdict=true only when the source provides sufficient evidence supporting
  the claim as written.
- verdict=false when the source contradicts the claim or does not provide
  enough evidence.
- score is your confidence in the verdict, not a measure of popularity.
- Do not use facts that are not present in the supplied source.
- Keep reason under 400 characters.
"""
        result = gl.nondet.exec_prompt(prompt)
        data = json.loads(result)

        # Normalize the fields that validators will compare.
        return {
            "verdict": bool(data["verdict"]),
            "score": int(data["score"]),
            "reason": str(data["reason"])[:400],
        }

    @gl.public.write
    def adjudicate(self, url: str, claim: str):
        """
        Resolve a real-world evidence question using GenLayer validator
        consensus. The contract stores the agreed result only after the
        nondeterministic operation reaches consensus.
        """

        def leader_fn():
            return self._analyze(url, claim)

        def validator_fn(leader_result) -> bool:
            if not isinstance(leader_result, gl.vm.Return):
                return False

            # IMPORTANT: validators independently fetch and analyze the
            # source instead of trusting the leader's answer.
            validator_data = self._analyze(url, claim)
            leader_data = leader_result.calldata

            # The reasoning text may differ between AI validators.
            # The substantive decision must agree; confidence may differ
            # within a small tolerance.
            same_verdict = (
                leader_data["verdict"] == validator_data["verdict"]
            )
            close_score = (
                abs(
                    int(leader_data["score"]) -
                    int(validator_data["score"])
                ) <= 15
            )

            return same_verdict and close_score

        result = gl.vm.run_nondet_unsafe(leader_fn, validator_fn)

        # Deterministic state changes happen only AFTER consensus.
        self.last_url = url
        self.last_claim = claim
        self.last_verdict = result["verdict"]
        self.last_score = u256(result["score"])
        self.last_reason = result["reason"]

        return result

    @gl.public.view
    def get_result(self):
        return {
            "url": self.last_url,
            "claim": self.last_claim,
            "verdict": self.last_verdict,
            "score": self.last_score,
            "reason": self.last_reason,
        }
