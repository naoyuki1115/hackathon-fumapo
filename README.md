# ふまぽ バックエンド API

ふまぽ（現場社員の不満 Andon・課題可視化プラットフォーム）のバックエンド API サービスです。FastAPI、PostgreSQL (+ pgvector) を使用し、Pythonのプロジェクト・パッケージ管理ツールである `uv` を採用して構成されています。

## 技術スタック

- **フレームワーク:** FastAPI
- **データベース:** PostgreSQL 16 + pgvector (ベクトル検索拡張)
- **パッケージ & プロジェクト管理:** [uv](https://github.com/astral-sh/uv)
- **コンテナ化:** Docker & Docker Compose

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
{"status":"healthy","database":"connected"}
```

### 自動テストの実行

コンテナ内で pytest スイートを実行して、動作が正常であることを確認します。

```bash
docker compose exec api pytest
```

---

## プロジェクト構造

```
├── Dockerfile
├── README.md
├── docker-compose.yml
├── pyproject.toml
├── src
│   └── main.py
└── tests
    └── test_main.py
```

---

## 開発ガイドライン

- **コード内のドキュメント言語**:
  コード内のインラインコメント、Docstring、および JSDoc 等は原則として **英語（English）** で記述してください。
- **パッケージの管理**:
  パッケージの追加や変更は `uv` を使用して行います。パッケージを追加した場合は、更新された `pyproject.toml` と `uv.lock` を忘れずに Git コミットに含めてください。
