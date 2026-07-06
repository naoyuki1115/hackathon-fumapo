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

def generate_gold_issue(complaints: List[str], location_desc: str) -> Dict:
    """
    複数の類似不満データから、共通課題のタイトル、要約、トヨタ式5Whysなぜなぜ分析、推奨アクションを生成します。
    """
    client = get_bedrock_client()
    
    # 1. モック応答の生成 (Bedrock が使えない、またはモック AI モードの場合)
    if client is None:
        logger.info("モック AI モードで共通課題のラベリングを行います。")
        # 最も多く現れるキーワードに基づいてテーマを推測する簡易ロジック
        text_pool = " ".join(complaints).lower()
        
        if any(kw in text_pool for kw in ["copy", "print", "コピー", "プリンタ", "印刷", "複合機"]):
            title = f"{location_desc}における印刷・コピー複合機の頻繁な動作不良と管理体制の不備"
            summary = "複合機での紙詰まりやトナー切れ、接続エラーにより、印刷業務が中断する不満が多発している。"
            why = {
                "why1": "複合機が頻繁に印刷不可になる（紙詰まり、トナー切れ等）",
                "why2": "利用者が多く、メンテナンス（用紙やトナーの補充、簡易清掃）が追いついていない",
                "why3": "日常の管理ルールが決まっておらず、気付いた人が個別に対処しているのみである",
                "why4": "管理責任部門である総務による定期チェックやメンテナンス頻度が低い",
                "why5": "機器の使用状況や消耗品残量が可視化されておらず、予防的な管理プロセスが欠如している"
            }
            actions = [
                "用紙やトナーの予備保管場所に『補充完了/残りわずか』の連絡用QRコードを設置する",
                "総務部門による機器メンテナンス周期を週1回から週3回に増加する",
                "自動アラート通知機能を持つスマート複合機へのリプレイスを検討する"
            ]
        elif any(kw in text_pool for kw in ["air", "ac", "hvac", "エアコン", "空調", "暑い", "寒い"]):
            title = f"{location_desc}における空調・温度制御の不十分さと調整プロセスの課題"
            summary = "部屋の温度が不適切（暑すぎる、または寒すぎる）、あるいは空調の効きが悪く、業務環境が損なわれている。"
            why = {
                "why1": "室内の温度が設定温度通りにならず、快適な環境が維持できない",
                "why2": "空調設備のフィルターの目詰まりや老朽化で送風能力が低下している",
                "why3": "フィルター清掃や定期点検が長期間実施されていない",
                "why4": "空調管理のガイドラインや点検スケジュールが明確に決まっていない",
                "why5": "各オフィスの環境快適性をモニタリングし、計画的に保全を行うための運用体制が確立されていない"
            }
            actions = [
                "空調機器のフィルター清掃および専門業者による点検を一括手配する",
                "室内に温度・湿度センサーを設置し、ダッシュボード上で環境を可視化する",
                "エリアごとの温度調節ポリシー（夏26度、冬20度など）を策定し周知する"
            ]
        else:
            title = f"{location_desc}における共用設備・業務プロセスの利便性低下"
            summary = "設備の不調や手順の煩雑さにより、現場の業務効率が低下する問題が繰り返し発生している。"
            why = {
                "why1": "対象の共用設備やプロセスの使い勝手が悪く、エラーが発生しやすい",
                "why2": "使用方法のマニュアルが整備されていないか、設備が老朽化している",
                "why3": "利用実態やトラブル頻度が管理者にフィードバックされる仕組みがない",
                "why4": "現場のトラブル報告が散発的で、抜本的な対策投資の優先順位が判断できない",
                "why5": "現場のやりづらさを継続的に収集し、設備の改善や標準化を行う仕組みが社内に存在しない"
            }
            actions = [
                "対象設備・プロセスに関する簡易的な利用手順書を作成し、見やすい場所に掲示する",
                "問題が発生した際にワンタップで報告できる連絡用窓口（Slackチャンネル等）を開設する",
                "老朽化機器の利用状況を調査し、次回予算編成時に機材更新を申請する"
            ]
            
        return {
            "title": title,
            "symptoms_summary": summary,
            "root_cause_analysis": why,
            "suggested_actions": actions
        }

    # 2. Bedrock Claude 3.5 Sonnet による本格生成
    try:
        complaints_list_str = "\n".join(f"- {c}" for c in complaints)
        prompt = f"""You are an expert operations analyzer.
We have a cluster of complaints related to a physical location/equipment.
Location context: {location_desc}

Complaints in this cluster:
{complaints_list_str}

Please analyze these complaints and synthesize a single "Common Issue" (Gold layer).
Generate:
1. A concise, clear title in Japanese for this common issue.
2. A brief summary of the symptoms in Japanese.
3. A Toyota "5 Whys" root cause analysis in Japanese. Step-by-step logic from why1 to why5.
4. Exactly 3 suggested actions to solve this issue systemically in Japanese.

Respond ONLY with a valid JSON object in the following format, with no markdown wrappers (like ```json), no explanations, and no leading/trailing text:
{{
  "title": "Title of the common issue",
  "symptoms_summary": "Summary of symptoms",
  "root_cause_analysis": {{
    "why1": "Why did this happen? (Immediate cause)",
    "why2": "Why? (Step 2)",
    "why3": "Why? (Step 3)",
    "why4": "Why? (Step 4)",
    "why5": "Why? (Root cause)"
  }},
  "suggested_actions": [
    "Suggested action 1",
    "Suggested action 2",
    "Suggested action 3"
  ]
}}"""

        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 1500,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "temperature": 0.3
        })

        logger.info("Bedrock モデル %s を呼び出して共通課題のラベリングを行います", config.BEDROCK_LLM_MODEL_ID)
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
        logger.error("Bedrock を通じた共通課題生成エラー: %s。モックにフォールバックします。", e)
        config.MOCK_AI = True
        return generate_gold_issue(complaints, location_desc)
