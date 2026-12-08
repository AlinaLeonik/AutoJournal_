// ==========================================
// 1. БАЗОВЫЙ КАРКАС (E1)
// ==========================================

// Переключение экранов
document.querySelectorAll('.nav-item').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));

        btn.classList.add('active');
        const screenId = btn.getAttribute('data-screen');
        document.getElementById('screen-' + screenId).classList.add('active');
    });
});

// Шторка (Bottom Sheet)
const overlay = document.getElementById('overlay');
const sheet = document.getElementById('sheet');

function openSheet() {
    overlay.classList.add('active');
    sheet.classList.add('active');
}

function closeSheet() {
    overlay.classList.remove('active');
    sheet.classList.remove('active');
}

// Кнопка "+"
document.getElementById('btn-add').addEventListener('click', () => {
    const form = document.getElementById('form-add-record');
    if (form) {
        form.reset();
        form.elements.date.value = new Date().toISOString().slice(0, 10);
        updateFormFields();
    }
    openSheet();
});

// Переключение темы
function toggleTheme() {
    const html = document.documentElement;
    const currentTheme = html.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    
    html.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    showToast(`Тема изменена на ${newTheme === 'dark' ? 'тёмную' : 'светлую'}`);
}

// Загрузка темы при старте
const savedTheme = localStorage.getItem('theme') || 'dark';
document.documentElement.setAttribute('data-theme', savedTheme);

// Toast уведомления
function showToast(message) {
    const container = document.getElementById('toasts');
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.textContent = message;
    
    container.appendChild(toast);
    
    setTimeout(() => {
        toast.remove();
    }, 3000);
}


// ==========================================
// 2. ЭКРАН "ЗАПИСИ" (E3)
// ==========================================

const recordsList = document.getElementById('records-list');
let currentFilter = 'all';

async function loadRecords(type = 'all') {
    recordsList.innerHTML = '<p class="loading">Загрузка...</p>';
    try {
        const resp = await api(`/api/records/?type=${type}&limit=50&offset=0`);
        if (!resp.ok) throw new Error('Ошибка загрузки');
        renderRecords(resp.data);
    } catch (err) {
        recordsList.innerHTML = `<p class="error">Не удалось загрузить записи: ${err.message}</p>`;
    }
}

function renderRecords(records) {
    recordsList.innerHTML = '';
    if (records.length === 0) {
        recordsList.innerHTML = '<p class="empty">Нет записей. Добавьте первую!</p>';
        return;
    }

    records.forEach(r => {
        const typeTitles = {
            'fuel': 'Заправка', 'service': 'ТО', 'ins': 'Страховка',
            'tax': 'Налог', 'tires': 'Шины', 'other': 'Другое'
        };
        
        const d = new Date(r.date);
        const dateStr = d.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric' });

        let meta = dateStr;
        if (r.mileage) meta += ` • ${r.mileage} км`;
        if (r.liters) meta += ` • ${r.liters} л`;

        const card = document.createElement('div');
        card.className = 'record-card';
        card.innerHTML = `
            <div class="record-info">
                <span class="record-title">${typeTitles[r.type] || r.type} ${r.has_receipt ? '📎' : ''}</span>
                <span class="record-meta">${meta}</span>
            </div>
            <div class="record-amount">${r.cost ? r.cost + ' BYN' : ''}</div>
        `;
        recordsList.appendChild(card);
    });
}

document.querySelectorAll('#record-filters .chip').forEach(chip => {
    chip.addEventListener('click', (e) => {
        document.querySelectorAll('#record-filters .chip').forEach(c => c.classList.remove('active'));
        e.target.classList.add('active');
        currentFilter = e.target.dataset.type;
        loadRecords(currentFilter);
    });
});

document.querySelector('[data-screen="records"]').addEventListener('click', () => {
    loadRecords(currentFilter);
});


// ==========================================
// 3. УМНАЯ ФОРМА ДОБАВЛЕНИЯ
// ==========================================

const formType = document.getElementById('form-type');
const fieldService = document.getElementById('field-service');
const fieldFuel = document.getElementById('field-fuel');
const fieldValidUntil = document.getElementById('field-valid-until');

function updateFormFields() {
    if (!formType) return;
    const type = formType.value;
    
    fieldService.style.display = 'none';
    fieldFuel.style.display = 'none';
    fieldValidUntil.style.display = 'none';

    if (type === 'fuel') {
        fieldFuel.style.display = 'flex';
    } else if (type === 'service') {
        fieldService.style.display = 'block';
    } else if (type === 'ins' || type === 'tax') {
        fieldValidUntil.style.display = 'block';
    }
}

