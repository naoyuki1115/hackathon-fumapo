# ふまぽ (Fumapo) - 現場社員の不満 Andon・課題可視化プラットフォーム

ふまぽは、現場社員の「1行の不満（症状）」を起点とし、AIとベクトル検索を用いて全社的な共通課題として可視化（Andon化）して解決へ繋げるプラットフォームです。

物理的なロケーション（QRコードなど）と連動して場所ごとの課題集約をサポートし、リーダーによる解決アイデアの提案や立候補、改善までの進捗追跡を行うことができます。

---

## 🚀 クイックスタート (一括起動手順)

ローカル開発環境を最も早く起動する手順です。バックエンド（API + DB）は Docker Compose、フロントエンドは Vite (npm) を使用して起動します。

### 前提条件

- [Docker](https://www.docker.com/) & Docker Compose
- [Node.js](https://nodejs.org/) (v18以上推奨)

### 1. バックエンドの起動

リポジトリルートで以下のコマンドを実行し、PostgreSQL データベースおよび FastAPI API サーバーを起動します。

```bash
# データベースとAPIサーバーをコンテナ起動
docker compose up --build -d
```

- **APIサーバー**: [http://localhost:8000](http://localhost:8000) (Swagger UI: `/docs`)
- **データベース**: localhost:5432 (PostgreSQL 16 + pgvector)

### 2. フロントエンドの起動

別ターミナルを開き、`frontend` ディレクトリでパッケージのインストールと開発サーバーの起動を行います。

```bash
cd frontend
npm install
npm run dev
```

- **フロントエンド画面**: [http://localhost:3000](http://localhost:3000)
  - Vite のプロキシ設定により、フロントエンドからの `/api/*` リクエストは自動的に `http://localhost:8000` (バックエンドAPI) に転送されます。

---

## 🛠️ 技術スタック

| レイヤー | 技術 / ツール | 役割 |
| :--- | :--- | :--- |
| **フロントエンド** | React 19 + TypeScript + Vite | シングルページアプリケーション (SPA) 構築、UI/UX |
| **バックエンド** | FastAPI | REST API 構築、AI連携 (Amazon Bedrock / Mock)、バックグラウンド処理 |
| **パッケージ管理** | uv (バックエンド) / npm (フロントエンド) | 依存関係管理と高速なパッケージ実行 |
| **データベース** | PostgreSQL 16 + pgvector | 投稿データ、共通課題、解決アイデア、ロケーションの保存およびベクトル類似度計算 |
| **コンテナ化** | Docker, Docker Compose | 開発データベース・APIサーバーのコンテナ化・オーケストレーション |

---

## 📂 プロジェクトのディレクトリ構成

```text
.
├── .agents/             # エージェント用プロジェクトルール・設定
├── backend/             # バックエンドサービス (FastAPI)
│   ├── src/             # アプリケーションソースコード
│   ├── tests/           # pytestによるテストスイート
│   ├── pyproject.toml   # uv パッケージ管理設定
│   └── Dockerfile       # バックエンドAPIコンテナ定義
├── frontend/            # フロントエンドサービス (React + Vite)
│   ├── src/             # UIコンポーネント・画面ロジック
│   ├── package.json     # Node.js 依存関係設定
│   └── vite.config.ts   # Vite設定およびプロキシ定義
├── decisions/           # ADR (アーキテクチャ意思決定履歴)
├── docker-compose.yml   # 開発用 DB (PostgreSQL+pgvector) & API サービスのオーケストレーション
└── README.md            # プロジェクト全体の概要 (本ファイル)
```

---

## 📄 各コンポーネントの詳細ドキュメント

詳細な環境構築、設定、仕様についてはそれぞれの README を参照してください。

- **[バックエンド環境構築・開発ガイド](file:///Users/naoyuki-saka/Library/CloudStorage/GoogleDrive-bluemountain1115@gmail.com/マイドライフブ/ai-workspace/hackathon-fumapo/backend/README.md)**
- **[フロントエンド環境構築・開発ガイド](file:///Users/naoyuki-saka/Library/CloudStorage/GoogleDrive-bluemountain1115@gmail.com/マイドライフブ/ai-workspace/hackathon-fumapo/frontend/README.md)**
