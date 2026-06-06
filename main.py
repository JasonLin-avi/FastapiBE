"""FastAPI Hello World 服務.

此服務提供基本的 API 端點以供連線測試與健康檢查。
遵循 Google Engineering Standards。
"""

from fastapi import FastAPI

# 建立 FastAPI 實例。
# 選擇在模組級別初始化 app 物件，以便 Uvicorn 能夠直接載入並啟動服務。
app = FastAPI(
    title="FastAPI Hello World Service",
    description="A simple Hello World service demonstrating FastAPI functionality.",
    version="1.0.0",
)


@app.get("/")
async def read_root() -> dict[str, str]:
    """跟路徑 (Root) 端點.

    回傳 Hello World 訊息以確認服務運作正常。

    Returns:
        dict[str, str]: 包含 "message" 鍵與對應歡迎詞的字典。
    """
    # 回傳 JSON 格式的字典。
    # 因為這是此服務的預設入口，所以在此回傳標準的 Hello World 以供連線測試。
    return {"message": "Hello World"}


@app.get("/health")
async def health_check() -> dict[str, str]:
    """健康檢查端點.

    供容器化環境或負載平衡器探測服務存活狀態。

    Returns:
        dict[str, str]: 包含服務當前狀態的字典。
    """
    # 回傳健康狀態，以便維運監控系統（例如 Kubernetes Probe）能快速判定服務的可用性。
    return {"status": "healthy"}
