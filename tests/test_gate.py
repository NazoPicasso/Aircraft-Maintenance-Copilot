from mropilot.guardrails.gate import decide


def test_proceeds_when_supported_and_covered():
    d = decide({"hydraulic", "leak"}, "check hydraulic line for leak", 2, 2, [])
    assert d.action == "proceed"


def test_abstains_when_any_step_unsupported():
    d = decide({"hydraulic", "leak"}, "check hydraulic line for leak", 1, 2, [])
    assert d.action == "abstain"


def test_abstains_when_critical_field_missing():
    d = decide({"hydraulic"}, "hydraulic", 1, 1, ["component"])
    assert d.action == "abstain"


def test_abstains_on_empty_plan():
    d = decide({"hydraulic"}, "hydraulic", 0, 0, [])
    assert d.action == "abstain"
