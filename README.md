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
- **情報十分時の逆質問スキップ:** 投稿された不満テキストがすでに十分に詳細である場合（長文や詳細キーワード含む場合）、逆質問の生成を自動的にスキップし、1タップで直接投稿（同時投稿）へ移行できます。
- **モック AI 機能:** `MOCK_AI=true`（デフォルト）を設定することで、AWS接続がない環境でも動的にモック質問およびダミーベクトルを高速に生成し、テストやフロントエンド開発を進められます。

### API 連携シーケンス

以下は不満投稿から保存までのフロントエンド（FE）とバックエンド（BE）の通信シーケンスです。
`GET /api/locations/{location_id}` は、ユーザーが現場のQRコードをスキャンした際に、フォームに施設や設備名（例: 本社4Fのコピー機A）を自動入力（プレフィル）するために一番初めに呼び出されます。

```mermaid
sequenceDiagram
    autonumber
    actor User as 現場社員
    participant FE as フロントエンド (Next.js)
    participant BE as バックエンド (FastAPI)
    participant DB as データベース (PostgreSQL)

    %% 1. ロケーション事前取得
    Note over User, FE: 【ロケーション取得】
    User->>FE: QRコードをスキャン (例: ?location_id=LOC-001)
    FE->>BE: GET /api/locations/LOC-001
    BE->>DB: ロケーション情報の検索
    DB-->>BE: 施設名・設備名等の情報
    BE-->>FE: ロケーション詳細データを返却
    FE-->>User: フォームに設備名 (例: 「メイン複合機」) を自動入力して表示

    %% 2. 逆質問生成
    Note over User, FE: 【逆質問の生成】
    User->>FE: 1行の不満を入力 (例: 「印刷ができない」)
    FE->>BE: POST /api/fuman/questions (raw_text, location_id)
    Note over BE: AIがロケーション文脈を考慮して<br/>逆質問と4つの選択肢を生成
    BE-->>FE: 質問文 & 4つの選択肢を返却
    FE-->>User: 選択式のダイアログを表示

    %% 3. 不満の最終投稿
    Note over User, FE: 【最終投稿と保存】
    User->>FE: 選択肢を回答して送信
    FE->>BE: POST /api/fuman/submit (raw_text, location_id, question, selected_option)
    Note over BE: テキストのベクトル埋め込み生成
    BE->>DB: 生データ・症状回答・ベクトルを保存
    DB-->>BE: 保存成功
    BE-->>FE: 登録完了レスポンス (submission_id)
    FE-->>User: 投稿完了画面 (マイページ/追跡) を表示
```

※ **逆質問のスキップ（直接投稿）について:**
不満テキストがすでに十分な情報を含んでいる場合（例: 「エアコンの水漏れが激しく、床に水が溜まっている」など）、`/api/fuman/questions` は `question: null, options: []` を返します。フロントエンドはこの場合、選択肢ダイアログの表示をスキップし、そのまま `POST /api/fuman/submit` に対して `question` と `selected_option` を省略（または null）して直接投稿（同時投稿）することができます。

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

## プロジェクト構造と設計思想

本バックエンドは、ハッカソンにおける**「価値検証のスピード」**と、将来的な**「本番スケールアウト（プロダクション化）の容易さ」**を両立することを重視して設計されています。

### 1. ディレクトリレイアウトの考え方
ドメインおよび責務ごとにファイルを疎結合に配置することで、複数人での開発競合を防ぎ、テストが容易な構成を採用しています。

- **`/src` (アプリケーションルート)**:
  - `main.py`: アプリケーションの動作定義・CORS設定・共通のライフサイクルを記述する最小限のエントリポイント。
  - `config.py`: 環境変数による設定の一元化（AWS認証情報、DB接続子、モックAI切り替え）。
  - `database.py`: データベースとの直接接続（psycopgプール）の制御と、起動時の自動スキーマ同期。
  - `schemas.py`: Pydantic V2による型定義・バリデーション定義。リクエスト・レスポンスモデルを一箇所にまとめることで、型定義の乖離を防ぎ、フロントエンド用の OpenAPI スキーマを簡潔に生成できます。
  - `schema.sql`: データベーススキーマ（DDL）およびマスターデータシード用SQL。これが「データベース構造の単一の真実（SSOT）」として機能します。
- **`/src/routers` (ルーティング層)**:
  - FastAPI の `APIRouter` を用い、API エンドポイントをドメイン（`locations` / `fuman`）ごとに分割し、ルートの増大に備えています。
- **`/src/services` (ドメインビジネスロジック層)**:
  - FastAPI や DB アクセスから独立した純粋なロジックを記述します。`ai.py` は Amazon Bedrock 接続と Mock AI フォールバックの両方をカプセル化し、API の境界線を綺麗に保ちます。

### 2. 軽量データアクセス設計
ハッカソンMVPという性質上、マイグレーション管理（Alembic等）や重厚なORM（SQLAlchemy等）のセットアップを排除し、接続プール（`psycopg`）を用いた直接クエリモデルを選択しました。これにより以下のメリットがあります。
- DDLの変更は `schema.sql` を編集して Docker Compose を再起動するだけで即座にデータベースに自動適用されます。
- `pgvector` などの特殊データ型やコサイン類似度クエリの実装がSQLとして直接記述しやすくなります。

### 3. モックファーストと疎結合
Bedrock との通信にエラーが発生した場合や、AWS 認証情報がない環境（ローカル開発時）でも、即座にキーワードルールによる質問生成およびダミーベクトル生成機能（`MOCK_AI=true`）へ自動フォールバックするため、インフラ環境の構築有無が開発スピードを阻害しません。

```
├── Dockerfile          (マルチステージビルドによる軽量ランタイムコンテナ化)
├── README.md
├── docker-compose.yml  (APIとPostgres+pgvectorを1コマンドで起動可能にする定義)
├── pyproject.toml      (uv ツールに対応した依存関係定義)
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
    └── test_main.py     (DB・ロケーションをモック化したpytest統合テスト)
```

---

## 開発ガイドライン

- **コード内のドキュメント言語**:
  ユーザーからの指示に従い、コード内のインラインコメント、Docstring（関数・クラスの説明説明）などは **日本語（Japanese）** で記述します。
- **パッケージの管理**:
  パッケージの追加や変更は `uv` を使用して行います。パッケージを追加した場合は、更新された `pyproject.toml` と `uv.lock` を忘れずに Git コミットに含めてください。
