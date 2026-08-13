"""Role's abstract contract is only useful if Python actually enforces
it. Before level_2/level_3 were implemented, both sat as `class
QAAgent(Role): pass` — a stub that looked like a working role but would
raise TypeError the moment anything tried to instantiate it. These tests
guard against that shape reappearing unnoticed.
"""

import pytest

from sutras_team.agents.role import Role


@pytest.mark.unit
def test_role_cannot_be_instantiated_directly():
    with pytest.raises(TypeError):
        Role()


@pytest.mark.unit
def test_incomplete_subclass_cannot_be_instantiated():
    class Incomplete(Role):
        pass

    with pytest.raises(TypeError):
        Incomplete()


@pytest.mark.unit
def test_complete_subclass_can_be_instantiated():
    class Complete(Role):
        def plan(self):
            return {}

        def execute(self, plan):
            return {}

        def findings(self, execution):
            return []

        def self_assess(self, findings):
            return {}

    Complete()
