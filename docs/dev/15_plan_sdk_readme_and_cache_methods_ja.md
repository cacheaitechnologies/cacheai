# Issue #15: Python SDKのREADMEと動作の不整合の修正、およびWebAPI v1.1への追従(バージョン1.0.0) - 実装計画

## 概要

Python SDK(`python/`、PyPIの`cacheai`)について、READMEと実際の動作の食い違い、およびWebAPI仕様書v1.1との食い違いを修正する。

- issue番号は**15**。ブランチ名・コミットメッセージには、この番号を使う。
- このissueで、SDKを**バージョン1.0.0**としてリリースする。

## 見つかった問題

| # | 問題 | 対応 |
|---|---|---|
| 1 | READMEに、キャッシュミス時の自動登録(ベースラインモデルの呼び出しと`cache.update()`)の記載が無い | READMEに「How it works」を追加 |
| 2 | `baseline_model_base_url`が、READMEでは「optional」だが、実装は未指定だと`ValidationError`にする。READMEの例のとおりに設定しても動かない | READMEの例・表・環境変数の説明を、必須に修正 |
| 3 | READMEの記載が、v1.1の方針と食い違う。「Drop-in replacement」、「Streaming Support」、`stream=True`の例。v1.1は`stream: true`を400にし、`temperature`・`max_tokens`などは無視される | READMEを修正。「OpenAI APIとの違い」と移行チェックリストを追加 |
| 4 | SDKは、常に`"stream": false`をリクエストに含める | 変更なし。サーバ(v1.1)は、`stream: true`のときだけエラーにする |
| 5 | `cache.get()`が、仕様書から削除した旧エイリアス`GET /cache/{cache_key}`を呼ぶ(稼働中のサーバでは405) | `GET /cache/entry/{cache_key}`に変更 |
| 6 | `cache.update()`が、`prompt`・`cache_options`(匿名登録)を明示的な引数として持たない(`**kwargs`で渡せる) | 引数として明示し、docstringに追記 |
| 7 | READMEの「Examples」が、存在しないファイル(`streaming_example.py`、`error_handling.py`)にリンクしている | 実在するサンプルのリンクに差し替え |
| 8 | `ChatCompletion`に、キャッシュのヒット/ミスの項目が無く、利用者がヒットかミスかを判別できない | `cache_hit`、`cache_key`、`processing_time`、`requires_baseline_model`を追加。ミス時(ベースラインモデルの回答を返すとき)も、WebAPIの応答の値を保持する |
| 9 | SDKに、キャッシュエントリの削除メソッドが無い | `cache.delete(cache_key)`を追加(`DELETE /cache/{cache_key}`。論理削除。削除後、同じ質問は再びキャッシュミスになる) |
| 10 | SDKに、キャッシュの一覧(検索)と、時間指定の一括削除が無い(キャッシュをクリアする、または、削除する対象のキーを調べるために必要) | `cache.search()`(`GET /cache/search`)と、`cache.delete_by_time()`(`POST /cache/delete`)を追加。`delete_by_time()`の`preview_only`の既定値は`False`(サーバの既定と同じ。確認だけしたいときに`True`) |
| 11 | `chat.completions.create()`の`model`が必須で、省略すると`TypeError`になる(`model`を省略可) | `model`を省略可にする |

## 実装内容

### 1. `python/src/cacheai/resources/cache.py`、`python/src/cacheai/client.py`

- `Cache.update()`に、`prompt: Optional[str]`、`cache_options: Optional[Dict[str, Any]]`を追加(ペイロードに含める)。docstringに、新規作成時のみ使われることを追記。
- `Cache.get()`の呼び先を、`/cache/entry/{cache_key}`に変更。
- `Cache.search()`、`Cache.delete_by_time()`を追加。`delete_by_time()`は、`after_timestamp`・`before_timestamp`のどちらも無いとき、サーバに送らずに`ValidationError`にする。
- `Cache.delete(cache_key)`を追加(`DELETE /cache/{cache_key}`)。`Client._delete()`を追加(`_get`・`_update`と同じ形のエラー処理)。ハッシュ値、または検索結果の完全形式のキーで、削除できる。

### 2. `python/README.md`

