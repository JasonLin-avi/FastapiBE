# Vibe Coding 實戰指南：從零打造 FastAPI + Neon 雲端資料庫 + 毛玻璃感全端待辦清單

歡迎來到這份 Vibe Coding 教學！「Vibe Coding」的核心在於**專注於系統設計、互動回饋與核心邏輯，並與 AI 程式助理高效協作**，讓助理協助處理繁雜的語法與樣板程式碼，從而實現極速開發。

本教學將帶領您一步步從零開始，使用 **FastAPI (Python 3.11+)** 連線至 **Neon 雲端 PostgreSQL 資料庫**，並搭建一個具備**現代深色毛玻璃風格 (Glassmorphism)** 的單頁 Web 應用程式 (SPA)。

---

## 🛠 系統架構與技術棧

- **後端 (Backend)**: Python 3.11+, FastAPI, SQLAlchemy (ORM), Pydantic v2 (資料校驗), python-dotenv (環境變數載入)
- **資料庫 (Database)**: [Neon](https://neon.tech/) 雲端 Serverless PostgreSQL
- **前端 (Frontend)**: 原生 HTML5 (語意化結構), CSS3 (深色毛玻璃、漸層背景、微交互動畫), JavaScript (Fetch API, SPA 無重整更新), Lucide 圖示庫
- **部署 (Deployment)**: GitHub (版本控制) + Vercel (無伺服器託管)

---

## 🚀 專案實作步驟

### 步驟一：專案起步與安全規範（環境變數）

在進行資料庫開發時，安全是首要考量。我們絕不將資料庫密碼寫死在程式碼中。

1. **建立 `.env` 檔案**：
   在專案根目錄下建立 `.env`，填入從 Neon 取得的連線字串：
   ```env
   DATABASE_URL=postgresql://neondb_owner:npg_xxxx@ep-xxxx-pooler.ap-southeast-1.aws.neon.tech/neondb?sslmode=require
   ```

2. **設定 `.gitignore`**：
   確保將 `.env` 納入忽略清單，避免機密外洩至 GitHub：
   ```text
   .venv/
   __pycache__/
   .env
   ```

3. **安裝依賴套件 (`requirements.txt`)**：
   ```text
   fastapi>=0.110.0
   uvicorn>=0.28.0
   sqlalchemy>=2.0.0
   psycopg2-binary>=2.9.0
   python-dotenv>=1.0.0
   aiofiles>=23.0.0
   ```

---

### 步驟二：資料庫與 ORM 設定 (`database.py`)

利用 SQLAlchemy 建立與 Neon 雲端的連線。為避免 Neon Server 閒置休眠導致斷線，我們設定了 `pool_pre_ping=True`。

```python
import os
from collections.abc import Generator
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

# 載入 .env 變數
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")

# 建立連線引擎，並開啟連線探測以防止閒置斷線
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

# 建立 Session 生成器，取消 autocommit 與 autoflush 以便精確控制交易
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 宣告 ORM 基礎類別
Base = declarative_base()

# 建立 FastAPI 依賴項：確保每個 HTTP 請求有獨立 Session，且結束後確實關閉
def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

---

### 步驟三：定義資料模型與驗證綱要

#### 1. 資料庫模型 (`models.py`)
對應資料庫中的實體資料表。

```python
from sqlalchemy import Boolean, Column, DateTime, Integer, String, func
from database import Base

class TodoItem(Base):
    __tablename__ = "todos"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(100), nullable=False)
    description = Column(String, nullable=True)
    completed = Column(Boolean, nullable=False, default=False, index=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())
```

#### 2. 資料驗證規格 (`schemas.py`)
使用 Pydantic 規範 API 的輸入與輸出結構，防禦惡意參數。

```python
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field

class TodoBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    completed: bool = False

class TodoCreate(TodoBase):
    pass

class TodoUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    completed: Optional[bool] = None

class TodoResponse(TodoBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True  # 允許直接讀取 ORM 物件
```

---

### 步驟四：封裝資料庫 CRUD 操作 (`crud.py`)

為了符合「單一職責原則」，我們將所有直接操作資料庫的 SQL 查詢邏輯，都封裝到 `crud.py`。

```python
from typing import Optional
from sqlalchemy.orm import Session
import models
import schemas

def get_todo(db: Session, todo_id: int):
    return db.query(models.TodoItem).filter(models.TodoItem.id == todo_id).first()

def get_todos(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.TodoItem).order_by(models.TodoItem.created_at.desc()).offset(skip).limit(limit).all()

def create_todo(db: Session, todo: schemas.TodoCreate):
    db_todo = models.TodoItem(**todo.model_dump())
    db.add(db_todo)
    db.commit()
    db.refresh(db_todo)
    return db_todo

def update_todo(db: Session, todo_id: int, todo: schemas.TodoUpdate):
    db_todo = get_todo(db, todo_id)
    if not db_todo:
        return None
    update_data = todo.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_todo, key, value)
    db.commit()
    db.refresh(db_todo)
    return db_todo

