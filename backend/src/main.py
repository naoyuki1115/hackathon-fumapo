import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import psycopg

from src import config
from src.database import init_db, get_db_connection
from src.routers import fuman, locations, dashboard

# アプリケーション全体のロガーを設定
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("fumapo.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPIのライフサイクルイベント。起動時および終了時の処理を管理します。
    起動時にデータベーススキーマを初期化します。
    """
    logger.info("Fumapo API サービスを起動中...")
    try:
        init_db()
    except Exception as e:
        logger.critical("データベーススキーマの初期化中に致命的なエラーが発生しました: %s", e)
    
    yield
    
    logger.info("Fumapo API サービスを停止中...")

app = FastAPI(
    title="Fumapo API",
    version="0.2.0",
    description="ふまぽバックエンド API - 不満投稿・逆質問フロー",
    lifespan=lifespan
)

# フロントエンド開発時のローカル連携をスムーズにするためCORSを有効化
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # ハッカソン開発用としてすべてのオリジンを許可
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# エンドポイントルーターの登録
app.include_router(locations.router)
app.include_router(fuman.router)
app.include_router(dashboard.router)

@app.get("/")
def read_root():
    """
    サービスの稼働状態とモックモードの設定状況を確認するためのウェルカムエンドポイント。
    """
    return {
        "message": "Welcome to Fumapo API",
        "mock_mode": config.MOCK_AI
    }

@app.get("/health")
def health_check():
    """
    データベースへの接続確認を含む簡易的なヘルスチェックを実行します。
    """
    try:
        with get_db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1;")
                cur.fetchone()
        return {
            "status": "healthy",
            "database": "connected",
            "mock_mode": config.MOCK_AI
        }
    except Exception as e:
        logger.error("ヘルスチェック失敗: %s", e)
        raise HTTPException(
            status_code=500,
            detail=f"データベース接続エラー: {e}"
        ) from e
