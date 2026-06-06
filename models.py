"""待辦事項之資料庫模型.

本模組定義了 To-Do List 資料表的結構映射。
遵循 Google Engineering Standards。
"""

from sqlalchemy import Boolean, Column, DateTime, Integer, String, func
from database import Base


class TodoItem(Base):
    """待辦事項 ORM 模型.

    對應資料庫中的 `todos` 資料表，用於保存所有待辦事項的屬性。
    """

    __tablename__ = "todos"

    # 主鍵 ID，使用自動遞增整數，便於以簡單的唯一識別碼進行單筆記錄的 CRUD 操作。
    id = Column(Integer, primary_key=True, index=True)

    # 待辦事項標題。限制長度為 100 字元以防止資料庫被惡意灌入超大字串導致儲存耗盡。
    title = Column(String(100), nullable=False, index=True)

    # 待辦事項的詳細說明。設為可空（nullable=True），因為並非每個工作都需要詳細附註。
    description = Column(String, nullable=True)

    # 完成狀態。預設為 False，代表事項甫建立時尚未被完成，使用索引以利未來快速篩選已完成/未完成項目。
    completed = Column(Boolean, nullable=False, default=False, index=True)

    # 建立時間。在資料庫端於寫入時自動生成當前時間戳記，以確保時間記錄的客觀性與一致性。
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    # 最後更新時間。在建立或後續任何欄位被更新時，資料庫端會自動更新此時間，用以追蹤項目的生命週期變更。
    updated_at = Column(
        DateTime, nullable=False, server_default=func.now(), onupdate=func.now()
    )
