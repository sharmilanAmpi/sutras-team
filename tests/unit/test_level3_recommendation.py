import pytest

from sutras_team.agents.level_3.runner import _recommendation


@pytest.mark.unit
def test_recommendation_go_when_no_findings():
    assert _recommendation([]) == "go"


@pytest.mark.unit
def test_recommendation_go_when_no_finding_is_critical():
    findings = [{"severity": "low"}, {"severity": "medium"}, {"severity": "high"}]
    assert _recommendation(findings) == "go"


@pytest.mark.unit
def test_recommendation_no_go_when_any_finding_is_critical():
    findings = [{"severity": "low"}, {"severity": "critical"}]
    assert _recommendation(findings) == "no-go"
