# Changelog

## [1.0.0] - 2026-11-29

### Added
- `ChatCompletion` now has the cache fields returned by the server: `cache_hit`, `cache_key`, `processing_time` and `requires_baseline_model`. On a cache miss, the values of the Cache AI response are kept in the response that carries your baseline LLM's answer (`cache_hit` is `False`).
- `cache.update()` accepts `prompt` and `cache_options` as explicit arguments.
- `model` of `chat.completions.create()` can be omitted.
- `cache.delete()` deletes a cache entry (`DELETE /cache/{cache_key}`, logical deletion): the same question is a cache miss again.
- `cache.search()` searches your cache entries (`GET /cache/search`), and `cache.delete_by_time()` deletes your entries registered in a time range (`POST /cache/delete`; `preview_only=True` only returns the target).
- README: "How it works", the cache fields, an example that asks the same question twice (miss, then hit), the differences from the OpenAI API with a migration checklist, and the Cache Management section.

### Changed
- Fixed the URL in the docstring example of `Client` (`https://api.cacheai.tech/v1`).
- `cache.get()` calls `GET /cache/entry/{cache_key}` (the old path `GET /cache/{cache_key}` was removed from the API specification).
- README: `baseline_model_base_url` is documented as required; the SDK is described as "almost a drop-in replacement" for the OpenAI SDK, with the differences listed, and streaming is no longer claimed (`stream` is not supported).
- `cacheai.__version__` now matches the package version.

### Notes
- Streaming (`stream=True`) is not supported.
- Cache AI does not generate an answer on a cache miss: configure your baseline LLM (`baseline_model_provider`, `baseline_model_api_key`, `baseline_model_base_url`).
