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

class DeepDiveQuestionRequest(BaseModel):
    complain_text: str = Field(..., max_length=200, description="不満文")
    location_id: Optional[str] = Field(None, max_length=100, description="ロケーションID")
    location_name: Optional[str] = Field(None, max_length=200, description="ロケーション名")

class DeepDiveQuestionResponse(BaseModel):
    question: str = Field(..., description="深掘り質問")
    choices: List[str] = Field(..., description="選択肢4つ")
    location_name: Optional[str] = Field(None, description="ロケーション名")

class CreateComplainRequest(BaseModel):
    complain_text: str = Field(..., max_length=200, description="不満文")
    location_id: Optional[str] = Field(None, max_length=100, description="ロケーションID")
    location_name: Optional[str] = Field(None, max_length=200, description="ロケーション名")
    user_name: Optional[str] = Field(None, max_length=100, description="ユーザー名")

class ComplainResponse(BaseModel):
    id: str
    complain_text: str
    location_id: Optional[str] = None
    location_name: Optional[str] = None
    user_name: Optional[str] = None
    status: str = Field(..., description="PENDING, CLUSTERED, ISOLATED")
    submitted_at: datetime
    points: int
    cluster_status: str = Field(..., description="PENDING, CLUSTERED, ISOLATED")
    issue_id: Optional[str] = None
    issue_title: Optional[str] = None

class ResolutionIdeaResponse(BaseModel):
    id: str
    issue_id: str
    idea_text: str
    proposer_name: str
    leader_user_id: Optional[str] = None
    leader_name: Optional[str] = None
    status: str
    created_at: datetime

class IssueResponse(BaseModel):
    id: str
    title: str
    priority_score: int
    location: str
    complain_count: int
    souikufuu_count: int
    status: str
    updated_at: datetime
    leader: Optional[str] = None

class IssueDetailResponse(BaseModel):
    id: str
    title: str
    priority_score: int
    location: str
    status: str
    root_cause: List[Dict[str, Any]]
    submissions: List[ComplainResponse]
    ideas: List[ResolutionIdeaResponse]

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
