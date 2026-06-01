from typing import List

from core.skills.logic_skill import LogicSkill
from core.context.classes.context import Context


class GuidelineFormatterSkill(LogicSkill):
    """
    Applies structural numbering and whitespace normalisation to a block of
    LLM-extracted guideline text.  Each sentence or bullet item becomes a
    numbered line; leading dashes / bullets are stripped.

    This is intentionally LLM-free — it demonstrates pure custom logic running
    alongside a predefined llm_skill node inside the same Layer-2 agent.
    """

    name = "guideline_formatter_skill"
    description = (
        "Formats LLM-extracted guideline text into a clean, numbered list. "
        "Strips bullets/dashes, normalises whitespace, and produces a consistent "
        "structure suitable for downstream scoring or display."
    )
    category = "Compliance & Policy"
    tags = ["logic", "formatting", "guidelines", "policy"]
    author = "8th Element AI"
    capabilities = ["text_formatting", "normalisation"]

    input_paths: List[str] = ["guideline.aggregated_summary"]
    output_paths: List[str] = ["guideline.formatted_output"]

    async def run(self, inputs: dict, context: Context) -> dict:
        raw: str = inputs.get("aggregated_summary") or ""

        lines = []
        for chunk in raw.replace("\r\n", "\n").split("\n"):
            chunk = chunk.strip()
            if not chunk:
                continue
            # Strip common leading bullet / dash markers
            for prefix in ("- ", "• ", "* ", "– ", "— "):
                if chunk.startswith(prefix):
                    chunk = chunk[len(prefix):].strip()
                    break
            # Split run-on sentences separated by ". " into individual lines
            sentences = [s.strip() for s in chunk.split(". ") if s.strip()]
            lines.extend(sentences)

        numbered = "\n".join(f"{i + 1}. {line}" for i, line in enumerate(lines))
        return {"formatted_output": numbered}
