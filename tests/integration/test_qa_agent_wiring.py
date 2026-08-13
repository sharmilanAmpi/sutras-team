"""Confirms each level's QAAgent wires up correctly — scope loading,
model choice, the shared browser_tool/scope modules — without making any
network calls. ChatAnthropic and BrowserTool construction is lazy (no
request is sent until a phase actually runs), and nothing here invokes
plan/execute/findings/self_assess, so this is safe to run with a dummy
API key and no live app.
"""

import pytest

from sutras_team.agents.level_1.qa import DEFAULT_SCOPE_PATH as SCOPE_1
from sutras_team.agents.level_1.qa import QAAgent as QA1
from sutras_team.agents.level_2.qa import DEFAULT_SCOPE_PATH as SCOPE_2
from sutras_team.agents.level_2.qa import MODEL as MODEL_2
from sutras_team.agents.level_2.qa import QAAgent as QA2
from sutras_team.agents.level_3.qa import DEFAULT_SCOPE_PATH as SCOPE_3
from sutras_team.agents.level_3.qa import MODEL as MODEL_3
from sutras_team.agents.level_3.qa import QAAgent as QA3
from sutras_team.agents.scope import load_scenarios

_DUMMY = {
    "base_url": "http://x.invalid",
    "test_email": "a@b.com",
    "test_password": "x",
    "api_key": "dummy-key",
}


@pytest.mark.integration
def test_level_1_uses_haiku_and_its_own_scope_file():
    agent = QA1(**_DUMMY)
    assert agent._model.model == "claude-haiku-4-5-20251001"
    assert SCOPE_1.exists()
    assert len(load_scenarios(SCOPE_1)) > 0


@pytest.mark.integration
def test_level_2_uses_sonnet_and_its_own_scope_file():
    agent = QA2(**_DUMMY)
    assert agent._model.model == MODEL_2
    assert SCOPE_2.exists()
    assert len(load_scenarios(SCOPE_2)) > 0


@pytest.mark.integration
def test_level_3_uses_sonnet_and_its_own_scope_file():
    agent = QA3(**_DUMMY)
    assert agent._model.model == MODEL_3
    assert SCOPE_3.exists()
    assert len(load_scenarios(SCOPE_3)) > 0


@pytest.mark.integration
def test_levels_point_at_different_scope_files():
    assert len({SCOPE_1, SCOPE_2, SCOPE_3}) == 3
