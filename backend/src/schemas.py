from typing import List, Optional
from pydantic import BaseModel, Field

class LocationResponse(BaseModel):
    id: str
    facility_name: str
    floor: str
    area_name: str
    equipment_name: str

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
