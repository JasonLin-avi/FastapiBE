/**
 * @fileoverview TaskFlow 前端核心邏輯.
 *
 * 本檔案負責透過 Fetch API 與後端 FastAPI CRUD API 進行非同步通訊，
 * 並即時操作 DOM，提供流暢的 SPA 互動體驗。
 * 遵循 Google Engineering Standards。
 */

// 定義後端 API 根路徑。
// 選擇使用相對路徑以確保不論部署於本機 localhost 或是其他網域環境時皆能正確連線。
const API_BASE = '/todos';

// 狀態管理 - 保存當前從資料庫同步過來的任務資料，以減少不必要的重複查詢，提升濾鏡切換速度。
let allTodos = [];
let currentFilter = 'all';

// DOM 元素選取
const todoForm = document.getElementById('todo-form');
const todoTitleInput = document.getElementById('todo-title');
const todoDescInput = document.getElementById('todo-desc');
const todoListContainer = document.getElementById('todo-list');
const emptyStateEl = document.getElementById('empty-state');
const loadingStateEl = document.getElementById('loading-state');

// 統計看板元素
const statsCounterEl = document.getElementById('stats-counter');
const progressBarEl = document.getElementById('progress-bar');

// 編輯彈窗相關元素
const editModal = document.getElementById('edit-modal');
const editForm = document.getElementById('edit-form');
const editTodoIdInput = document.getElementById('edit-todo-id');
const editTodoTitleInput = document.getElementById('edit-todo-title');
const editTodoDescInput = document.getElementById('edit-todo-desc');
const editTodoCompletedInput = document.getElementById('edit-todo-completed');
const closeModalBtn = document.getElementById('close-modal-btn');
const cancelEditBtn = document.getElementById('cancel-edit-btn');

// 篩選按鈕元素
const filterButtons = {
    all: document.getElementById('filter-all'),
    pending: document.getElementById('filter-pending'),
    completed: document.getElementById('filter-completed')
};

// ==========================================================================
// 初始化與事件監聽 (Initialization & Event Listeners)
// ==========================================================================

document.addEventListener('DOMContentLoaded', () => {
    // 網頁載入時立刻同步雲端資料庫。
    fetchTodos();
    setupEventListeners();
});

function setupEventListeners() {
    // 註冊表單提交事件以建立新任務
    todoForm.addEventListener('submit', handleAddTodo);

    // 註冊篩選按鈕事件
    Object.keys(filterButtons).forEach(filterType => {
        filterButtons[filterType].addEventListener('click', () => {
            setFilter(filterType);
        });
    });

    // 註冊編輯彈窗關閉事件
    closeModalBtn.addEventListener('click', closeEditModal);
    cancelEditBtn.addEventListener('click', closeEditModal);
    
    // 點擊彈窗外部半透明背景時自動關閉，提升 UX 直覺性
    editModal.addEventListener('click', (e) => {
        if (e.target === editModal) {
            closeEditModal();
        }
    });

    // 註冊彈窗表單提交事件
    editForm.addEventListener('submit', handleUpdateTodoSubmit);
}

// ==========================================================================
// 資料庫 API 連線操作 (CRUD API Operations)
// ==========================================================================

/**
 * 從資料庫同步下載所有的待辦事項.
 */
async function fetchTodos() {
    showLoading(true);
    try {
        const response = await fetch(API_BASE);
        if (!response.ok) {
            throw new Error('無法取得任務清單');
        }
        allTodos = await response.json();
        renderTodoList();
        updateStats();
    } catch (error) {
        showToast(error.message, 'error');
    } finally {
        showLoading(false);
    }
}

/**
 * 處理新增任務的提交.
 */
async function handleAddTodo(e) {
    e.preventDefault();
    
    const title = todoTitleInput.value.trim();
    const description = todoDescInput.value.trim() || null;

    if (!title) return;

    try {
        const response = await fetch(API_BASE, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, description })
        });

        if (!response.ok) {
            throw new Error('新增任務失敗');
        }

        const newTodo = await response.json();
        
        // 將新建立的任務塞入記憶體陣列的首位（對應後端最新時間排序），避免重新打 API
        allTodos.unshift(newTodo);
        renderTodoList();
        updateStats();
        
        // 清空輸入框並彈出提示
        todoForm.reset();
        showToast('任務已成功建立！', 'success');
    } catch (error) {
        showToast(error.message, 'error');
    }
}

