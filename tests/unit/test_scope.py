import pytest

from sutras_team.agents.scope import format_scenarios, load_scenarios


@pytest.mark.unit
def test_load_scenarios_missing_file_returns_empty(tmp_path):
    missing = tmp_path / "does_not_exist.yaml"
    assert load_scenarios(missing) == []


@pytest.mark.unit
def test_load_scenarios_empty_file_returns_empty(tmp_path):
    scope_file = tmp_path / "qa_scope.yaml"
    scope_file.write_text("")
    assert load_scenarios(scope_file) == []


@pytest.mark.unit
def test_load_scenarios_reads_scenarios_in_order(tmp_path):
    scope_file = tmp_path / "qa_scope.yaml"
    scope_file.write_text(
        "scenarios:\n"
        "  - id: signin\n"
        "    description: Sign in with the test account.\n"
        "  - id: search\n"
        "    description: Search for something.\n"
    )
    scenarios = load_scenarios(scope_file)
    assert [s["id"] for s in scenarios] == ["signin", "search"]


@pytest.mark.unit
def test_format_scenarios_empty_gives_fallback():
    assert format_scenarios([]) == "(none configured — use your own judgment on scope)"


@pytest.mark.unit
def test_format_scenarios_formats_each_as_a_bullet():
    scenarios = [
        {"id": "signin", "description": "Sign in."},
        {"id": "search", "description": "Search."},
    ]
    assert format_scenarios(scenarios) == "- signin: Sign in.\n- search: Search."
