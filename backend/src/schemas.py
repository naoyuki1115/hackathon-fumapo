from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime

class LocationResponse(BaseModel):
    id: str
    facility_name: str
    floor: str
    area_name: str
    equipment_name: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class QuestionRequest(BaseModel):
    raw_text: str = Field(..., min_length=1, description="1行の不満生テキスト")
    location_id: Optional[str] = Field(None, description="QRコードまたはマップ選択に関連付けられた任意のロケーションID")

class QuestionResponse(BaseModel):
    question: Optional[str] = Field(None, description="AIによって生成された逆質問（十分な情報がある場合は空）")
    options: Optional[List[str]] = Field(default=[], description="AIによって生成された動的選択肢（十分な情報がある場合は空）")

class FumanSubmitRequest(BaseModel):
    raw_text: str = Field(..., min_length=1, description="1行の不満生テキスト")
    location_id: Optional[str] = Field(None, description="任意のロケーションID")
    user_id: Optional[str] = Field(None, description="任意のユーザー識別子（プレーンテキスト、外部キーなし）")
    question: Optional[str] = Field(None, description="ユーザーに提示された逆質問の内容（不要な場合は省略可）")
    selected_option: Optional[str] = Field(None, description="ユーザーによって選択された回答/選択肢（不要な場合は省略可）")
    source_type: str = Field("FUMAPO", description="不満投稿のソース種別（例: FUMAPO, SOUIKUFUU）")

class FumanSubmitResponse(BaseModel):
    status: str = Field(..., description="登録結果のステータス（例: success, error）")
    id: str = Field(..., description="保存された不満投稿のユニークID")
    message: str = Field(..., description="登録完了時の確認メッセージ")

class FumanDetailResponse(BaseModel):
    id: str
    user_id: Optional[str] = None
    location_id: Optional[str] = None
    source_type: str
    raw_text: str
    symptoms: Dict[str, Any]
    cluster_status: str
    business_category: Optional[str] = None
    submitted_at: datetime
    facility_name: Optional[str] = None
    floor: Optional[str] = None
    area_name: Optional[str] = None
    equipment_name: Optional[str] = None
    # 創意工夫データ用
    resolution_text: Optional[str] = None
    execution_result: Optional[str] = None

class ResolutionIdeaResponse(BaseModel):
    id: str
    issue_id: str
    idea_text: str
    proposer_name: str
    leader_user_id: Optional[str] = None
    leader_name: Optional[str] = None
    status: str
    created_at: datetime

class CommonIssueResponse(BaseModel):
    id: str
    title: str
    priority_score: int
    symptoms_summary: str
    root_cause_analysis: Dict[str, Any]
    suggested_actions: List[str]
    status: str
    leader_user_id: Optional[str] = None
    leader_name: Optional[str] = None
    updated_at: datetime
    # ドリルダウン用関連データ（オプショナル）
    fuman_submissions: Optional[List[FumanDetailResponse]] = None
    ideas: Optional[List[ResolutionIdeaResponse]] = None

class IdeaCreateRequest(BaseModel):
    idea_text: str = Field(..., min_length=1, description="提案する解決アイデア")
    proposer_name: str = Field(..., min_length=1, description="提案者の名前")

class AssignLeaderRequest(BaseModel):
    leader_user_id: str = Field(..., min_length=1, description="立候補するリーダーのユーザーID")
    leader_name: str = Field(..., min_length=1, description="立候補するリーダーの名前")

class MapPointResponse(BaseModel):
    location_id: str
    facility_name: str
    floor: str
    area_name: str
    equipment_name: str
    latitude: float
    longitude: float
    issue_count: int
    complaint_count: int
    issues: List[Dict[str, Any]] = []

