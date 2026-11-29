"""Tests for the cache information on chat completions and for the Cache resource."""

from unittest.mock import patch

from cacheai import Client

KEY = "a" * 64


def _completion(content="answer"):
    return {
        "id": "chatcmpl-1",
        "object": "chat.completion",
        "created": 1,
        "model": "m",
        "choices": [{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
    }


def _client():
    return Client(
        api_key="test-key",
        baseline_model_provider="openai",
        baseline_model_api_key="sk-test",
        baseline_model_base_url="https://llm.example/v1",
    )


def test_cache_hit_fields_are_kept():
    client = _client()
    data = dict(_completion("cached"), cache_hit=True, cache_key=KEY, processing_time=0.5,
                requires_baseline_model=None)
    with patch.object(client, "_post", return_value=data):
        r = client.chat.completions.create(model="m", messages=[{"role": "user", "content": "q"}])
    assert r.cache_hit is True
    assert r.cache_key == KEY
    assert r.processing_time == 0.5
    assert r.requires_baseline_model is None
    assert r.choices[0].message.content == "cached"


def test_cache_miss_calls_baseline_registers_and_keeps_fields():
    client = _client()
    miss = {"cache_hit": False, "requires_baseline_model": True, "cache_key": KEY, "processing_time": 0.25}
    with patch.object(client, "_post", return_value=miss), \
            patch("cacheai.utils.baseline_model.call_baseline_model", return_value=_completion("generated")) as base, \
            patch.object(client.cache, "update") as update:
        r = client.chat.completions.create(model="m", messages=[{"role": "user", "content": "q"}])
    assert base.called
    update.assert_called_once()
    assert update.call_args.args[0] == KEY
    assert update.call_args.kwargs["output"] == "generated"
    assert r.cache_hit is False
    assert r.cache_key == KEY
    assert r.processing_time == 0.25
    assert r.requires_baseline_model is True
    assert r.choices[0].message.content == "generated"


def test_cache_miss_still_returns_the_answer_when_registration_fails():
    client = _client()
    miss = {"cache_hit": False, "requires_baseline_model": True, "cache_key": KEY}
    with patch.object(client, "_post", return_value=miss), \
            patch("cacheai.utils.baseline_model.call_baseline_model", return_value=_completion("generated")), \
            patch.object(client.cache, "update", side_effect=RuntimeError("boom")):
        r = client.chat.completions.create(model="m", messages=[{"role": "user", "content": "q"}])
    assert r.choices[0].message.content == "generated"
    assert r.cache_hit is False


def test_response_without_cache_fields_is_accepted():
    client = _client()
    with patch.object(client, "_post", return_value=_completion()):
        r = client.chat.completions.create(model="m", messages=[{"role": "user", "content": "q"}])
    assert r.cache_hit is None
    assert r.cache_key is None


def test_cache_get_uses_the_entry_path():
    client = _client()
    with patch.object(client, "_get", return_value={"cache_key": KEY}) as get:
        client.cache.get(KEY)
    assert get.call_args.args[0] == f"/cache/entry/{KEY}"


def test_cache_update_sends_prompt_and_cache_options():
    client = _client()
    with patch.object(client, "_update", return_value={"cache_key": KEY}) as upd:
        client.cache.update(KEY, output="o", prompt="p", cache_options={"anonymous": False})
    assert upd.call_args.args[0] == f"/cache/{KEY}"
    body = upd.call_args.kwargs["json"]
    assert body["output"] == "o" and body["prompt"] == "p" and body["cache_options"] == {"anonymous": False}


def test_cache_delete_uses_the_delete_path():
    client = _client()
    with patch.object(client, "_delete", return_value={"message": "ok", "cache_key": KEY}) as dele:
        r = client.cache.delete(KEY)
    assert dele.call_args.args[0] == f"/cache/{KEY}"
    assert r["cache_key"] == KEY


def test_client_delete_sends_a_delete_request():
    client = _client()

    class _Resp:
        ok = True
        status_code = 200

        def json(self):
            return {"message": "ok"}

    with patch.object(client._session, "delete", return_value=_Resp()) as dele:
        assert client._delete(f"/cache/{KEY}") == {"message": "ok"}
    assert dele.call_args.args[0] == f"https://api.cacheai.tech/v1/cache/{KEY}"
    assert dele.call_args.kwargs["headers"]["Authorization"] == "Bearer test-key"
