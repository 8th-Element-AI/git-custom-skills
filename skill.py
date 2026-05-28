from typing import List, Dict, Any
from core.skills.default.llm_skill import LLMSkill
from core.skills.configurations import StringConfiguration, ListConfiguration, NumericConfiguration
from core.context.classes.context import Context


class GuidelineAggregationSkill(LLMSkill):
    """
    Aggregates multiple guidelines or policy fragments into a single coherent summary.
    Accepts a list of raw guideline texts and produces a unified, structured output.
    """

    name = "guideline_aggregation_skill"
    description = (
        "Aggregates multiple guideline or policy documents into one coherent "
        "summary using an LLM. Input: a list of raw guideline texts. "
        "Output: a consolidated, structured guideline."
    )
    category = "Compliance & Policy"
    tags = ["llm", "aggregation", "guidelines", "policy", "compliance"]
    author = "8th Element AI"
    capabilities = ["text_generation", "summarization", "aggregation"]

    # Class-level defaults — overridable per workflow node via default_config.
    input_paths: List[str] = ["guideline.texts", "guideline.context"]
    output_paths: List[str] = ["guideline.aggregated_summary"]

    system_prompt: str = (
        "You are an expert policy analyst. You are given a set of raw guideline "
        "or policy fragments. Your task is to:\n"
        "1. Identify common themes and requirements across all fragments.\n"
        "2. Resolve any contradictions, flagging them clearly.\n"
        "3. Produce a single, well-structured, numbered guideline document.\n"
        "Use plain language. Do not omit any requirement that appears in any fragment."
    )

    configurations = LLMSkill.configurations + [
        StringConfiguration(
            name="aggregation_format",
            description="Output format hint: 'numbered_list', 'prose', or 'structured'",
            default_value="numbered_list",
            required=False,
            min_length=1,
            max_length=50,
        ),
        NumericConfiguration(
            name="max_guidelines",
            description="Maximum number of guideline fragments to accept in one call",
            default_value=20,
            required=False,
            min_value=1,
            max_value=100,
        ),
        ListConfiguration(
            name="focus_areas",
            description="Optional list of focus areas the aggregation should prioritise",
            default_value=None,
            required=False,
            item_type="string",
            min_items=0,
            max_items=10,
        ),
    ]

    async def format_messages(self, payload: dict, context: Context) -> List[Dict]:
        # Pull guideline fragments from payload or context entity.
        texts: Any = payload.get("texts") or payload.get("guideline_texts")
        if texts is None:
            guideline_entity = await context.get_entity("guideline")
            if guideline_entity:
                texts = guideline_entity.get("texts") or guideline_entity.get("fragments")

        if not texts:
            texts = [payload.get("query", "")]

        if isinstance(texts, list):
            fragments_block = "\n\n".join(
                f"--- Fragment {i + 1} ---\n{t}" for i, t in enumerate(texts)
            )
        else:
            fragments_block = str(texts)

        # Optional focus areas from config.
        focus_areas = (self.default_config or {}).get("focus_areas") or []
        focus_note = ""
        if focus_areas:
            focus_note = f"\n\nPrioritise these areas: {', '.join(focus_areas)}."

        agg_format = (self.default_config or {}).get("aggregation_format", "numbered_list")

        user_content = (
            f"Please aggregate the following guideline fragments into a single "
            f"{agg_format} document.{focus_note}\n\n{fragments_block}"
        )

        system_content = self.default_config.get("system_prompt", self.system_prompt)

        return [
            {"role": "system", "content": system_content},
            {"role": "user", "content": user_content},
        ]
