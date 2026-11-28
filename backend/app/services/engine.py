"""Process-wide singletons: inference backend, knowledge base, optional LLM. One lock because inference is not thread-safe-cheap."""
import os, threading
from ..config import get_settings
from ..ml.backends import load_backend
from ..ml.kb import KB
from ..ml.llm import OpenAICompat

LOCK = threading.RLock()
_state: dict = {}


def init(force=False):
    if _state and not force:
        return _state
    s = get_settings()
    os.environ.setdefault("FOLDS_TO_USE", s.folds_to_use)
    _state.update(engine=load_backend(s.artifacts), kb=KB(s.kb_dir),
                  llm=OpenAICompat(s.llm_api_key, s.llm_base_url, s.llm_model) if s.llm_api_key and s.llm_base_url and s.llm_model else None)
    return _state


def engine():
    return init()["engine"]


def kb():
    return init()["kb"]


def llm():
    return init()["llm"]