/**
 * 處理勾選狀態的即時切換.
 * @param {number} id - 待辦事項 ID
 * @param {boolean} completed - 欲更新的狀態
 */
async function handleToggleComplete(id, completed) {
    try {
        const response = await fetch(`${API_BASE}/${id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ completed })
        });

        if (!response.ok) {
            throw new Error('更新狀態失敗');
        }

        const updatedTodo = await response.json();
        
        // 更新本地記憶體中的資料
        const index = allTodos.findIndex(t => t.id === id);
        if (index !== -1) {
            allTodos[index] = updatedTodo;
        }

        renderTodoList();
        updateStats();
        
        const statusMsg = completed ? '任務已標記為完成！🎉' : '任務已重新設定為未完成';
        showToast(statusMsg, 'success');
    } catch (error) {
        showToast(error.message, 'error');
        // 若失敗，則重新渲染以回復原本的 UI 勾選外觀
        renderTodoList();
    }
}

/**
 * 打開編輯彈窗並填入原始資料.
 * @param {number} id - 待辦事項 ID
 */
function openEditModal(id) {
    const todo = allTodos.find(t => t.id === id);
    if (!todo) return;

    editTodoIdInput.value = todo.id;
    editTodoTitleInput.value = todo.title;
    editTodoDescInput.value = todo.description || '';
    editTodoCompletedInput.checked = todo.completed;

    editModal.classList.remove('hidden');
    // 重新呼叫 Lucide 轉換動態插入的關閉 icon
    lucide.createIcons();
}

function closeEditModal() {
    editModal.classList.add('hidden');
    editForm.reset();
}

/**
 * 提交編輯彈窗的更新資料.
 */
async function handleUpdateTodoSubmit(e) {
    e.preventDefault();
    
    const id = parseInt(editTodoIdInput.value);
    const title = editTodoTitleInput.value.trim();
    const description = editTodoDescInput.value.trim() || null;
    const completed = editTodoCompletedInput.checked;

    if (!title) return;

    try {
        const response = await fetch(`${API_BASE}/${id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ title, description, completed })
        });

        if (!response.ok) {
            throw new Error('更新任務內容失敗');
        }

        const updatedTodo = await response.json();
        
        // 更新本地儲存陣列中該項目的內容
        const index = allTodos.findIndex(t => t.id === id);
        if (index !== -1) {
            allTodos[index] = updatedTodo;
        }

        renderTodoList();
        updateStats();
        closeEditModal();
        showToast('任務已更新！', 'success');
    } catch (error) {
        showToast(error.message, 'error');
    }
}

/**
 * 刪除指定任務.
 * @param {number} id - 待辦事項 ID
 */
async function handleDeleteTodo(id) {
    if (!confirm('您確定要永久刪除此任務嗎？此動作將無法還原。')) {
        return;
    }

    try {
        const response = await fetch(`${API_BASE}/${id}`, {
            method: 'DELETE'
        });

        if (!response.ok) {
            throw new Error('刪除任務失敗');
        }

        // 從記憶體中過濾掉被刪除的項目，並立即渲染以加速響應
        allTodos = allTodos.filter(t => t.id !== id);
        renderTodoList();
        updateStats();
        showToast('任務已刪除！', 'success');
    } catch (error) {
        showToast(error.message, 'error');
    }
}

// ==========================================================================
// 頁面渲染與狀態呈現 (Rendering & UI State)
// ==========================================================================

/**
 * 根據當前的篩選器與任務陣列渲染畫面.
 */
