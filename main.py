"""FastAPI Hello World 與 Todo List CRUD 服務.

此服務提供基本的 API 端點以供連線測試與健康檢查，
並整合 PostgreSQL 提供完整的 To-Do List CRUD API。
遵循 Google Engineering Standards。
"""

from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import crud
import models
import schemas
from database import Base, engine, get_db

# 於服務啟動時自動建立所有的資料表。
# 選擇在此自動建立資料表以利開發環境能迅速啟動並進行整合測試，
# 但在正式生產環境中，應改用 migration 工具（如 Alembic）來管理結構變更。
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="FastAPI Hello World & Todo Service",
    description="A Hello World service integrated with Neon PostgreSQL for Todo List CRUD.",
    version="1.1.0",
)




@app.get("/health")
async def health_check() -> dict[str, str]:
    """健康檢查端點.

    供容器化環境或負載平衡器探測服務存活狀態。

    Returns:
        dict[str, str]: 包含服務當前狀態的字典。
    """
    # 回傳健康狀態，以便維運監控系統（例如 Kubernetes Probe）能快速判定服務的可用性。
    return {"status": "healthy"}


@app.post("/todos", response_model=schemas.TodoResponse, status_code=status.HTTP_201_CREATED)
def create_todo(todo: schemas.TodoCreate, db: Session = Depends(get_db)):
    """新增待辦事項 API 端點.

    Args:
        todo (schemas.TodoCreate): 待辦事項建立資料。
        db (Session): 資料庫會話依賴注入。

    Returns:
        schemas.TodoResponse: 已建立之待辦事項。
    """
    # 呼叫 CRUD 底層模組建立實例，由於已在 schema 中做完格式校驗，
    # 在此直接進行寫入，確保關注點分離（Separation of Concerns）。
    return crud.create_todo(db=db, todo=todo)


@app.get("/todos", response_model=list[schemas.TodoResponse])
def read_todos(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """查詢待辦事項列表 API 端點.

    支援以分頁查詢方式取得待辦清單，依建立時間由新到舊排序。

    Args:
        skip (int): 略過的筆數。
        limit (int): 最大回傳筆數。
        db (Session): 資料庫會話依賴注入。

    Returns:
        list[schemas.TodoResponse]: 待辦事項清單。
    """
    # 透過 skip 與 limit 執行分頁限制，防止單次查詢過大資料集造成網路與效能瓶頸。
    todos = crud.get_todos(db, skip=skip, limit=limit)
    return todos


@app.get("/todos/{todo_id}", response_model=schemas.TodoResponse)
def read_todo(todo_id: int, db: Session = Depends(get_db)):
    """查詢指定待辦事項 API 端點.

    Args:
        todo_id (int): 待辦事項 ID。
        db (Session): 資料庫會話依賴注入。

    Returns:
        schemas.TodoResponse: 待辦事項資料。
    """
    # 嘗試查詢指定 ID，若結果為空則主動拋出 404，以符合 RESTful 規格對資源未找到的定義。
    db_todo = crud.get_todo(db, todo_id=todo_id)
    if db_todo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Todo item with ID {todo_id} not found",
        )
    return db_todo


@app.put("/todos/{todo_id}", response_model=schemas.TodoResponse)
def update_todo(todo_id: int, todo: schemas.TodoUpdate, db: Session = Depends(get_db)):
    """更新指定待辦事項 API 端點.

    Args:
        todo_id (int): 待辦事項 ID。
        todo (schemas.TodoUpdate): 欲更新之欄位資料。
        db (Session): 資料庫會話依賴注入。

    Returns:
        schemas.TodoResponse: 更新後之待辦事項資料。
    """
    # 進行局部更新，若找不到指定的 TodoItem，則丟出 404，告知客戶端所請求的資源並不存在。
    db_todo = crud.update_todo(db, todo_id=todo_id, todo=todo)
    if db_todo is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Todo item with ID {todo_id} not found",
        )
    return db_todo


@app.delete("/todos/{todo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_todo(todo_id: int, db: Session = Depends(get_db)):
    """刪除指定待辦事項 API 端點.

    Args:
        todo_id (int): 待辦事項 ID。
        db (Session): 資料庫會話依賴注入。

    Returns:
        Response: 204 No Content 回應。
    """
    # 嘗試進行刪除，若刪除失敗（找不到該項目），則拋出 404 異常；
    # 成功刪除後回傳 Response(status_code=204) 代表資源已成功移除且不含內容。
    success = crud.delete_todo(db, todo_id=todo_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Todo item with ID {todo_id} not found",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# 掛載前端靜態檔案目錄至根目錄。
# 將 html=True 設定為 True，使 FastAPI 在造訪根路徑時自動尋找並渲染 static 目錄下的 index.html。
# 此掛載設定放置於所有 API 路由之後，確保靜態檔案的 Catch-All 機制不會干擾 /todos 或 /health 等 API 路由的解析。
app.mount("/", StaticFiles(directory="static", html=True), name="static")
