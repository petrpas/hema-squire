"""The one place where Anthropic credentials become a pydantic-ai model.

The key alone does not authorise a request: an identity-linked API key is
scoped to a workspace, and the API rejects a call that does not name which one
it acts in. The workspace id therefore rides on every request as a default
header, which the plain `model="anthropic:..."` string form has no room for.
"""

from app.config import settings


def llm_configured() -> bool:
    return bool(settings.anthropic_api_key)


def get_model():
    """The model every LLM call site uses (parse, match, dedup, sheet photos).

    Built anew at each call, with a client of its own, whose connections close
    with their response. A connection belongs to the event loop that opened
    it, and work behind a request runs in a thread with a loop of its own: a
    client shared between them, or one kept open, hands a call a connection
    whose loop is gone, and the call fails as if the network were down."""
    from anthropic import AsyncAnthropic
    from pydantic_ai.models.anthropic import AnthropicModel
    from pydantic_ai.providers.anthropic import AnthropicProvider

    headers = {"connection": "close"}
    if settings.anthropic_workspace_id:
        headers["anthropic-workspace-id"] = settings.anthropic_workspace_id
    client = AsyncAnthropic(api_key=settings.anthropic_api_key, default_headers=headers)
    name = settings.llm_model.removeprefix("anthropic:")
    return AnthropicModel(name, provider=AnthropicProvider(anthropic_client=client))
