import logging
import os
import psycopg
from src import config

logger = logging.getLogger("fumapo.database")

def get_db_connection():
    """
    PostgreSQLデータベースへの新しい接続を確立して返します。
    """
    return psycopg.connect(config.DATABASE_URL)

def init_db():
    """
    schema.sqlを実行してデータベースを初期化します。
    """
    schema_path = os.path.join(os.path.dirname(__file__), "schema.sql")
    if not os.path.exists(schema_path):
        logger.warning("schema.sql が %s に見つかりません。データベースの初期化をスキップします。", schema_path)
        return

    logger.info("データベーススキーマを %s から初期化中", schema_path)
    try:
        with open(schema_path, encoding="utf-8") as f:
            schema_sql = f.read()

        with get_db_connection() as conn:
            with conn.cursor() as cur:
                # 最初に vector 拡張を有効化します（スーパーユーザー権限または適切なDB設定が必要です）
                # vector 拡張が存在しない、または権限がない場合に備えて例外処理で囲みます
                try:
                    cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
                    conn.commit()
                except Exception as e:
                    logger.warning("vector 拡張を作成できませんでした: %s。pgvector機能なしで処理を続行します。", e)
                    conn.rollback()

                cur.execute(schema_sql)
                conn.commit()
        logger.info("データベースの初期化が正常に完了しました。")
    except Exception as e:
        logger.error("データベースの初期化に失敗しました: %s", e)
        raise e
