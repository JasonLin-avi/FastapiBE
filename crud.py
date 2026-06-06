"""待辦事項之資料庫操作 (CRUD) 模組.

本模組包含所有與 TodoItem 相關的底層資料庫讀寫、更新及刪除邏輯。
遵循 Google Engineering Standards。
"""

from typing import Optional
from sqlalchemy.orm import Session
import models
import schemas


def get_todo(db: Session, todo_id: int) -> Optional[models.TodoItem]:
    """根據 ID 取得單一待辦事項.

    Args:
        db (Session): 資料庫會話。
        todo_id (int): 待辦事項主鍵 ID。

    Returns:
        Optional[models.TodoItem]: 找到的待辦事項模型，若無則回傳 None。
    """
    # 使用 filter 搭配首筆查詢，確保在取得指定資源時發揮最有效率的索引搜尋。
    return db.query(models.TodoItem).filter(models.TodoItem.id == todo_id).first()


def get_todos(db: Session, skip: int = 0, limit: int = 100) -> list[models.TodoItem]:
    """分頁查詢待辦事項列表.

    此方法採用 skip 與 limit 進行基本的分頁查詢，
    旨在防止一次性載入過多紀錄導致資料庫與伺服器記憶體過載。

    Args:
        db (Session): 資料庫會話。
        skip (int, optional): 跳過筆數. Defaults to 0.
        limit (int, optional): 回傳上限筆數. Defaults to 100.

    Returns:
        list[models.TodoItem]: 待辦事項模型列表。
    """
    # 先以建立時間排序，使得客戶端可以獲得最新的待辦項目序列，再套用分頁限制。
    return (
        db.query(models.TodoItem)
        .order_by(models.TodoItem.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


def create_todo(db: Session, todo: schemas.TodoCreate) -> models.TodoItem:
    """新增待辦事項.

    Args:
        db (Session): 資料庫會話。
        todo (schemas.TodoCreate): 建立內容驗證模型。

    Returns:
        models.TodoItem: 新增完成後的資料庫模型實例。
    """
    # 藉由 unpack Pydantic 模型資料建立 SQLAlchemy ORM 物件，
    # 並利用 db.add 與 db.commit 進行持久化，隨後 refresh 載入資料庫端自動生成的唯讀欄位（如 ID、時間戳記）。
    db_todo = models.TodoItem(**todo.model_dump())
    db.add(db_todo)
    db.commit()
    db.refresh(db_todo)
    return db_todo


def update_todo(db: Session, todo_id: int, todo: schemas.TodoUpdate) -> Optional[models.TodoItem]:
    """更新現有的待辦事項.

    此實作支援局部更新 (PATCH 風格)，
    只會針對請求中顯式提供的欄位進行更新，以維持最大的調用彈性。

    Args:
        db (Session): 資料庫會話。
        todo_id (int): 要更新的項目 ID。
        todo (schemas.TodoUpdate): 欲更新的欄位值。

    Returns:
        Optional[models.TodoItem]: 更新完成後的實例，若找不到該項目則回傳 None。
    """
    # 先獲取當前存在的資料，若不存在則直接回傳 None，使控制器能發送適當的 404 狀態碼。
    db_todo = get_todo(db, todo_id)
    if not db_todo:
        return None

    # 提取僅包含有顯式傳入的資料欄位字典（排除未指定的 None），
    # 這樣可防止客戶端在未帶入某欄位時將資料庫欄位誤覆寫為 null。
    update_data = todo.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_todo, key, value)

    db.commit()
    db.refresh(db_todo)
    return db_todo


def delete_todo(db: Session, todo_id: int) -> bool:
    """刪除指定的待辦事項.

    Args:
        db (Session): 資料庫會話。
        todo_id (int): 要刪除的項目 ID。

    Returns:
        bool: 刪除成功回傳 True，若找不到項目未刪除則回傳 False。
    """
    # 同樣需要確認項目是否存在，避免對不存在的 ID 執行無效的 Delete 指令導致異常。
    db_todo = get_todo(db, todo_id)
    if not db_todo:
        return False

    db.delete(db_todo)
    db.commit()
    return True
