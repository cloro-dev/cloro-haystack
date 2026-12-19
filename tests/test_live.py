"""Live integration tests for cloro-haystack.

These tests call the real cloro API and use credits. They run only when
CLORO_API_KEY is set, and only when pytest selects the `integration` marker:

    CLORO_API_KEY=... uv run pytest -m integration

The assertions check the shape of the output, not the content, because the
search results and the AI answers change from run to run.
"""

import asyncio
import os

import pytest
from haystack import Document, Pipeline
from haystack.utils import Secret

from haystack_integrations.components.websearch.cloro import CloroAIAnswer, CloroError, CloroWebSearch

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not os.environ.get("CLORO_API_KEY"), reason="CLORO_API_KEY is not set"),
]

QUERY = "What is retrieval-augmented generation?"


def _check_documents(documents, links):
    assert documents
    assert all(isinstance(doc, Document) for doc in documents)
    assert links
    assert all(link.startswith("http") for link in links)


@pytest.mark.parametrize("engine", ["google", "bing"])
def test_websearch(engine):
    result = CloroWebSearch(engine=engine, top_k=5).run(query=QUERY)
    _check_documents(result["documents"], result["links"])
    assert len(result["documents"]) <= 5
    for doc in result["documents"]:
        assert doc.meta["title"]
        assert doc.meta["link"].startswith("http")


@pytest.mark.parametrize("engine", ["chatgpt", "aimode", "gemini", "bing_aimode", "meta_ai"])
def test_ai_answer(engine):
    result = CloroAIAnswer(engine=engine).run(query=QUERY)
    assert len(result["replies"]) == 1
    assert result["replies"][0].strip()
    # An engine can answer without citing a source, so the lists can be empty.
    assert all(isinstance(doc, Document) for doc in result["documents"])
    assert all(link.startswith("http") for link in result["links"])


def test_websearch_run_async():
    result = asyncio.run(CloroWebSearch(top_k=3).run_async(query=QUERY))
    _check_documents(result["documents"], result["links"])


def test_websearch_in_pipeline():
    pipeline = Pipeline()
    pipeline.add_component("search", CloroWebSearch(top_k=3))
    result = pipeline.run({"search": {"query": QUERY}})
    _check_documents(result["search"]["documents"], result["search"]["links"])


def test_invalid_key_raises():
    search = CloroWebSearch(api_key=Secret.from_token("not-a-valid-key"))
    with pytest.raises(CloroError):
        search.run(query=QUERY)
