// State
let currentPage = 0;
let currentLimit = 50;
let totalLogs = 0;
let currentFilters = {
    ip: '',
    startDate: '',
    endDate: '',
    status: ''
};

function showError(message) {
    const errorPopup = document.getElementById('errorPopup');
    const errorMessage = document.getElementById('errorMessage');
    errorMessage.textContent = message;
    errorPopup.style.display = 'block';
    setTimeout(() => {
        errorPopup.style.display = 'none';
    }, 5000);
}

document.querySelector('.error-close')?.addEventListener('click', () => {
    document.getElementById('errorPopup').style.display = 'none';
});

async function fetchAPI(url, options = {}) {
    try {
        const response = await fetch(url, options);
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }
        return await response.json();
    } catch (error) {
        showError(`API Error: ${error.message}`);
        throw error;
    }
}

async function loadStats() {
    try {
        const stats = await fetchAPI('/api/stats');
        document.getElementById('totalRequests').textContent = stats.total_requests || 0;
        document.getElementById('uniqueIps').textContent = stats.unique_ips || 0;
        document.getElementById('avgBytes').textContent = Math.round(stats.average_bytes_sent) || 0;
    } catch (error) {
        console.error('Failed to load stats:', error);
    }
}

async function loadLogs() {
    const params = new URLSearchParams({
        limit: currentLimit,
        offset: currentPage * currentLimit
    });

    if (currentFilters.ip) params.append('ip_address', currentFilters.ip);
    if (currentFilters.startDate) params.append('start_date', new Date(currentFilters.startDate).toISOString());
    if (currentFilters.endDate) params.append('end_date', new Date(currentFilters.endDate).toISOString());
    if (currentFilters.status) params.append('status_code', currentFilters.status);

    try {
        const data = await fetchAPI(`/api/logs?${params}`);
        totalLogs = data.total;
        renderLogs(data.logs);
        updatePagination();
    } catch (error) {
        console.error('Failed to load logs:', error);
    }
}

function renderLogs(logs) {
    const container = document.getElementById('logs-container');
    if (!logs || !logs.length) {
        container.innerHTML = '<div style="padding: 20px; text-align: center;">Нет записей</div>';
        return;
    }

    container.innerHTML = logs.map(log => `
        <div class="log-entry">
            <span class="log-ip">${escapeHtml(log.ip_address)}</span>
            <span> ${escapeHtml(log.request_method)} ${escapeHtml(log.request_url)}</span>
            <span class="log-status status-${Math.floor(log.status_code / 100)}xx">${log.status_code}</span>
            <span style="float: right;">${new Date(log.timestamp).toLocaleString()}</span>
            <div style="font-size: 11px; color: #888; margin-top: 5px;">
                📦 ${formatBytes(log.bytes_sent)} | 🔗 ${escapeHtml(log.referer || '-')}
            </div>
        </div>
    `).join('');
}

