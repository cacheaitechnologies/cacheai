# Issue #15: Fix the inconsistencies between the README and the actual behavior, follow WebAPI v1.1 (version 1.0.0) - Implementation plan

(English version of `15_plan_sdk_readme_and_cache_methods_ja.md`)

## Overview

Fix the inconsistencies between the README and the actual behavior of the Python SDK (`python/`, `cacheai` on PyPI), and between the SDK and the WebAPI specification v1.1.

- The issue number is **15**. Use this number in the branch name and in the commit message.
- This issue releases the SDK as **version 1.0.0**.

## Problems found

| # | Problem | Action |
|---|---|---|
| 1 | The README does not describe the automatic registration on a cache miss (calling the baseline model and `cache.update()`) | Add "How it works" to the README |
| 2 | `baseline_model_base_url` is "optional" in the README, but the implementation raises `ValidationError` if it is not set. The setup shown in the README does not work | Fix the examples, tables and the description of the environment variables: it is required |
| 3 | The README contradicts the v1.1 policy: "Drop-in replacement", "Streaming Support" and the `stream=True` example. v1.1 returns 400 for `stream: true`, and `temperature`, `max_tokens`, etc. are ignored | Fix the README. Add "Differences from the OpenAI API" and a migration checklist |
| 4 | The SDK always sends `"stream": false` | No change. The server (v1.1) returns an error only for `stream: true` |
| 5 | `cache.get()` calls the old alias `GET /cache/{cache_key}`, which was removed from the specification (405 on the running server) | Change it to `GET /cache/entry/{cache_key}` |
| 6 | `cache.update()` has no explicit `prompt` and `cache_options` (anonymous registration) arguments (they can be passed through `**kwargs`) | Make them explicit arguments and update the docstring |
| 7 | "Examples" in the README links to files that do not exist (`streaming_example.py`, `error_handling.py`) | Replace the links with existing examples |
| 8 | `ChatCompletion` has no cache hit/miss fields, so users cannot tell whether an answer is a hit or a miss | Add `cache_hit`, `cache_key`, `processing_time` and `requires_baseline_model`. Keep the values of the WebAPI response also on a cache miss (when the baseline model's answer is returned) |
| 9 | The SDK has no method to delete a cache entry | Add `cache.delete(cache_key)` (`DELETE /cache/{cache_key}`, logical deletion; the same question is a cache miss again after deletion) |
| 10 | The SDK has no way to list (search) cache entries or to delete them by time range (needed to clear the cache or to find the key to delete) | Add `cache.search()` (`GET /cache/search`) and `cache.delete_by_time()` (`POST /cache/delete`). The default of `preview_only` in `delete_by_time()` is `False` (same as the server; use `True` only to check the target) |
| 11 | `model` of `chat.completions.create()` is required and omitting it raises `TypeError` (`model` can be omitted) | Make `model` optional |

## Implementation

### 1. `python/src/cacheai/resources/cache.py`, `python/src/cacheai/client.py`

- Add `prompt: Optional[str]` and `cache_options: Optional[Dict[str, Any]]` to `Cache.update()` (included in the payload). Document in the docstring that they are used only when an entry is created.
- Change the target of `Cache.get()` to `/cache/entry/{cache_key}`.
- Add `Cache.search()` and `Cache.delete_by_time()`. `delete_by_time()` raises `ValidationError` without calling the server if neither `after_timestamp` nor `before_timestamp` is given.
- Add `Cache.delete(cache_key)` (`DELETE /cache/{cache_key}`) and `Client._delete()` (same error handling as `_get` and `_update`). An entry can be deleted by the hash or by the full key returned by the cache search.

### 2. `python/README.md`

- Features: remove "Drop-in replacement" and "Streaming Support"; use "OpenAI-style interface" and "Your own baseline LLM".
- Add the "How it works" section (the flow on a cache miss, the behavior when registration fails, the baseline model is required).
- Add `baseline_model_base_url` to the Quick Start and to the environment variable examples.
- Change the "Streaming" section to "not supported (400)".
- Fix Configuration and API Reference (`baseline_model`, `baseline_model_base_url`, generation parameters are ignored).
- Add the "Cache Management" section (`cache.update()`, `cache.get()`, `cache.delete()`, `cache.search()`, `cache.delete_by_time()`).
- Fix the signature of `create()` in the README so that `model` can be omitted.
- Add an example to the Quick Start that asks the same question twice (`cache_hit` changes from `False` to `True`).
- Fix the table of environment variables (add `CACHEAI_BASELINE_MODEL`, mark the required ones).
- Replace "Migration from OpenAI" with "Differences from the OpenAI API" and a migration checklist.
- Replace the links in Examples.

### 3. `python/src/cacheai/types.py`, `python/src/cacheai/resources/chat.py`

- Make `model` of `create()` `Optional[str] = None` (can be omitted).
- Add `cache_hit: Optional[bool]`, `cache_key: Optional[str]`, `processing_time: Optional[float]` and `requires_baseline_model: Optional[bool]` to `ChatCompletion` (`None` if the server does not return them).
- On a cache miss, save the values of the WebAPI response before it is replaced by the baseline model's response, and attach them to the replaced response (`cache_hit=False`, `requires_baseline_model=True`).
- Add the section "Hit or miss: the cache fields of the response" to the README.

### 4. Release preparation

- Set the version to **1.0.0** and make `pyproject.toml` and `version.py` consistent.
- Add `CHANGELOG.md`.
- Revert the logging setting (DEBUG) of the sample (`chat_example.py`) and add the display of hit/miss.

## Impact and notes

- The behavior of `cache.get()` depends on the support of the server side.
- `cache.update()` does not affect existing calls (the automatic registration in `chat.completions.create`); `prompt`, which was passed through `**kwargs`, is now an explicit argument.
- `cacheai` on PyPI is not updated until the release.

## Checks and tests

- Done (2026-11-29):
  - `pytest`: 25 tests passed (8 existing, 17 new in `tests/test_cache_fields.py`: the fields on a hit and on a miss, the answer is returned even if registration fails, a response without the fields, the path of `cache.get()`, the body of `cache.update()`, the path of `cache.delete()` and the DELETE request, the conditions and defaults of `cache.search()`, and the range, the preview and the error without a time condition of `cache.delete_by_time()`, the required headers (authorization, Content-Type, User-Agent) are sent with every request, the header for a disabled cache, the content of the chat request, and the omission of `model`).
  - Built the wheel of 1.0.0, installed it in a clean environment, and confirmed that `__version__` and the package version are 1.0.0.
  - A run against the running WebAPI succeeded (cache miss → baseline → registration → hit, the value of `cache_hit`, `cache.get()` with the hash).
  - A run of miss → hit → `cache.delete()` (with the hash) → miss again succeeded. Deleting an unknown key raises `NotFoundError`.
  - A run of `create()` without `model` (miss → hit) succeeded.
  - A run of `cache.search()` (the registered entry is found) → `delete_by_time(preview_only=True)` (1 target, nothing is deleted) → `delete_by_time()` with the default (1 entry is deleted) → a cache miss again succeeded. The range was only 3 seconds around the test entry. Without a time condition it raises `ValidationError`.
- Not done: a separate check of `cache.update()` against the real server (it was confirmed as the automatic registration on a cache miss in the run above).

## Out of scope (separate issues)

- Switching the criterion from `requires_baseline_model` to `cache_hit` (currently the SDK judges by the server's `requires_baseline_model` and only exposes `cache_hit` to users).
- Retry of PUT (`cache.update()`) requests (#13).
- Handling of `stream=True` (whether the SDK should raise an error).

## Open items

- The issue number (GitHub).
- Whether the SDK should raise an error for `stream=True`.
