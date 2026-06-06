"""待辦事項之 Pydantic 資料綱要.

本模組定義了 API 的請求與回應資料格式驗證類別，
利用 Pydantic 進行型別安全檢查與序列化。
遵循 Google Engineering Standards。
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class TodoBase(BaseModel):
    """待辦事項基礎 Schema.

    包含所有 CRUD 操作共有的欄位。
    """

    # 待辦事項標題。限制長度為 1 至 100 字元，防止空白標題或超長惡意內容寫入。
    title: str = Field(..., min_length=1, max_length=100, description="待辦事項標題")

    # 待辦事項細節描述。預設為 None，因為細節並非必填。
    description: Optional[str] = Field(None, description="詳細描述")

    # 完成狀態。預設為 False。
    completed: bool = Field(False, description="是否已完成")


class TodoCreate(TodoBase):
    """建立待辦事項時的請求 Schema.

    繼承自 TodoBase，屬性皆與基礎規格一致。
    """
    pass


class TodoUpdate(BaseModel):
    """更新待辦事項時的請求 Schema.

    所有欄位皆設為 Optional，以便支援 PATCH/PUT 風格的局部欄位更新，
    避免未傳遞的欄位意外被覆寫為預設值。
    """

    title: Optional[str] = Field(None, min_length=1, max_length=100, description="新標題")
    description: Optional[str] = Field(None, description="新詳細描述")
    completed: Optional[bool] = Field(None, description="新完成狀態")


class TodoResponse(TodoBase):
    """API 回傳時的待辦事項 Schema.

    除了基礎欄位外，亦包含系統自動生成的唯讀欄位。
    """

    # 資料庫自動產生的主鍵，用以標示資源的唯一性。
    id: int

    # 紀錄建立與最後更新時間，以提供客戶端做時間排序或同步處理。
    created_at: datetime
    updated_at: datetime

    class Config:
        # Pydantic v2 配置，允許從 ORM 模型物件（如 SQLAlchemy 實例）直接讀取屬性進行初始化，
        # 這樣就不必手動將 SQLAlchemy 物件轉換為字典。
        from_attributes = True
