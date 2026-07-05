# ふまぽ バックエンド API

ふまぽ（現場社員の不満 Andon・課題可視化プラットフォーム）のバックエンド API サービスです。FastAPI、PostgreSQL (+ pgvector) を使用し、Pythonのプロジェクト・パッケージ管理ツールである `uv` を採用して構成されています。

## 技術スタック

- **フレームワーク:** FastAPI
- **データベース:** PostgreSQL 16 + pgvector (ベクトル検索拡張。将来のクラスタリング用)
- **パッケージ & プロジェクト管理:** [uv](https://github.com/astral-sh/uv)
- **コンテナ化:** Docker & Docker Compose

---

## 実装済みのコア機能（不満投稿・逆質問フロー）

ユーザーが不満を入力し、AIと対話して情報を深掘りした上で登録するまでのワークフローを提供します。
- **ロケーション取得 API:** QRコードスキャン等に基づき、施設名や対象設備などの詳細を取得します。
- **逆質問（深掘り）生成 API:** 1行の不満テキストから、文脈に応じた質問文と4つの選択肢を動的に生成します。
- **不満投稿（最終登録） API:** 生テキスト、ロケーション情報、逆質問への回答、および生成されたベクトル値をデータベースへ保存します。
- **モック AI 機能:** `MOCK_AI=true`（デフォルト）を設定することで、AWS接続がない環境でも動的にモック質問およびダミーベクトルを高速に生成し、テストやフロントエンド開発を進められます。

---

## API 仕様書 (OpenAPI)

フロントエンドとの連携用の API 仕様書は、OpenAPI 形式で出力されています。
- 仕様書ファイル: `backend/openapi.json` (YAML/JSON形式に対応)

ローカルでAPIサーバーが起動している場合は、以下のドキュメントページにアクセスできます。
- **Swagger UI:** [http://localhost:8000/docs](http://localhost:8000/docs)
- **Redoc:** [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## クイックスタート

### 前提条件

- [Docker](https://www.docker.com/) および Docker Compose がインストールされていること。

### Docker Compose での起動方法

以下のコマンドを実行して、ローカルの開発用コンテナ環境（FastAPI アプリケーションと pgvector 搭載 PostgreSQL データベース）を起動します。

```bash
# イメージのビルドとコンテナのバックグラウンド起動
docker compose up --build -d
```

起動後：
- FastAPI アプリケーション: [http://localhost:8000](http://localhost:8000) でアクセス可能
- PostgreSQL データベース: ポート `5432` で起動

ログの確認方法：
```bash
docker compose logs -f
```

コンテナの停止方法：
```bash
docker compose down
```

---

## 動作確認・検証

### ヘルスチェックエンドポイントの確認

API サーバーとデータベース接続が正常であることを確認するために、ヘルスチェックエンドポイントへリクエストを送信します。

```bash
curl http://localhost:8000/health
```

期待されるレスポンス:
```json
{
  "status": "healthy",
  "database": "connected",
  "mock_mode": true
}
```

### 自動テストの実行

コンテナ内で pytest スイートを実行して、動作が正常であることを確認します。

```bash
docker compose exec api pytest
```

（ローカルホストで `uv` を使用してテストを実行する場合は `uv run pytest` を `backend` ディレクトリで実行します）

---

## プロジェクト構造

```
├── Dockerfile
├── README.md
├── docker-compose.yml
├── pyproject.toml
├── src
│   ├── main.py          (サーバー初期化・CORS・ルート定義)
│   ├── config.py        (設定管理・環境変数)
│   ├── database.py      (DB接続とschema.sqlによる自動初期化)
│   ├── schemas.py       (Pydanticによるリクエスト/レスポンスモデル)
│   ├── schema.sql       (DBテーブル定義・ロケーションシードデータ)
│   ├── routers/
│   │   ├── locations.py (ロケーション詳細取得API)
│   │   └── fuman.py     (逆質問生成・不満最終投稿API)
│   └── services/
│       └── ai.py        (Amazon Bedrock連携 & Mock AI処理)
└── tests
    └── test_main.py     (DBモックを用いた統合テストスイート)
```

---

## 開発ガイドライン

- **コード内のドキュメント言語**:
  ユーザーからの指示に従い、コード内のインラインコメント、Docstring（関数・クラスの説明説明）などは **日本語（Japanese）** で記述します。
- **パッケージの管理**:
  パッケージの追加や変更は `uv` を使用して行います。パッケージを追加した場合は、更新された `pyproject.toml` と `uv.lock` を忘れずに Git コミットに含めてください。
