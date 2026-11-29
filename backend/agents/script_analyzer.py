from backend.llm_config import get_llm
from backend.models.script_input import ScriptInput
from backend.models.script_analysis import ScriptAnalysis
from backend.prompts.analyzer_prompt import analyzer_prompt


class ScriptAnalyzerAgent:

    def __init__(self):
        self.llm = get_llm()

        self.structured_llm = self.llm.with_structured_output(
            ScriptAnalysis
        )

        self.chain = analyzer_prompt | self.structured_llm

    def analyze(self, script: ScriptInput) -> ScriptAnalysis:
        """Analyze the original script and return validated results."""

        return self.chain.invoke(script.model_dump())
