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
    question: str = Field(..., description="AIによって生成された逆質問")
    options: List[str] = Field(..., min_length=4, max_length=4, description="AIによって生成された4つの動的選択肢")

class FumanSubmitRequest(BaseModel):
    raw_text: str = Field(..., min_length=1, description="1行の不満生テキスト")
    location_id: Optional[str] = Field(None, description="任意のロケーションID")
    user_id: Optional[str] = Field(None, description="任意のユーザー識別子（プレーンテキスト、外部キーなし）")
    question: str = Field(..., description="ユーザーに提示された逆質問の内容")
    selected_option: str = Field(..., description="ユーザーによって選択された回答/選択肢")
    source_type: str = Field("FUMAPO", description="不満投稿のソース種別（例: FUMAPO, SOUIKUFUU）")

class FumanSubmitResponse(BaseModel):
    status: str = Field(..., description="登録結果のステータス（例: success, error）")
    id: str = Field(..., description="保存された不満投稿のユニークID")
    message: str = Field(..., description="登録完了時の確認メッセージ")
