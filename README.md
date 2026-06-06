# FastAPI Hello World 服務

這是一個基於 Python 3.11+ 與 FastAPI 框架所建立的 Hello World 示範服務。本專案使用 Python 內建的 `venv` 模組來管理虛擬環境與套件。

---

## 如何使用此project的使用方式

請按照以下步驟在您的本機環境建立並執行此專案。

### 1. 複製或進入專案目錄
請開啟終端機（如 Windows PowerShell 或 Command Prompt），並確保您的工作目錄位於本專案的根目錄：
```bash
cd d:\Programming\FastapiBE
```

### 2. 建立 Python 虛擬環境 (Virtual Environment)
本專案使用 `venv` 管理獨立的 Python 執行環境，以避免套件版本衝突。
請執行以下指令來建立名為 `.venv` 的虛擬環境：
```bash
python -m venv .venv
```

### 3. 啟用虛擬環境
在安裝套件或啟動伺服器前，您必須先啟用該虛擬環境：

* **Windows (PowerShell - 推薦)**:
  ```powershell
  .venv\Scripts\Activate.ps1
  ```
  *(注：如果遇到權限限制錯誤，請以管理員身份執行 PowerShell 並執行 `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process`。)*

* **Windows (CMD)**:
  ```cmd
  .venv\Scripts\activate.bat
  ```

* **macOS / Linux**:
  ```bash
  source .venv/bin/activate
  ```

啟用成功後，您的終端機提示字元前方會出現 `(.venv)` 標記。

### 4. 安裝依賴套件
在啟用虛擬環境後，使用 `pip` 來安裝 `requirements.txt` 中所列出的必要套件（包括 `fastapi` 與 `uvicorn`）：
```bash
pip install -r requirements.txt
```

### 5. 啟動 FastAPI 服務
使用 `uvicorn` 啟動開發伺服器：
```bash
uvicorn main:app --reload
```
* `--reload` 參數會在您修改 `main.py` 程式碼時，自動重新載入伺服器，非常適合開發階段使用。

---

## API 端點與驗證

伺服器啟動後，預設會監聽 `http://127.0.0.1:8000`。您可以使用瀏覽器或 API 測試工具（如 Postman、curl）存取以下路徑：

1. **跟路徑 (Root API)**
   * **URL:** `http://127.0.0.1:8000/`
   * **回傳值:** `{"message": "Hello World"}`
   * **說明:** 用於確認 API 服務是否已成功上線。

2. **健康檢查端點 (Health Check)**
   * **URL:** `http://127.0.0.1:8000/health`
   * **回傳值:** `{"status": "healthy"}`
   * **說明:** 供監控系統或負載平衡器檢測服務狀態。

3. **自動生成互動式 API 文件 (Swagger UI)**
   * **URL:** `http://127.0.0.1:8000/docs`
   * **說明:** FastAPI 會自動依據程式碼與 docstrings 生成 Swagger 文件，您可以在此直接對 API 進行測試。