def delete_todo(db: Session, todo_id: int):
    db_todo = get_todo(db, todo_id)
    if not db_todo:
        return False
    db.delete(db_todo)
    db.commit()
    return True
```

---

### 步驟五：註冊 API 與靜態檔案服務 (`main.py`)

最後，我們在 `main.py` 中將上述組件整合，並掛載靜態目錄以向使用者呈現前端。

```python
from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
import crud
import models
import schemas
from database import Base, engine, get_db

# 啟動時自動檢查並建立資料表
Base.metadata.create_all(bind=engine)

app = FastAPI(title="TaskFlow API Service")

# 1. 宣告您的 CRUD 端點 (部分省略，詳見源碼)
@app.post("/todos", response_model=schemas.TodoResponse, status_code=status.HTTP_201_CREATED)
def create_todo(todo: schemas.TodoCreate, db: Session = Depends(get_db)):
    return crud.create_todo(db=db, todo=todo)

@app.get("/todos", response_model=list[schemas.TodoResponse])
def read_todos(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_todos(db, skip=skip, limit=limit)

# 2. 掛載前端靜態檔案目錄 (必須放置在所有 API 路由宣告之後)
app.mount("/", StaticFiles(directory="static", html=True), name="static")
```

---

### 步驟六：極致美學的前端設計 (`static/`)

為了讓人第一眼就被吸引，我們捨棄基本的版面，採用了**深色毛玻璃 (Glassmorphism)** 設計。

1. **結構 (`index.html`)**：
   引入了 `Outfit` 字體與 `Lucide` 圖示。使用語意化標記建置計數器、進度條、新增表單與修改彈出窗。

2. **樣式 (`style.css`)**：
   - 使用 `backdrop-filter: blur(20px)` 來渲染半透明卡片。
   - 使用 CSS `filter: blur(140px)` 繪製兩團柔和的漸層微光圓圈作為背景。
   - 增加微小而流暢的 hover 動態效果，如 `transform: translateX(4px)`。
   - 設計自訂的 Checkbox 勾選動畫，以及任務完成時的文字淡出與刪除線效果。

3. **邏輯與 API 串接 (`app.js`)**：
   - 封裝 `fetch` 請求至後端。
   - 防禦 XSS 攻擊：對使用者輸入字元進行跳脫 (`escapeHTML`)。
   - 每當重新渲染列表時，自動呼叫 `lucide.createIcons()` 渲染 SVG 圖示。
   - 計算任務比例，動態更新進度條與右下角的 Toast 通知訊息。

---

## ☁ 部署至 GitHub 與 Vercel

Vibe Coding 必須快速驗證。GitHub 與 Vercel 的自動化持續部署是最佳拍檔。

### 1. 推送至 GitHub
確保 `.env` 沒有被 push。執行以下 Git 指令：
```bash
git add .
git commit -m "feat: implement Todo list with Neon DB and Glassmorphic UI"
git push origin main
```

### 2. 在 Vercel 進行託管
由於專案已推送到 GitHub，我們只需點擊 Vercel 的 **Import Project**，並完成一項關鍵設定：

> [!IMPORTANT]
> **必須設定 `DATABASE_URL` 環境變數**：
> Vercel 執行時不會有本機的 `.env` 檔案。您必須至 Vercel 專案後台的 **Settings -> Environment Variables**，將 Key 設為 `DATABASE_URL`，並填入您的 Neon 連線字串，儲存後點選 **Redeploy**。

---

## 💡 Vibe Coding 的心法總結

1. **小步快跑，快速驗證**：先用測試指令（如 `python -c "import main"`) 驗證語法，再進行大功能堆疊。
2. **AI 是您的加速器，而非替代品**：由您主導「系統設計（如把 CRUD 分離到 `crud.py`）與安全決策」，而讓 AI 快速產生符合規格的 Boilerplate。
3. **無障礙與安全性不妥協**：即使是 vibe coding 的快速原型，也要堅持加入 XSS 跳脫、環境變數隔離與語意化 HTML 標籤。

現在，立刻啟動您的 Uvicorn 伺服器，造訪 `http://127.0.0.1:8000/`，感受 Vibe Coding 帶來的開發快感吧！
