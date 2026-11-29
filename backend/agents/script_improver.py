import json

from backend.llm_config import get_llm
from backend.models.script_input import ScriptInput
from backend.models.script_analysis import ScriptAnalysis
from backend.models.script_improvement import ScriptImprovement
from backend.prompts.improver_prompt import improver_prompt
from backend.factual_review import filter_analysis


class ScriptImproverAgent:

    def __init__(self):
        self.llm = get_llm()

        self.structured_llm = self.llm.with_structured_output(
            ScriptImprovement
        )

        self.chain = improver_prompt | self.structured_llm

    def improve(
        self,
        script: ScriptInput,
        analysis: ScriptAnalysis
    ) -> ScriptImprovement:
        """Improve the original script using validated analysis."""

        input_data = script.model_dump()

        feedback, _ = filter_analysis(script, analysis)
        input_data["analysis"] = json.dumps(feedback, ensure_ascii=False)

        result = self.chain.invoke(input_data)

        return result
