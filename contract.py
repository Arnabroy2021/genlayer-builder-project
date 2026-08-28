# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }

from genlayer import *
import json


class EvidenceAdjudicator(gl.Contract):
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
        response = gl.nondet.web.get(url)
        page_text = response.body.decode("utf-8")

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

- verdict=true only when the source provides sufficient evidence
  supporting the claim as written.
- verdict=false when the source contradicts the claim or does not
  provide enough evidence.
- score is your confidence in the verdict.
- Do not use facts that are not present in the supplied source.
- Keep reason under 400 characters.
"""

        result = gl.nondet.exec_prompt(prompt)

        data = json.loads(result)

        verdict = bool(data["verdict"])
        score = int(data["score"])
        reason = str(data["reason"])[:400]

        if score < 0:
            score = 0

        if score > 100:
            score = 100

        return {
            "verdict": verdict,
            "score": score,
            "reason": reason,
        }

    @gl.public.write
    def adjudicate(self, url: str, claim: str):

        def leader_fn():
            return self._analyze(url, claim)

        def validator_fn(leader_result):

            if not isinstance(leader_result, gl.vm.Return):
                return False

            try:
                leader_data = leader_result.calldata

                validator_data = self._analyze(
                    url,
                    claim
                )

                same_verdict = (
                    leader_data["verdict"]
                    == validator_data["verdict"]
                )

                score_difference = abs(
                    int(leader_data["score"])
                    - int(validator_data["score"])
                )

                close_score = score_difference <= 15

                return same_verdict and close_score

            except Exception:
                return False

        result = gl.vm.run_nondet_unsafe(
            leader_fn,
            validator_fn
        )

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