function formatBytes(bytes) {
    if (!bytes || bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function escapeHtml(str) {
    if (!str) return '';
    return str.replace(/[&<>]/g, function (m) {
        if (m === '&') return '&amp;';
        if (m === '<') return '&lt;';
        if (m === '>') return '&gt;';
        return m;
    });
}

function updatePagination() {
    const pageInfo = document.getElementById('pageInfo');
    const totalPages = Math.ceil(totalLogs / currentLimit);
    pageInfo.textContent = `Страница ${currentPage + 1} из ${totalPages || 1}`;
    document.getElementById('prevPage').disabled = currentPage === 0;
    document.getElementById('nextPage').disabled = currentPage >= totalPages - 1;
}

async function loadGroupedByIP() {
    try {
        const data = await fetchAPI('/api/logs/grouped/ip');
        const container = document.getElementById('grouped-content');
        if (!data || !data.length) {
            container.innerHTML = '<div style="padding:20px;text-align:center;">Нет данных</div>';
            return;
        }
        container.innerHTML = `
            <table>
                <thead>
                    <tr><th>IP-адрес</th><th>Количество</th><th>Первое обращение</th><th>Последнее обращение</th></tr>
                </thead>
                <tbody>
                    ${data.map(item => `
                        <tr>
                            <td>${escapeHtml(item.ip_address)}</td>
                            <td>${item.count}</td>
                            <td>${new Date(item.first_seen).toLocaleString()}</td>
                            <td>${new Date(item.last_seen).toLocaleString()}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
    } catch (error) {
        console.error('Failed to load grouped IP data:', error);
    }
}

async function loadGroupedByDate() {
    const startDate = currentFilters.startDate;
    const endDate = currentFilters.endDate;
    let url = '/api/logs/grouped/date';
    const params = new URLSearchParams();
    if (startDate) params.append('start_date', new Date(startDate).toISOString());
    if (endDate) params.append('end_date', new Date(endDate).toISOString());
    if (params.toString()) url += `?${params}`;

    try {
        const data = await fetchAPI(url);
        const container = document.getElementById('grouped-content');
        if (!data || !data.length) {
            container.innerHTML = '<div style="padding:20px;text-align:center;">Нет данных</div>';
            return;
        }
        container.innerHTML = `
            <table>
                <thead><tr><th>Дата</th><th>Количество запросов</th></tr></thead>
                <tbody>
                    ${data.map(item => `
                        <tr><td>${item.date}</td><td>${item.count}</td></tr>
                    `).join('')}
                </tbody>
            </table>
        `;
    } catch (error) {
        console.error('Failed to load grouped date data:', error);
    }
}

async function loadURLs(keyword = '') {
    try {
        const data = await fetchAPI('/api/urls');
        let filteredUrls = data;
        if (keyword) {
            filteredUrls = data.filter(item => item.url.toLowerCase().includes(keyword.toLowerCase()));
        }

        const container = document.getElementById('urls-list');
        if (!filteredUrls || !filteredUrls.length) {
            container.innerHTML = '<div style="padding:20px;text-align:center;">URL-адреса не найдены</div>';
            return;
        }

        container.innerHTML = filteredUrls.map(item => `
            <div class="url-item" data-url="${escapeHtml(item.url)}">
                <strong>${escapeHtml(item.url)}</strong>
                <span style="float:right;">📊 ${item.count} запросов</span>
            </div>
        `).join('');

        document.querySelectorAll('.url-item').forEach(el => {
            el.addEventListener('click', () => {
                document.querySelectorAll('.url-item').forEach(i => i.classList.remove('selected'));
                el.classList.add('selected');
                const url = el.dataset.url;
                showError(`Выбран URL: ${url}\nТеперь вы можете фильтровать логи по этому URL в запросе к базе данных`);
            });
        });
    } catch (error) {
        console.error('Failed to load URLs:', error);
    }
}

async function exportToJSON() {
    const progressBar = document.getElementById('exportProgress');
    const progressFill = progressBar.querySelector('.progress-fill');
    const progressText = progressBar.querySelector('.progress-text');

    progressBar.style.display = 'block';
    progressFill.style.width = '0%';
    progressText.textContent = '0%';

    let progress = 0;
    const interval = setInterval(() => {
        progress += 10;
        if (progress <= 90) {
            progressFill.style.width = `${progress}%`;
            progressText.textContent = `${progress}%`;
        }
    }, 200);

    try {
        const params = new URLSearchParams({ limit: 10000 });
        if (currentFilters.startDate) params.append('start_date', new Date(currentFilters.startDate).toISOString());
        if (currentFilters.endDate) params.append('end_date', new Date(currentFilters.endDate).toISOString());

        const data = await fetchAPI(`/api/logs/export/json?${params}`);

        clearInterval(interval);
        progressFill.style.width = '100%';
        progressText.textContent = '100%';

        setTimeout(() => {
            progressBar.style.display = 'none';
        }, 1000);

        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `apache_logs_${new Date().toISOString().slice(0, 19)}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);

        showError(`✅ Экспортировано ${data.length} записей`);
    } catch (error) {
        clearInterval(interval);
        progressBar.style.display = 'none';
        showError(`Ошибка экспорта: ${error.message}`);
    }
}

async function parseLogs() {
    const parseBtn = document.getElementById('parseBtn');
    parseBtn.disabled = true;
    parseBtn.textContent = '🔄 Разбор...';

    try {
        const result = await fetchAPI('/api/parse', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ force: true })
        });
        showError(`✅ Разбор логов запущен! ${result.message || ''}`);
        setTimeout(() => {
            loadStats();
            loadLogs();
        }, 3000);
    } catch (error) {
        showError(`Ошибка разбора: ${error.message}`);
    } finally {
        parseBtn.disabled = false;
        parseBtn.textContent = '📂 Разобрать логи сейчас';
    }
}

document.addEventListener('DOMContentLoaded', () => {
    loadStats();
    loadLogs();
    loadGroupedByIP();
    loadURLs();

    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            const tab = btn.dataset.tab;
            if (tab === 'by-ip') loadGroupedByIP();
            else if (tab === 'by-date') loadGroupedByDate();
        });
    });

    document.getElementById('applyFiltersBtn').addEventListener('click', () => {
        currentFilters.ip = document.getElementById('filterIp').value;
        currentFilters.startDate = document.getElementById('filterStartDate').value;
        currentFilters.endDate = document.getElementById('filterEndDate').value;
        currentFilters.status = document.getElementById('filterStatus').value;
        currentPage = 0;
        loadLogs();
        loadGroupedByDate();
    });

    document.getElementById('searchUrlBtn').addEventListener('click', () => {
        const keyword = document.getElementById('urlKeyword').value;
        loadURLs(keyword);
    });

    document.getElementById('parseBtn').addEventListener('click', parseLogs);
    document.getElementById('refreshBtn').addEventListener('click', () => {
        loadStats();
        loadLogs();
        loadURLs();
        loadGroupedByIP();
    });
    document.getElementById('exportJsonBtn').addEventListener('click', exportToJSON);

    document.getElementById('prevPage').addEventListener('click', () => {
        if (currentPage > 0) {
            currentPage--;
            loadLogs();
        }
    });
    document.getElementById('nextPage').addEventListener('click', () => {
        if ((currentPage + 1) * currentLimit < totalLogs) {
            currentPage++;
            loadLogs();
        }
    });
});