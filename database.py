"""資料庫連線與 Session 設定.

本模組負責讀取環境變數、建立 SQLAlchemy Engine 專案，
以及提供 API 請求所需的資料庫 Session 生命週期管理。
遵循 Google Engineering Standards。
"""

import os
from collections.abc import Generator
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

# 載入 .env 檔案以取得資料庫連線字串。
# 選擇在模組載入時立即載入環境變數，確保後續資料庫 Engine 初始化時能正確取得必要的認證資訊。
load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    # 由於此服務極度依賴資料庫儲存待辦事項，若缺乏連線字串將無法運作，故拋出錯誤防止啟動失敗的隱性蔓延。
    raise ValueError("DATABASE_URL environment variable is not set")

# 建立 SQLAlchemy 連線引擎。
# 預設不使用連線池參數（pool_pre_ping），但 Neon Server 可能會因閒置而斷開連線，
# 故使用 pool_pre_ping=True 來確保每次取得連線時皆會先進行探測，避免使用到失效的 Socket。
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

# 建立 SessionLocal 類別以生成獨立的資料庫會話。
# autocommit=False 確保我們可以精確地透過 commit 控制交易範疇，避免自動提交導致資料不一致。
# autoflush=False 避免在我們顯式提交前，查詢操作自動將暫存的變更寫入資料庫，以維持對交易狀態的完全控制。
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 宣告 ORM 模型基礎類別。
# 所有資料庫模型皆繼承此 Base 類別，以便 SQLAlchemy 統一註冊並管理 Schema 映射。
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """取得資料庫會話依賴項.

    此函式設計為 FastAPI Dependency，採用 Generator 模式，
    可確保每個 HTTP 請求皆有獨立的會話，且在請求結束（不論成功或拋出異常）後，
    皆能確實釋放資料庫連線資源，防止連線洩漏（Connection Leak）。

    Yields:
        Generator[Session, None, None]: 資料庫會話實例。
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        # 確保在請求結束後不論是否發生例外，連線皆會被關閉，
        # 這是為了釋放連線池中的資源以供其他請求使用。
        db.close()
