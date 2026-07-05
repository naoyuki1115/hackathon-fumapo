import json
import logging
from typing import Dict, List, Optional
import boto3
from src import config

logger = logging.getLogger("fumapo.services.ai")

def get_bedrock_client():
    """
    AWS Bedrock Runtime クライアントを初期化して返します。
    MOCK_AI が有効な場合、または初期化に失敗した場合は None を返します。
    """
    if config.MOCK_AI:
        logger.info("モック AI モードが有効です。Bedrock クライアントは初期化されません。")
        return None
    try:
        session = boto3.Session(
            aws_access_key_id=config.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=config.AWS_SECRET_ACCESS_KEY,
            aws_session_token=config.AWS_SESSION_TOKEN,
            region_name=config.AWS_REGION
        )
        return session.client("bedrock-runtime")
    except Exception as e:
        logger.warning("Bedrock クライアントの初期化に失敗しました: %s。モック AI モードにフォールバックします。", e)
        return None

def generate_clarifying_question(raw_text: str, location_info: Optional[Dict] = None) -> Dict:
    """
    不満テキストと位置情報に基づいて、逆質問と4つの選択肢を生成します。
    Bedrock が利用できない、またはモック AI モードが有効な場合、キーワードに基づいたモック応答を生成します。
    """
    client = get_bedrock_client()
    
    # 1. Bedrock が使用できない場合のモック実装
    if client is None:
        text_lower = raw_text.lower()
        
        # すでに十分な情報が含まれている場合は、逆質問をスキップ
        # 文字数が長い、あるいは詳細を明示するキーワードが含まれている場合を想定
        if len(raw_text) > 40 or any(kw in text_lower for kw in ["詳細", "原因", "解決済", "なぜなら", "影響"]):
            logger.info("不満情報が十分に詳細であるため、逆質問の生成をスキップします。")
            return {
                "question": None,
                "options": []
            }
            
        loc_str = f"（対象設備: {location_info['equipment_name']}）" if location_info else ""
        
        # コピー機・プリンター関連
        if any(kw in text_lower for kw in ["copy", "copier", "print", "printer", "コピー", "プリンタ", "印刷", "複合機"]):
            return {
                "question": f"コピー機・プリンターの不具合について、具体的な状態はどうなっていますか？{loc_str}",
                "options": [
                    "用紙が内部で詰まっている（エラー表示あり）",
                    "トナーやインクが切れている、またはエラーランプが赤点滅している",
                    "主電源が入らない（ボタンを押しても無反応）",
                    "PCから印刷ジョブが送信されない（接続・ネットワークの不具合）"
                ]
            }
        
        # エアコン・空調関連
        if any(kw in text_lower for kw in ["air", "ac", "hvac", "cool", "heat", "temp", "エアコン", "空調", "暑い", "寒い", "冷房", "暖房"]):
            return {
                "question": f"エアコン・空調の不具合について、具体的にどのような状態ですか？{loc_str}",
                "options": [
                    "風は出ているが、設定温度通りに冷暖房が効かない",
                    "まったく風が出ない（電源ランプはつくがファンが回らない）",
                    "エアコン本体から水漏れしている、または異常な音がする",
                    "リモコンが見当たらない、またはリモコンが効かない（エラー表示あり）"
                ]
            }
            
        # 会議室・プロジェクター・モニター関連
        if any(kw in text_lower for kw in ["meeting", "room", "projector", "monitor", "hdmi", "screen", "会議室", "プロジェクター", "モニター"]):
            return {
                "question": f"会議室の備品トラブルについて、具体的に何が発生していますか？{loc_str}",
                "options": [
                    "プロジェクターの電源は入るが、「信号なし」と表示され画面が映らない",
                    "HDMIケーブルを接続しても、PCの画面がモニターにミラーリングされない",
                    "スピーカーから音が出ない、またはマイクに酷い雑音が入る",
                    "室外の予約用タブレット画面がフリーズしている、または予約状況が同期されていない"
                ]
            }
            
        # 一般的な不満用のフォールバック
        return {
            "question": f"不満の解決に向けて、この問題の具体的な発生頻度や業務への影響度はどの程度ですか？{loc_str}",
            "options": [
                "常に発生しており、業務が完全に停止している",
                "1日に何度も発生し、生産性が著しく低下している",
                "時々発生するが、一時的な回避策で対応できている",
                "滅多に発生しないが、根本的な解決を望んでいる"
            ]
        }

    # 2. 本番用の Bedrock Claude 3.5 Sonnet 実装
    try:
        location_desc = "なし"
        if location_info:
            location_desc = (
                f"施設: {location_info.get('facility_name', '')}, "
                f"階数: {location_info.get('floor', '')}, "
                f"エリア: {location_info.get('area_name', '')}, "
                f"対象設備: {location_info.get('equipment_name', '')}"
            )
            
        prompt = f"""You are an expert operations and facility assistant.
A worker has submitted a one-line complaint: "{raw_text}"
Location context: {location_desc}

Please generate one clarifying question and exactly 4 options to narrow down the root cause (following a 5W1H approach).

If the raw complaint already contains enough details, specifies the root cause clearly, or has sufficient information to be registered without further clarification, return an empty question (null) and an empty options list.

Respond ONLY with a valid JSON object in the following format, with no markdown wrappers (like ```json), no explanations, and no leading/trailing text:
{{
  "question": "Clarifying question here (or null if no clarification needed)",
  "options": [
    "Option 1",
    "Option 2",
    "Option 3",
    "Option 4"
  ] (or [] if no options needed)
}}"""

        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1000,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.2
        })

        logger.info("Bedrock モデル %s を呼び出し中", config.BEDROCK_LLM_MODEL_ID)
        response = client.invoke_model(
            modelId=config.BEDROCK_LLM_MODEL_ID,
            body=body
        )
        
        response_body = json.loads(response.get('body').read())
        content_text = response_body['content'][0]['text'].strip()
        
        # 不要なマークダウンのラッパーを除去
        if content_text.startswith("```"):
            lines = content_text.splitlines()
            if lines[0].startswith("```json") or lines[0].startswith("```"):
                content_text = "\n".join(lines[1:-1])
                
        return json.loads(content_text)
    except Exception as e:
        logger.error("Bedrock を通じた逆質問の生成エラー: %s。モック生成器にフォールバックします。", e)
        # エラー発生時はモックにフォールバック
        config.MOCK_AI = True
        return generate_clarifying_question(raw_text, location_info)