if (formType) {
    formType.addEventListener('change', updateFormFields);
    updateFormFields();

    document.getElementById('form-add-record').addEventListener('submit', async (e) => {
        e.preventDefault();
        const form = e.target;
        const btn = form.querySelector('button[type="submit"]');
        btn.disabled = true;

        const type = form.elements.type.value;
        const formData = new FormData();
        formData.append('date', form.elements.date.value || new Date().toISOString().slice(0, 10));
        
        if (form.elements.cost.value) formData.append('cost', form.elements.cost.value);
        if (form.elements.mileage.value) formData.append('mileage', form.elements.mileage.value);
        
        if (form.elements.description.value) {
            if (type === 'service') formData.append('work_type', form.elements.description.value);
            else if (type === 'fuel') formData.append('fuel_type', form.elements.description.value);
            else formData.append('description', form.elements.description.value);
        }

        if (type === 'fuel' && form.elements.liters.value) formData.append('liters', form.elements.liters.value);
        if ((type === 'ins' || type === 'tax') && form.elements.valid_until.value) formData.append('valid_until', form.elements.valid_until.value);
        
        if (form.elements.receipt.files[0]) {
            formData.append('receipt', form.elements.receipt.files[0]);
        }

        let url = '/api/expenses/';
        if (type === 'fuel') url = '/api/refuelings/';
        if (type === 'service') url = '/api/service-records/';
        
        if (['ins', 'tax', 'tires', 'other'].includes(type)) {
            formData.append('category', type);
        }

        try {
            const token = Auth.getAccess();
            const resp = await fetch(url, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${token}` },
                body: formData
            });

            if (resp.ok) {
                showToast('Запись добавлена!');
                closeSheet();
                form.reset();
                updateFormFields();
                loadRecords(currentFilter);
            } else {
                const err = await resp.json();
                const errMsg = Object.values(err).flat().join(', ');
                showToast('Ошибка: ' + (errMsg || 'Не удалось сохранить'));
            }
        } catch (err) {
            showToast('Ошибка сети');
        } finally {
            btn.disabled = false;
        }
    });
}


// ==========================================
// 4. ЭКРАН "АНАЛИТИКА" (E4)
// ==========================================

document.querySelector('[data-screen="analytics"]').addEventListener('click', () => {
    loadAnalytics();
});

async function loadAnalytics() {
    try {
        const resp = await api('/api/analytics/');
        if (!resp.ok) throw new Error('Ошибка загрузки');
        
        const data = resp.data;

        // 1. Заполняем карточки
        document.getElementById('stat-total').textContent = (data.totals.total || 0) + ' BYN';
        document.getElementById('stat-cost-km').textContent = data.totals.cost_per_km ? data.totals.cost_per_km + ' BYN/км' : '—';
        document.getElementById('stat-avg-consumption').textContent = data.totals.avg_consumption ? data.totals.avg_consumption + ' л/100км' : '—';

        // 2. Рисуем график
        renderChart(data.months);

        // 3. Рисуем категории
        renderCategories(data.year.categories);

    } catch (err) {
        console.error(err);
        document.getElementById('chart-container').innerHTML = '<p class="error">Ошибка загрузки</p>';
    }
}

function renderChart(months) {
    const container = document.getElementById('chart-container');
    if (!months || months.length === 0) {
        container.innerHTML = '<p>Нет данных</p>';
        return;
    }

    const maxTotal = Math.max(...months.map(m => parseFloat(m.total)));
    const chartHeight = 150;
    const barWidth = 30;
    const gap = 20;
    const width = months.length * (barWidth + gap);

    let svg = `<svg width="100%" height="200" viewBox="0 0 ${width} 200" preserveAspectRatio="xMidYMid meet">`;

    months.forEach((m, i) => {
        const val = parseFloat(m.total);
        const height = maxTotal > 0 ? (val / maxTotal) * chartHeight : 0;
        const x = i * (barWidth + gap) + gap;
        const y = 170 - height;
        const monthName = m.month.split('-')[1];

        svg += `<rect x="${x}" y="${y}" width="${barWidth}" height="${height}" fill="var(--primary)" rx="4" />`;
        
        if (val > 0) {
            svg += `<text x="${x + barWidth/2}" y="${y - 5}" text-anchor="middle" fill="var(--text-muted)" font-size="10">${Math.round(val)}</text>`;
        }
        
        svg += `<text x="${x + barWidth/2}" y="190" text-anchor="middle" fill="var(--text-muted)" font-size="12">${monthName}</text>`;
    });

    svg += `</svg>`;
    container.innerHTML = svg;
}

function renderCategories(categories) {
    const container = document.getElementById('categories-container');
    container.innerHTML = '';

    const activeCats = categories.filter(c => parseFloat(c.sum) > 0);

    if (activeCats.length === 0) {
        container.innerHTML = '<p>Нет расходов за период</p>';
        return;
    }

    activeCats.forEach(cat => {
        const div = document.createElement('div');
        div.style.marginBottom = '15px';
        
        div.innerHTML = `
            <div style="display: flex; justify-content: space-between; font-size: 14px; margin-bottom: 5px;">
                <span>${cat.name}</span>
                <span>${cat.sum} BYN (${cat.percent}%)</span>
            </div>
            <div style="width: 100%; height: 8px; background: var(--bg); border-radius: 4px; overflow: hidden;">
                <div style="width: ${cat.percent}%; height: 100%; background: var(--primary); border-radius: 4px;"></div>
            </div>
        `;
        container.appendChild(div);
    });
}