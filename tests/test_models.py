from pydantic import ValidationError

from backend.models.script_input import ScriptInput
from backend.models.script_analysis import ScriptAnalysis
from backend.models.script_improvement import ScriptImprovement


# Test 1: Valid user input
script = ScriptInput(
    original_script="Today I will show you three tips to improve your videos.",
    target_audience="Content creators",
    tone="Friendly",
    video_length=60,
    platform="TikTok"
)

print("TEST 1 - Valid Script Input")
print(script.model_dump_json(indent=2))


# Test 2: Valid script analysis
analysis = ScriptAnalysis(
    hook=2,
    clarity=4,
    engagement=3,
    tone=4,
    originality=3,
    strengths=["Clear message"],
    weaknesses=["Weak opening hook"],
    suggestions=["Start with an engaging question"]
)

print("\nTEST 2 - Valid Script Analysis")
print(analysis.model_dump_json(indent=2))
print("Average score:", analysis.average_score())


# Test 3: Invalid score
print("\nTEST 3 - Invalid Score")

try:
    ScriptAnalysis(
        hook=8,
        clarity=4,
        engagement=3,
        tone=4,
        originality=3,
        strengths=["Clear message"],
        weaknesses=["Weak hook"],
        suggestions=["Improve the opening"]
    )

except ValidationError as e:
    print("Validation error detected:")
    print(e)


# Test 4: Invalid number of hooks
print("\nTEST 4 - Invalid Number of Hooks")

try:
    ScriptImprovement(
        hook_options=["Hook 1", "Hook 2"],
        improved_script="This is the improved script.",
        changes_made=["Improved the opening"],
        explanation="The new opening is more engaging."
    )

except ValidationError as e:
    print("Validation error detected:")
    print(e)