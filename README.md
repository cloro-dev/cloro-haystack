# cloro-haystack

[Haystack](https://haystack.deepset.ai) components for
[cloro](https://cloro.com/?utm_source=cloro-haystack&utm_medium=byok).

| Component | cloro endpoint | Output | Credits per run |
|---|---|---|--:|
| `CloroWebSearch` | `POST /v1/monitor/google` or `/bing` | `documents` and `links` from Google or Bing organic results. With `include_ai_overview=True`, the AI Overview is the first Document. | 3, or 5 with the AI Overview |
| `CloroAIAnswer` | `POST /v1/monitor/chatgpt`, `/aimode`, `/gemini`, `/bing/aimode` or `/meta-ai` | `replies` (the answer as Markdown), `documents` and `links` (the cited sources) | ChatGPT 5, Google AI Mode 4, Gemini 4, Bing AI Mode 4, Meta AI 4 |

## Installation

```bash
pip install cloro-haystack
```

Get an API key at [dashboard.cloro.com](https://dashboard.cloro.com/api-keys?utm_source=cloro-haystack&utm_medium=byok).
The free plan includes up to 3,000 credits a month. Set the key as `CLORO_API_KEY`, or pass
`api_key=Secret.from_token(...)`.

## Usage

### CloroWebSearch

```python
from haystack_integrations.components.websearch.cloro import CloroWebSearch

websearch = CloroWebSearch(top_k=5, country="US", include_ai_overview=True)
result = websearch.run(query="What is retrieval-augmented generation?")

for doc in result["documents"]:
    print(doc.meta.get("title"), doc.meta.get("link"))
```

Each organic result is a `Document`. Its `content` is the result snippet and its `meta` has `title`,
`link` and `position`. The AI Overview Document has `meta["source"] == "google_ai_overview"` (or
`"bing_ai_overview"`) and the URLs it cites in `meta["links"]`. Results with an empty link or a Google
redirect link are skipped.

With `include_ads=True`, the ads on the Google or Bing page are the last Documents. The content of an ad
starts with `Ad:`. Its `meta["source"]` is `"google_ad"` or `"bing_ad"`, and its `meta` has `title`, `link`,
`position`, `block_position`, `ad_type`, `price` and `store`, when the ad has them. `links` has no ads.

Parameters:

- `api_key`: defaults to the `CLORO_API_KEY` environment variable.
- `top_k`: maximum number of organic results. Defaults to 10. One request returns one page of
  results (about 10). Set `search_params={"pages": 2}` for more (2 credits for each extra page).
- `country`: ISO 3166-1 alpha-2 country code. Defaults to `"US"`.
- `allowed_domains`: domains to limit the search to, sent as `site:` filters.
- `include_ai_overview`: request the AI Overview. Defaults to `False`.
- `search_params`: other request fields, for example `device`, `location`, `hl` or `pages` for Google, and
  `pages` or `first` for Bing.
- `timeout`: request timeout in seconds. Defaults to 60.
- `engine`: `"google"` (Google Search) or `"bing"` (Bing Search). Defaults to `"google"`.
- `include_ads`: return the ads on the page. Defaults to `False`. The ads cost no extra credits and do not
  count towards `top_k`.

With `engine="bing"`, the component searches Bing. The country sets the Bing market. Bing Search accepts
all countries except CN, KR and RU. It has no `device`, `location` or `hl` fields. Set
`search_params={"pages": 2}` for more results (2 credits for each extra page) or `search_params={"first": 11}`
to start at a later result. Bing shows its AI summary only on the first page. The query can have a maximum of 3,500 characters after URL encoding, and fewer for
non-Latin scripts.

```python
websearch = CloroWebSearch(engine="bing", country="GB", include_ai_overview=True)
```

### CloroAIAnswer

```python
from haystack_integrations.components.websearch.cloro import CloroAIAnswer

ai_answer = CloroAIAnswer(engine="aimode")  # "chatgpt", "aimode", "gemini", "bing_aimode" or "meta_ai"
result = ai_answer.run(query="What is retrieval-augmented generation?")

print(result["replies"][0])
print(result["links"])
```

`replies` has one string: the answer as Markdown. `documents` has one `Document` for each source that
the answer cites, with `title`, `link` and `position` in `meta`. An answer can take 15 to 60 seconds,
so the default `timeout` is 180 seconds.

With `engine="bing_aimode"`, the query can have a maximum of 3,500 characters after URL encoding,
and fewer for non-Latin scripts. To send the query from a US state, set
`search_params={"state": "CA"}` with `country="US"` (2 more credits).

With `engine="meta_ai"`, the query can have a maximum of 10,000 characters. Meta AI accepts all
countries except CN and RU. To send the query from a US state, set `search_params={"state": "CA"}`
with `country="US"` (2 more credits). The Meta AI Markdown has no citation links, so use `documents`
or `links` for the sources. Meta AI gives no answer to some "best X" product prompts. Those requests
raise `CloroError`, and a retry does not help.

### In a pipeline

The output names of `CloroAIAnswer` match `AnswerBuilder`:

```python
from haystack import Pipeline
from haystack.components.builders import AnswerBuilder
from haystack_integrations.components.websearch.cloro import CloroAIAnswer

pipe = Pipeline()
pipe.add_component("ai", CloroAIAnswer(engine="chatgpt"))
pipe.add_component("answer", AnswerBuilder())
pipe.connect("ai.replies", "answer.replies")
pipe.connect("ai.documents", "answer.documents")

query = "Which vector databases support hybrid search?"
result = pipe.run({"ai": {"query": query}, "answer": {"query": query}})
print(result["answer"]["answers"][0].data)
```

`CloroWebSearch` connects like the other Haystack web search components, for example to a
`ChatPromptBuilder` through `documents`, or to a fetcher through `links`.

Both components have `run_async` for `AsyncPipeline`.

### Errors

A cloro error response raises `CloroError` with the cloro error code, for example
`INVALID_API_KEY_FORMAT` (401), `INSUFFICIENT_CREDITS` (403) or `CONCURRENCY_LIMIT_EXCEEDED` (429).
A timeout raises `TimeoutError`.

## Development

```bash
uv sync
uv run pytest
uv run ruff check . && uv run ruff format --check .
uv run mypy src
uv build
```

`uv run pytest` runs the offline tests. They use `httpx.MockTransport` and do not call the cloro API.

The live integration tests in `tests/test_live.py` call the real cloro API and use about 35 credits for each run. They need an API key:

```bash
CLORO_API_KEY=... uv run pytest -m integration
```

CI runs them every Monday and before each release. The key is the repository secret `CLORO_API_KEY`. The [free plan](https://cloro.com/pricing?utm_source=cloro-haystack&utm_medium=byok) is enough to run them.

## License

MIT