- Features: 「Drop-in replacement」、「Streaming Support」を削除。「OpenAI-style interface」、「Your own baseline LLM」に変更。
- 「How it works」節を追加(キャッシュミス時の流れ、登録失敗時の動作、ベースラインモデルが必要なこと)。
- Quick Start、環境変数の例に、`baseline_model_base_url`を追加。
- 「Streaming」節を、「非対応(400)」に変更。
- Configuration、API Referenceを修正(`baseline_model`、`baseline_model_base_url`、生成パラメータが無視されること)。
- 「Cache Management」節を追加(`cache.update()`、`cache.get()`、`cache.delete()`、`cache.search()`、`cache.delete_by_time()`)。
- READMEの`create()`のシグネチャを、`model`が省略可に合わせて修正。
- Quick Startに、「同じ質問を2回呼び、`cache_hit`が`False`、`True`と変わる」サンプルを追加。
- 環境変数の表を修正(`CACHEAI_BASELINE_MODEL`の追加、必須の記載)。
- 「Migration from OpenAI」を、「Differences from the OpenAI API」と移行チェックリストに置き換え。
- Examplesのリンクを差し替え。

### 3. `python/src/cacheai/types.py`、`python/src/cacheai/resources/chat.py`

- `create()`の`model`を、`Optional[str] = None`にする(省略可)。
- `ChatCompletion`に、`cache_hit: Optional[bool]`、`cache_key: Optional[str]`、`processing_time: Optional[float]`、`requires_baseline_model: Optional[bool]`を追加(サーバが返さないときは`None`)。
- キャッシュミスのとき、ベースラインモデルの応答に置き換える前に、WebAPIの応答の値を保存し、置き換えた応答に付け直す(`cache_hit=False`、`requires_baseline_model=True`)。
- READMEに、「Hit or miss: the cache fields of the response」の節を追加。

### 4. リリース準備

- バージョンを**1.0.0**にし、`pyproject.toml`と`version.py`を揃える。
- `CHANGELOG.md`を新規に追加する。
- サンプル(`chat_example.py`)のログ設定(DEBUG)を、元に戻す。ヒット/ミスの表示を追加する。

## 影響範囲・注意事項

- `cache.get()`の動作は、サーバ側の対応状況に依存する。
- `cache.update()`は、既存のコードの呼び出し(`chat.completions.create`の自動登録)に影響しない(`prompt`は、これまで`**kwargs`で渡していたものを、明示的な引数に変えた)。
- PyPIの`cacheai`には、リリースするまで反映されない。

## 確認・テスト

- 実施済み(2026-11-29):
  - `pytest` 25件が成功(既存8件、新規17件: `tests/test_cache_fields.py`。ヒット時・ミス時の項目、登録に失敗しても回答を返すこと、項目が無い応答、`cache.get()`のパス、`cache.update()`の本文、`cache.delete()`のパスと、DELETEリクエスト、`cache.search()`の条件と既定値、`cache.delete_by_time()`の範囲・プレビュー・条件なしのエラー、必要なヘッダー(認可、Content-Type、User-Agent)が、すべてのリクエストで送られること、キャッシュ無効時のヘッダー、chatのリクエストの内容、`model`の省略)。
  - 1.0.0のwheelをビルドし、新しい環境に入れて、`__version__`と、パッケージのバージョンが1.0.0であることを確認。
  - 稼働中のWebAPIに対する通し(キャッシュミス→ベースライン→登録→ヒット、`cache_hit`の値、ハッシュ値での`cache.get()`)が成功。
  - 同じく通し(ミス→ヒット→`cache.delete()`(ハッシュ値)→ミスに戻る)が成功。存在しないキーの削除は、`NotFoundError`。
  - 同じく通し(`model`を省略した`create()`で、ミス→ヒット)が成功。
  - 同じく通し(`cache.search()`で、登録したエントリが1件見つかる→`delete_by_time(preview_only=True)`で対象1件、削除されない→`delete_by_time()`(既定)で1件が削除される→ミスに戻る)が成功。範囲は、テスト用エントリの前後3秒だけ。条件なしは`ValidationError`。
- 未実施: 実サーバでの`cache.update()`の単独の確認(通しでは、キャッシュミス時の自動登録として確認済み)。

## 範囲外(別のissue)

- 判定の基準を、`requires_baseline_model`から`cache_hit`に切り替えること(現在は、サーバの`requires_baseline_model`で判断し、`cache_hit`は、利用者向けに出すのみ)。
- PUT(`cache.update()`)のリトライ(#13)。
- `stream=True`の扱い(SDK側でエラーにするか)。

## 未確定事項

- issue番号(GitHub)。
- `stream=True`を、SDK側でエラーにするか。
