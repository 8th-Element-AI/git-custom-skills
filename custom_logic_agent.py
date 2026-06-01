from typing import List

from core.skills.logic_skill import LogicSkill
from core.context.classes.context import Context

# Keywords that indicate a high-importance guideline.
_HIGH_IMPORTANCE_KEYWORDS = {
    "must", "required", "mandatory", "shall", "prohibited",
    "never", "always", "critical", "immediate", "zero tolerance",
}

# Keywords that indicate a medium-importance guideline.
_MEDIUM_IMPORTANCE_KEYWORDS = {
    "should", "recommended", "expected", "encouraged",
    "preferred", "advised", "strongly",
}


def _score_line(line: str) -> int:
    """Return a numeric priority score for a single guideline line.

    Scoring heuristics (custom logic — no LLM):
    - High-importance keyword  → +10 per occurrence
    - Medium-importance keyword → +5 per occurrence
    - Length bonus: longer lines carry more detail → +1 per 20 chars (capped at +5)
    """
    lower = line.lower()
    score = 0
    for kw in _HIGH_IMPORTANCE_KEYWORDS:
        score += lower.count(kw) * 10
    for kw in _MEDIUM_IMPORTANCE_KEYWORDS:
        score += lower.count(kw) * 5
    score += min(len(line) // 20, 5)
    return score


class GuidelineScorerSkill(LogicSkill):
    """
    Scores and re-ranks a numbered list of guidelines by importance using
    keyword-heuristic logic.  Produces a final document with a confidence
    header and guidelines sorted from highest to lowest priority.

    This skill contains entirely custom code — no predefined skills, no LLM,
    no framework helpers beyond LogicSkill.  It represents the pure-logic
    Layer-2 agent (Agent 2) in the guideline processing workflow.
    """

    name = "guideline_scorer_skill"
    description = (
        "Scores each numbered guideline by keyword importance and re-ranks them "
        "from highest to lowest priority.  Prepends a confidence summary header."
    )
    category = "Compliance & Policy"
    tags = ["logic", "scoring", "ranking", "guidelines"]
    author = "8th Element AI"
    capabilities = ["scoring", "ranking", "analysis"]

    input_paths: List[str] = ["guideline.formatted_output"]
    output_paths: List[str] = ["guideline.final_document"]

    async def run(self, inputs: dict, context: Context) -> dict:
        formatted: str = inputs.get("formatted_output") or ""

        # Parse numbered lines produced by GuidelineFormatterSkill.
        items = []
        for line in formatted.split("\n"):
            line = line.strip()
            if not line:
                continue
            # Strip the leading "N. " numbering
            dot_idx = line.find(". ")
            text = line[dot_idx + 2:].strip() if dot_idx != -1 else line
            items.append((text, _score_line(text)))

        # Sort by score descending; preserve original order on tie.
        items.sort(key=lambda t: t[1], reverse=True)

        if not items:
            return {"final_document": "(no guidelines extracted)"}

        top_score = items[0][1]
        if top_score >= 10:
            confidence = "HIGH"
        elif top_score >= 5:
            confidence = "MEDIUM"
        else:
            confidence = "LOW"

        ranked_lines = "\n".join(
            f"{i + 1}. [{score}] {text}"
            for i, (text, score) in enumerate(items)
        )
        final = f"CONFIDENCE: {confidence}\n\n{ranked_lines}"
        return {"final_document": final}
