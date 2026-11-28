"""LLM access through any OpenAI-compatible chat API (Groq, OpenRouter, OpenAI, a local server, ...).
Set LLM_API_KEY, LLM_BASE_URL and LLM_MODEL. Without a key the app falls back to a template report."""
import os
from dataclasses import dataclass, field


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: str          # JSON string


@dataclass
class Msg:
    content: str | None = None
    tool_calls: list = field(default_factory=list)


class OpenAICompat:
    def __init__(self, api_key, base_url, model):
        from openai import OpenAI
        self.client, self.model = OpenAI(api_key=api_key, base_url=base_url), model

    def chat(self, messages, tools):
        r = self.client.chat.completions.create(model=self.model, messages=messages, tools=tools, temperature=0.2, max_tokens=900)
        m = r.choices[0].message
        return Msg(content=m.content, tool_calls=[ToolCall(t.id, t.function.name, t.function.arguments) for t in (m.tool_calls or [])])


def llm_from_env():
    key, url, model = os.getenv("LLM_API_KEY"), os.getenv("LLM_BASE_URL"), os.getenv("LLM_MODEL")
    return OpenAICompat(key, url, model) if key and url and model else None
