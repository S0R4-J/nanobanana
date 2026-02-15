// ── NanoBanano Mini App JS ──────────────────────────────────
const tg = window.Telegram?.WebApp;

// Инициализация Telegram WebApp
if (tg) {
    tg.ready();
    tg.expand();
    tg.setHeaderColor('#0f0f1a');
    tg.setBackgroundColor('#0f0f1a');
}

// Получаем ID пользователя из Telegram
function getUserId() {
    if (tg && tg.initDataUnsafe && tg.initDataUnsafe.user) {
        return tg.initDataUnsafe.user.id;
    }
    // Fallback для тестирования
    return null;
}

// ── API ──────────────────────────────────────────────────────
async function fetchAPI(endpoint) {
    try {
        const response = await fetch(endpoint);
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        return null;
    }
}

// ── Форматирование даты ──────────────────────────────────────
function formatDate(isoString) {
    if (!isoString) return '—';
    const d = new Date(isoString);
    return d.toLocaleDateString('ru-RU', {
        day: '2-digit',
        month: '2-digit',
        year: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
    });
}

function formatNumber(n) {
    if (n >= 1000000) return (n / 1000000).toFixed(1) + 'M';
    if (n >= 1000) return (n / 1000).toFixed(1) + 'K';
    return n.toString();
}

// ── Загрузка профиля пользователя ────────────────────────────
async function loadUserProfile() {
    const userId = getUserId();
    if (!userId) {
        showError('Не удалось определить пользователя');
        return;
    }

    const user = await fetchAPI(`/api/user/${userId}`);
    if (!user || user.error) {
        showError('Пользователь не найден');
        return;
    }

    // Рендерим профиль
    renderUserProfile(user);

    // Загружаем историю генераций
    const gens = await fetchAPI(`/api/user/${userId}/generations?per_page=10`);
    if (gens) renderGenerations(gens);
}

function renderUserProfile(user) {
    const container = document.getElementById('profile-section');
    if (!container) return;

    const initial = (user.first_name || user.username || '?')[0].toUpperCase();
    const premiumBadge = user.is_premium
        ? `<span class="premium-badge">🌟 Premium</span>`
        : `<span class="premium-badge inactive">Без подписки</span>`;
    const premiumUntil = user.is_premium && user.premium_until
        ? `<div style="font-size:12px;color:var(--text-secondary);margin-top:4px">До ${formatDate(user.premium_until)}</div>`
        : '';

    container.innerHTML = `
        <div class="user-info">
            <div class="user-avatar">${initial}</div>
            <div class="user-details">
                <h2>${user.first_name || user.username || 'Пользователь'}</h2>
                <div class="user-id">ID: ${user.telegram_id}</div>
                ${premiumBadge}
                ${premiumUntil}
            </div>
        </div>
        <div class="stats-grid">
            <div class="stat-item">
                <div class="stat-value">${formatNumber(user.balance)}</div>
                <div class="stat-label">Баланс</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">${formatNumber(user.total_generations)}</div>
                <div class="stat-label">Генераций</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">${formatNumber(user.total_spent_stars)}</div>
                <div class="stat-label">⭐ Потрачено</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">${formatDate(user.created_at).split(',')[0]}</div>
                <div class="stat-label">Регистрация</div>
            </div>
        </div>
    `;
}

function renderGenerations(data) {
    const container = document.getElementById('generations-section');
    if (!container) return;

    if (!data.items || data.items.length === 0) {
        container.innerHTML = `
            <div class="card-title">История генераций</div>
            <div class="empty-state">
                <div class="emoji">🎨</div>
                <p>Пока нет генераций.<br>Отправьте описание боту!</p>
            </div>
        `;
        return;
    }

    let html = `<div class="card-title">Последние генерации (${data.total})</div><ul class="gen-list">`;
    for (const gen of data.items) {
        html += `
            <li class="gen-item">
                <span class="gen-icon">🖼</span>
                <span class="gen-prompt">${escapeHtml(gen.prompt)}</span>
                <span class="gen-date">${formatDate(gen.created_at)}</span>
            </li>
        `;
    }
    html += '</ul>';
    container.innerHTML = html;
}

// ── Загрузка статистики для админки ──────────────────────────
async function loadAdminStats() {
    const stats = await fetchAPI('/api/admin/stats');
    if (!stats) {
        showError('Ошибка загрузки статистики');
        return;
    }
    renderAdminStats(stats);

    const users = await fetchAPI('/api/admin/users?per_page=30');
    if (users) renderAdminUsers(users);
}

function renderAdminStats(stats) {
    const container = document.getElementById('admin-stats');
    if (!container) return;

    container.innerHTML = `
        <div class="stats-grid">
            <div class="stat-item">
                <div class="stat-value">${formatNumber(stats.users)}</div>
                <div class="stat-label">👥 Пользователей</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">${formatNumber(stats.premium_users)}</div>
                <div class="stat-label">🌟 Premium</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">${formatNumber(stats.generations)}</div>
                <div class="stat-label">🎨 Генераций</div>
            </div>
            <div class="stat-item">
                <div class="stat-value">${formatNumber(stats.total_stars)}</div>
                <div class="stat-label">⭐ Доход</div>
            </div>
        </div>
    `;
}

function renderAdminUsers(data) {
    const container = document.getElementById('admin-users');
    if (!container) return;

    if (!data.items || data.items.length === 0) {
        container.innerHTML = '<div class="empty-state"><p>Нет пользователей</p></div>';
        return;
    }

    let html = `
        <div class="card-title">Пользователи (${data.total})</div>
        <div style="overflow-x: auto">
        <table class="users-table">
            <thead>
                <tr>
                    <th>ID</th>
                    <th>Имя</th>
                    <th>💰</th>
                    <th>🎨</th>
                    <th>🌟</th>
                </tr>
            </thead>
            <tbody>
    `;

    for (const u of data.items) {
        const premium = u.is_premium ? '✅' : '';
        html += `
            <tr>
                <td><code>${u.telegram_id}</code></td>
                <td>${escapeHtml(u.first_name || u.username || '—')}</td>
                <td>${u.balance}</td>
                <td>${u.total_generations}</td>
                <td>${premium}</td>
            </tr>
        `;
    }

    html += '</tbody></table></div>';
    container.innerHTML = html;
}

// ── Утилиты ──────────────────────────────────────────────────
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function showError(message) {
    const main = document.querySelector('.container') || document.body;
    main.innerHTML = `
        <div class="empty-state">
            <div class="emoji">😔</div>
            <p>${message}</p>
        </div>
    `;
}

function showLoader(container) {
    if (!container) return;
    container.innerHTML = '<div class="loader"><div class="spinner"></div></div>';
}
