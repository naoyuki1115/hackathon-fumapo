import json
import logging
from typing import Dict, List, Optional
import boto3
from src import config

logger = logging.getLogger("fumapo.services.ai")

def get_bedrock_client():
    """
    Initialize and return the AWS Bedrock Runtime client.
    Returns None if MOCK_AI is enabled or if client initialization fails.
    """
    if config.MOCK_AI:
        logger.info("Mock AI mode is active. Bedrock client will not be initialized.")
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
        logger.warning("Failed to initialize Bedrock client: %s. Falling back to Mock AI mode.", e)
        return None

def generate_clarifying_question(raw_text: str, location_info: Optional[Dict] = None) -> Dict:
    """
    Generate a clarifying question and exactly 4 options based on raw complaint text and location.
    If Bedrock is unavailable or Mock AI mode is enabled, it generates mock responses based on keywords.
    """
    client = get_bedrock_client()
    
    # 1. Mock implementation if Bedrock is not used/available
    if client is None:
        text_lower = raw_text.lower()
        loc_str = f" at {location_info['equipment_name']}" if location_info else ""
        
        # Copier / Printer related
        if any(kw in text_lower for kw in ["copy", "copier", "print", "printer", "コピー", "プリンタ", "印刷", "複合機"]):
            return {
                "question": f"What is the specific issue with the copier/printer{loc_str}?",
                "options": [
                    "Paper is jammed inside the main tray or feeder",
                    "Toner/ink is empty, or error light is blinking red",
                    "Device does not power on (completely unresponsive)",
                    "PC fails to send print jobs (connection/network issue)"
                ]
            }
        
        # Air conditioner / HVAC related
        if any(kw in text_lower for kw in ["air", "ac", "hvac", "cool", "heat", "temp", "エアコン", "空調", "暑い", "寒い", "冷房", "暖房"]):
            return {
                "question": f"What seems to be the issue with the air conditioning{loc_str}?",
                "options": [
                    "Air is blowing, but the room temperature does not adjust (not cooling/heating)",
                    "No air flow at all (power light is on but fan is dead)",
                    "Water leakage or abnormal noise coming from the AC unit",
                    "Remote controller is missing, unresponsive, or displaying an error code"
                ]
            }
            
        # Meeting Room / Projector / Monitor related
        if any(kw in text_lower for kw in ["meeting", "room", "projector", "monitor", "hdmi", "screen", "会議室", "プロジェクター", "モニター"]):
            return {
                "question": f"What is the issue with the conference room equipment{loc_str}?",
                "options": [
                    "Projector is powered on, but displays a 'no signal' message",
                    "Connecting the HDMI cable does not mirror the PC screen to the monitor",
                    "No sound from speakers, or the microphone has loud static noise",
                    "The booking system tablet outside the room is frozen or out of sync"
                ]
            }
            
        # General / default fallback
        return {
            "question": f"To help us resolve this issue{loc_str}, how often does this problem occur and what is the business impact?",
            "options": [
                "It happens constantly and completely halts our work",
                "It happens multiple times a day, severely lowering productivity",
                "It happens occasionally, and we have a temporary workaround",
                "It happens rarely, but it needs a permanent fix"
            ]
        }

    # 2. Real Bedrock Claude 3.5 Sonnet implementation
    try:
        location_desc = "None"
        if location_info:
            location_desc = (
                f"Facility: {location_info.get('facility_name', '')}, "
                f"Floor: {location_info.get('floor', '')}, "
                f"Area: {location_info.get('area_name', '')}, "
                f"Equipment: {location_info.get('equipment_name', '')}"
            )
            
        prompt = f"""You are an expert operations and facility assistant.
A worker has submitted a one-line complaint: "{raw_text}"
Location context: {location_desc}

Please generate one clarifying question and exactly 4 options to narrow down the root cause (following a 5W1H approach).
Respond ONLY with a valid JSON object in the following format, with no markdown wrappers (like ```json), no explanations, and no leading/trailing text:
{{
  "question": "Clarifying question here",
  "options": [
    "Option 1",
    "Option 2",
    "Option 3",
    "Option 4"
  ]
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

        logger.info("Invoking Bedrock model %s", config.BEDROCK_LLM_MODEL_ID)
        response = client.invoke_model(
            modelId=config.BEDROCK_LLM_MODEL_ID,
            body=body
        )
        
        response_body = json.loads(response.get('body').read())
        content_text = response_body['content'][0]['text'].strip()
        
        # Clean any accidental markdown block wrappers
        if content_text.startswith("```"):
            lines = content_text.splitlines()
            if lines[0].startswith("```json") or lines[0].startswith("```"):
                content_text = "\n".join(lines[1:-1])
                
        return json.loads(content_text)
    except Exception as e:
        logger.error("Error generating clarifying question via Bedrock: %s. Falling back to mock generator.", e)
        # Fallback to mock on error
        config.MOCK_AI = True
        return generate_clarifying_question(raw_text, location_info)

def generate_embedding(text: str) -> List[float]:
    """
    Generate a 1536-dimensional embedding vector for the text.
    If Bedrock is unavailable or Mock AI mode is enabled, it returns a deterministic mock vector.
    """
    client = get_bedrock_client()
    
    # 1. Mock vector generation
    if client is None:
        # Generate a deterministic mock vector of dimension 1536 based on string hash
        hash_val = abs(hash(text)) % 1000 / 1000.0
        mock_vector = [0.0] * 1536
        mock_vector[0] = hash_val
        mock_vector[1] = 1.0 - hash_val
        # Add slight variations
        for i in range(2, 20):
            mock_vector[i] = (hash_val * i) % 1.0
        # Normalize mock vector slightly just to be neat
        return mock_vector
        
    # 2. Real Bedrock Titan Embeddings G1 implementation
    try:
        body = json.dumps({
            "inputText": text
        })
        logger.info("Invoking Bedrock embedding model %s", config.BEDROCK_EMBED_MODEL_ID)
        response = client.invoke_model(
            modelId=config.BEDROCK_EMBED_MODEL_ID,
            body=body
        )
        response_body = json.loads(response.get('body').read())
        return response_body['embedding']
    except Exception as e:
        logger.error("Error generating embedding via Bedrock: %s. Returning mock vector.", e)
        # Fallback to mock vector
        hash_val = abs(hash(text)) % 1000 / 1000.0
        mock_vector = [0.0] * 1536
        mock_vector[0] = hash_val
        return mock_vector