def generate_embedding(text: str) -> List[float]:
    """
    テキストの1536次元の埋め込み（Embedding）ベクトルを生成します。
    Bedrock が利用できない、またはモック AI モードが有効な場合、決定論的なモックベクトルを返します。
    """
    client = get_bedrock_client()
    
    # 1. モックベクトルの生成
    if client is None:
        # 文字列ハッシュに基づいて、次元数 1536 の決定論的なモックベクトルを生成
        hash_val = abs(hash(text)) % 1000 / 1000.0
        mock_vector = [0.0] * 1536
        mock_vector[0] = hash_val
        mock_vector[1] = 1.0 - hash_val
        # わずかなバリエーションを追加
        for i in range(2, 20):
            mock_vector[i] = (hash_val * i) % 1.0
        return mock_vector
        
    # 2. 本番用の Bedrock Titan Embeddings G1 実装
    try:
        body = json.dumps({
            "inputText": text
        })
        logger.info("Bedrock 埋め込みモデル %s を呼び出し中", config.BEDROCK_EMBED_MODEL_ID)
        response = client.invoke_model(
            modelId=config.BEDROCK_EMBED_MODEL_ID,
            body=body
        )
        response_body = json.loads(response.get('body').read())
        return response_body['embedding']
    except Exception as e:
        logger.error("Bedrock を通じた埋め込み生成エラー: %s。モックベクトルを返します。", e)
        # エラー発生時はモックベクトルにフォールバック
        hash_val = abs(hash(text)) % 1000 / 1000.0
        mock_vector = [0.0] * 1536
        mock_vector[0] = hash_val
        return mock_vector
