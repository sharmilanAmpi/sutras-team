import pytest
from langchain_core.messages import AIMessage, HumanMessage

from sutras_team.agents.usage import PRICE_PER_TOKEN, Usage


@pytest.mark.unit
def test_add_ignores_message_without_usage_metadata():
    usage = Usage()
    usage.add(AIMessage(content="hi"))
    assert usage.requests == 0
    assert usage.prompt_tokens == 0


@pytest.mark.unit
def test_add_ignores_none():
    usage = Usage()
    usage.add(None)
    assert usage.requests == 0


@pytest.mark.unit
def test_add_accumulates_tokens_and_requests_across_calls():
    usage = Usage()
    message = AIMessage(
        content="hi",
        usage_metadata={"input_tokens": 100, "output_tokens": 50, "total_tokens": 150},
    )
    usage.add(message)
    usage.add(message)
    assert usage.requests == 2
    assert usage.prompt_tokens == 200
    assert usage.completion_tokens == 100


@pytest.mark.unit
def test_add_all_only_counts_ai_messages():
    usage = Usage()
    ai = AIMessage(
        content="hi", usage_metadata={"input_tokens": 10, "output_tokens": 5, "total_tokens": 15}
    )
    usage.add_all([HumanMessage(content="hey"), ai])
    assert usage.requests == 1
    assert usage.prompt_tokens == 10


@pytest.mark.unit
def test_as_dict_computes_cost_with_default_haiku_price():
    usage = Usage(prompt_tokens=1_000_000, completion_tokens=1_000_000)
    result = usage.as_dict()
    assert result["total_tokens"] == 2_000_000
    assert result["cost_usd"] == pytest.approx(1.0 + 5.0)


@pytest.mark.unit
def test_as_dict_uses_custom_price_per_token():
    sonnet_price = dict(PRICE_PER_TOKEN["claude-sonnet-4-5-20250929"])
    usage = Usage(
        prompt_tokens=1_000_000, completion_tokens=1_000_000, price_per_token=sonnet_price
    )
    result = usage.as_dict()
    assert result["cost_usd"] == pytest.approx(3.0 + 15.0)