function renderTodoList() {
    todoListContainer.innerHTML = '';
    
    // 根據目前的過濾條件選出要顯示的任務
    const filteredTodos = allTodos.filter(todo => {
        if (currentFilter === 'pending') return !todo.completed;
        if (currentFilter === 'completed') return todo.completed;
        return true;
    });

    // 若無任何符合的任務，則呈現空白狀態引導
    if (filteredTodos.length === 0) {
        emptyStateEl.classList.remove('hidden');
        todoListContainer.classList.add('hidden');
        return;
    }

    emptyStateEl.classList.add('hidden');
    todoListContainer.classList.remove('hidden');

    // 生成並插入 HTML 項目
    filteredTodos.forEach(todo => {
        const li = document.createElement('li');
        li.className = `todo-item ${todo.completed ? 'completed' : ''}`;
        
        // 格式化時間：在前端將資料庫的 ISO 時間解析為易讀的格式
        const dateStr = todo.created_at ? formatTime(todo.created_at) : '';

        li.innerHTML = `
            <label class="checkbox-container">
                <input type="checkbox" ${todo.completed ? 'checked' : ''} onchange="handleToggleComplete(${todo.id}, this.checked)">
                <span class="checkmark"></span>
            </label>
            <div class="todo-content">
                <h3 class="todo-item-title">${escapeHTML(todo.title)}</h3>
                ${todo.description ? `<p class="todo-item-desc">${escapeHTML(todo.description)}</p>` : ''}
                <div class="todo-meta">
                    <span class="badge ${todo.completed ? 'badge-completed' : 'badge-pending'}">
                        ${todo.completed ? '已完成' : '進行中'}
                    </span>
                    ${dateStr ? `
                        <span class="todo-time">
                            <i data-lucide="clock" class="time-icon"></i>
                            <span>${dateStr}</span>
                        </span>
                    ` : ''}
                </div>
            </div>
            <div class="todo-actions">
                <button onclick="openEditModal(${todo.id})" class="action-btn" aria-label="編輯項目">
                    <i data-lucide="edit-3" class="action-icon"></i>
                </button>
                <button onclick="handleDeleteTodo(${todo.id})" class="action-btn action-btn-danger" aria-label="刪除項目">
                    <i data-lucide="trash-2" class="action-icon"></i>
                </button>
            </div>
        `;
        todoListContainer.appendChild(li);
    });

    // 每次動態生成 HTML 內容後，皆須呼叫 Lucide 重新轉換圖示，使 SVG 圖示能正確渲染
    lucide.createIcons();
}

/**
 * 更新進度條與統計看板.
 */
function updateStats() {
    const total = allTodos.length;
    const completed = allTodos.filter(t => t.completed).length;
    
    // 更新數值文字
    statsCounterEl.textContent = `${completed} / ${total}`;
    
    // 計算進度百分比，若無任務則設為 0 以避免產生 Division by Zero 錯誤
    const percentage = total > 0 ? Math.round((completed / total) * 100) : 0;
    progressBarEl.style.width = `${percentage}%`;
}

/**
 * 切換過濾篩選器.
 * @param {string} filterType - 'all', 'pending', or 'completed'
 */
function setFilter(filterType) {
    currentFilter = filterType;
    
    // 更新按鈕 active 樣式
    Object.keys(filterButtons).forEach(key => {
        if (key === filterType) {
            filterButtons[key].classList.add('active');
        } else {
            filterButtons[key].classList.remove('active');
        }
    });

    renderTodoList();
}

function showLoading(isLoading) {
    if (isLoading) {
        loadingStateEl.classList.remove('hidden');
    } else {
        loadingStateEl.classList.add('hidden');
    }
}

// ==========================================================================
// 輔助工具函式 (Utility Functions)
// ==========================================================================

/**
 * 防禦 XSS 攻擊 - 跳脫 HTML 敏感字元.
 * 由於在此使用 Vanilla JS 操作 innerHTML，必須對外部使用者輸入進行跳脫以防範注入攻擊。
 */
function escapeHTML(str) {
    if (!str) return '';
    return str.replace(/[&<>'"]/g, 
        tag => ({
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            "'": '&#39;',
            '"': '&quot;'
        }[tag] || tag)
    );
}

/**
 * 將 ISO-8601 時間字串格式化為簡潔的時間表示。
 * @param {string} isoString
 */
function formatTime(isoString) {
    try {
        const date = new Date(isoString);
        return date.toLocaleDateString('zh-TW', {
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    } catch (e) {
        return '';
    }
}

/**
 * 渲染 Toast 提示訊息系統.
 * @param {string} message - 顯示訊息
 * @param {string} type - 'success' | 'error'
 */
function showToast(message, type = 'success') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    
    const iconName = type === 'success' ? 'check-circle' : 'alert-circle';
    
    toast.innerHTML = `
        <i data-lucide="${iconName}"></i>
        <span class="toast-message">${escapeHTML(message)}</span>
    `;
    
    container.appendChild(toast);
    lucide.createIcons();

    // 於 3.5 秒後執行漸隱動畫，隨後從 DOM 中完全移除，避免佔用記憶體與渲染空間
    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateX(50px)';
        setTimeout(() => {
            toast.remove();
        }, 300);
    }, 3500);
}
