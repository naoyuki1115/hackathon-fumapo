import os

# データベース設定
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/fumapo"
)

# AI サービス設定
MOCK_AI = os.getenv("MOCK_AI", "true").lower() in ("true", "1", "yes")

# AWS Bedrock 認証情報およびオプション
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_SESSION_TOKEN = os.getenv("AWS_SESSION_TOKEN")

# Bedrock のモデル ID
BEDROCK_EMBED_MODEL_ID = os.getenv(
    "BEDROCK_EMBED_MODEL_ID",
    "amazon.titan-embed-g1-text-02"
)
BEDROCK_LLM_MODEL_ID = os.getenv(
    "BEDROCK_LLM_MODEL_ID",
    "anthropic.claude-3-5-sonnet-20240620-v1:0"
)
