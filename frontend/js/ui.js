// ==========================================
// 1. БАЗОВЫЙ КАРКАС (E1)
// ==========================================

document.querySelectorAll('.nav-item').forEach(btn => {
    btn.addEventListener('click', () => {
        document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));

        btn.classList.add('active');
        const screenId = btn.getAttribute('data-screen');
        document.getElementById('screen-' + screenId).classList.add('active');
    });
});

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

document.getElementById('btn-add').addEventListener('click', () => {
    editingRecord = null;

    const form = document.getElementById('form-add-record');

    if (form) {
        form.reset();
        form.elements.type.disabled = false;
        form.elements.date.value = new Date().toISOString().slice(0, 10);

        const title = sheet.querySelector('h3');
        if (title) title.textContent = 'Новая запись';

        const submitButton = form.querySelector('button[type="submit"]');
        if (submitButton) submitButton.textContent = 'Сохранить';

        updateFormFields();
    }

    openSheet();
});

function toggleTheme() {
    const html = document.documentElement;
    const currentTheme = html.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    html.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    showToast(`Тема изменена на ${newTheme === 'dark' ? 'тёмную' : 'светлую'}`);
}

const savedTheme = localStorage.getItem('theme') === 'light' ? 'light' : 'dark';
document.documentElement.setAttribute('data-theme', savedTheme);

function showToast(message) {
    const container = document.getElementById('toasts');
    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => { toast.remove(); }, 3000);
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
        recordsList.innerHTML =
            '<p class="empty">Нет записей. Добавьте первую!</p>';
        return;
    }

    const typeTitles = {
        fuel: 'Заправка',
        service: 'ТО',
        ins: 'Страховка',
        tax: 'Налог',
        tires: 'Шины',
        other: 'Другое'
    };

    records.forEach(r => {
        const d = new Date(r.date + 'T00:00:00');
        const dateStr = d.toLocaleDateString('ru-RU');

        let meta = dateStr;
        if (r.mileage) meta += ` • ${r.mileage} км`;
        if (r.liters) meta += ` • ${r.liters} л`;

        const card = document.createElement('div');
        card.className = 'record-card';

        const info = document.createElement('div');
        info.className = 'record-info';

        const title = document.createElement('span');
        title.className = 'record-title';
        title.textContent =
            `${typeTitles[r.type] || r.type} ${r.has_receipt ? '📎' : ''}`;

        const details = document.createElement('span');
        details.className = 'record-meta';
        details.textContent = meta;

        info.append(title, details);

        const amount = document.createElement('div');
        amount.className = 'record-amount';
        amount.textContent = r.cost ? `${r.cost} BYN` : '';

        const actions = document.createElement('div');
        actions.className = 'record-actions';

        const editButton = document.createElement('button');
        editButton.className = 'record-icon-btn edit-btn';
        editButton.type = 'button';
        editButton.title = 'Изменить';
        editButton.setAttribute('aria-label', 'Изменить запись');
        editButton.innerHTML = `
            <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M12 20h9"/>
                <path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L8 18l-4 1 1-4Z"/>
            </svg>
        `;
        editButton.addEventListener('click', () => {
            editRecord(r);
        });

        const deleteButton = document.createElement('button');
        deleteButton.className = 'record-icon-btn delete-btn';
        deleteButton.type = 'button';
        deleteButton.title = 'Удалить';
        deleteButton.setAttribute('aria-label', 'Удалить запись');
        deleteButton.innerHTML = `
            <svg viewBox="0 0 24 24" aria-hidden="true">
                <path d="M3 6h18"/>
                <path d="M8 6V4h8v2"/>
                <path d="m19 6-1 14H6L5 6"/>
                <path d="M10 11v5M14 11v5"/>
            </svg>
        `;
        deleteButton.addEventListener('click', () => {
            confirmDelete(r.type, r.id, r.title);
        });

        actions.append(editButton, deleteButton);
        card.append(info, amount, actions);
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
let editingRecord = null;

function updateFormFields() {
    if (!formType) return;
    const type = formType.value;
    fieldService.style.display = 'none';
    fieldFuel.style.display = 'none';
    fieldValidUntil.style.display = 'none';

    if (type === 'fuel') fieldFuel.style.display = 'flex';
    else if (type === 'service') fieldService.style.display = 'block';
    else if (type === 'ins' || type === 'tax') fieldValidUntil.style.display = 'block';
}

if (formType) {
    formType.addEventListener('change', updateFormFields);
    updateFormFields();

    
    document.getElementById('form-add-record').addEventListener('submit', async (e) => {
        e.preventDefault();

        const form = e.target;
        const btn = form.querySelector('button[type="submit"]');
        btn.disabled = true;

        const type = editingRecord ? editingRecord.type : form.elements.type.value;

        const formData = new FormData();

        formData.append('date', form.elements.date.value);

        if (form.elements.cost.value) {
            formData.append('cost', form.elements.cost.value);
        }

        if (form.elements.mileage.value) {
            formData.append('mileage', form.elements.mileage.value);
        }

        const description = form.elements.description.value;

        if (description) {
            if (type === 'service') {
                formData.append('work_type', description);
            } else if (type === 'fuel') {
                formData.append('fuel_type', description);
            } else {
                formData.append('description', description);
            }
        }

        if (type === 'fuel' && form.elements.liters.value) {
            formData.append('liters', form.elements.liters.value);
        }

        if ((type === 'ins' || type === 'tax') &&
            form.elements.valid_until.value) {
            formData.append('valid_until', form.elements.valid_until.value);
        }

        if (form.elements.receipt.files[0]) {
            formData.append('receipt', form.elements.receipt.files[0]);
        }

        let url = '/api/expenses/';

        if (type === 'fuel') {
            url = '/api/refuelings/';
        } else if (type === 'service') {
            url = '/api/service-records/';
        } else {
            formData.append('category', type);
        }

        const isEditing = editingRecord !== null;

        if (isEditing) {
            url += `${editingRecord.id}/`;
        }

        try {
            const token = Auth.getAccess();

            const resp = await fetch(url, {
                method: isEditing ? 'PATCH' : 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`
                },
                body: formData
            });

            if (resp.ok) {
                showToast(isEditing
                    ? 'Запись успешно изменена!'
                    : 'Запись добавлена!'
                );

                editingRecord = null;
                form.elements.type.disabled = false;

                closeSheet();
                form.reset();
                updateFormFields();

                const title = sheet.querySelector('h3');
                if (title) title.textContent = 'Новая запись';

                btn.textContent = 'Сохранить';

                loadRecords(currentFilter);

            } else {
                const err = await resp.json();
                const errMsg = Object.entries(err)
                    .map(([key, value]) =>
                        `${key}: ${Array.isArray(value) ? value.join(', ') : value}`
                    )
                    .join('; ');

                showToast('Ошибка: ' + errMsg);
                console.error('Ошибка сохранения:', err);
            }

        } catch (err) {
            console.error(err);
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

        document.getElementById('stat-total').textContent = (data.totals.total || 0) + ' BYN';
        document.getElementById('stat-cost-km').textContent = data.totals.cost_per_km ? data.totals.cost_per_km + ' BYN/км' : '—';
        document.getElementById('stat-avg-consumption').textContent = data.totals.avg_consumption ? data.totals.avg_consumption + ' л/100км' : '—';

        renderChart(data.months);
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


// ==========================================
// 5. ОТЧЕТ ДЛЯ ПРОДАЖИ (E6)
// ==========================================

const saleOverlay = document.getElementById('sale-overlay');
const saleSheet = document.getElementById('sale-sheet');

function openSaleReport() {
    saleOverlay.classList.add('active');
    saleSheet.classList.add('active');
    loadSaleReport();
}

function closeSaleReport() {
    saleOverlay.classList.remove('active');
    saleSheet.classList.remove('active');
}

document.querySelectorAll('.sale-cat').forEach(cb => {
    cb.addEventListener('change', loadSaleReport);
});

async function loadSaleReport() {
    const content = document.getElementById('sale-report-content');
    content.innerHTML = '<p class="loading">Формируем отчёт...</p>';

    const selectedCats = Array.from(document.querySelectorAll('.sale-cat:checked')).map(cb => cb.value);
    if (selectedCats.length === 0) {
        content.innerHTML = '<p>Выберите хотя бы одну категорию</p>';
        return;
    }

    try {
        const catsStr = selectedCats.join(',');
        const resp = await api(`/api/reports/sale/?categories=${catsStr}`);
        if (!resp.ok) throw new Error('Ошибка загрузки');
        
        const data = resp.data;
        const car = data.car;
        const stats = data.stats;
        const rows = data.rows;

        let html = `
            <div style="text-align: center; margin-bottom: 15px;">
                <h2 style="margin: 0;">${car.brand} ${car.model}, ${car.year}</h2>
                <p style="margin: 5px 0; color: var(--text-muted);">${car.plate ? 'Госномер: ' + car.plate : ''} ${car.vin ? '| VIN: ' + car.vin : ''}</p>
                <p style="margin: 5px 0;"><strong>Пробег: ${car.mileage} км</strong></p>
            </div>
            
            <div style="display: flex; justify-content: space-between; border-top: 1px solid var(--border); border-bottom: 1px solid var(--border); padding: 10px 0; margin-bottom: 15px; font-size: 14px;">
                <span>Записей: <strong>${stats.records_count}</strong></span>
                <span>С чеками: <strong>${stats.records_with_receipt}</strong></span>
                <span>Сумма: <strong>${stats.total_sum} BYN</strong></span>
            </div>

            <table style="width: 100%; border-collapse: collapse; font-size: 13px;">
                <thead>
                    <tr style="border-bottom: 1px solid var(--border); text-align: left;">
                        <th style="padding: 5px;">Дата</th>
                        <th style="padding: 5px;">Описание</th>
                        <th style="padding: 5px; text-align: right;">Сумма</th>
                    </tr>
                </thead>
                <tbody>
        `;

        if (rows.length === 0) {
            html += `<tr><td colspan="3" style="text-align: center; padding: 10px;">Нет записей по выбранным категориям</td></tr>`;
        } else {
            rows.forEach(r => {
                const d = new Date(r.date);
                const dateStr = d.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric' });
                html += `
                    <tr style="border-bottom: 1px solid var(--border);">
                        <td style="padding: 5px; white-space: nowrap;">${dateStr}</td>
                        <td style="padding: 5px;">${r.title} ${r.mileage ? `(${r.mileage} км)` : ''}</td>
                        <td style="padding: 5px; text-align: right;">${r.cost || '-'}</td>
                    </tr>
                `;
            });
        }

        html += `</tbody></table>`;
        html += `<div style="text-align: right; margin-top: 15px; font-size: 16px;"><strong>Итого: ${stats.total_sum} BYN</strong></div>`;

        content.innerHTML = html;
        window.currentSaleData = { car, stats, rows };

    } catch (err) {
        content.innerHTML = `<p class="error">Ошибка: ${err.message}</p>`;
    }
}

function printSaleReport() {
    const content = document.getElementById('sale-report-content').innerHTML;
    const printWindow = window.open('', '', 'height=600,width=800');
    printWindow.document.write('<html><head><title>Отчёт для продажи</title>');
    printWindow.document.write('<style>body{font-family:sans-serif; padding: 20px; color: black;} table{width:100%; border-collapse: collapse;} th,td{padding: 8px; border-bottom: 1px solid #ddd; text-align:left;} th{background:#f4f4f4;}</style>');
    printWindow.document.write('</head><body>');
    printWindow.document.write(content);
    printWindow.document.write('</body></html>');
    printWindow.document.close();
    printWindow.focus();
    printWindow.print();
    printWindow.close();
}

function copySaleReportText() {
    if (!window.currentSaleData) return;
    const { car, stats, rows } = window.currentSaleData;
    
    let text = `Отчёт по автомобилю ${car.brand} ${car.model} (${car.year})\n`;
    if (car.plate) text += `Госномер: ${car.plate}\n`;
    if (car.vin) text += `VIN: ${car.vin}\n`;
    text += `Пробег: ${car.mileage} км\n`;
    text += `Всего записей: ${stats.records_count} (с чеками: ${stats.records_with_receipt})\n`;
    text += `--------------------------------------------------\n`;
    
    rows.forEach(r => {
        const d = new Date(r.date);
        const dateStr = d.toLocaleDateString('ru-RU');
        text += `${dateStr} | ${r.title} | ${r.mileage ? r.mileage + ' км' : ''} | ${r.cost || 0} BYN\n`;
    });
    
    text += `--------------------------------------------------\n`;
    text += `ИТОГО: ${stats.total_sum} BYN\n`;

    navigator.clipboard.writeText(text).then(() => {
        showToast('Текст скопирован в буфер обмена!');
    }).catch(err => {
        showToast('Не удалось скопировать: ' + err);
    });
}

async function downloadSaleReportExcel() {
    const selectedCats = Array.from(document.querySelectorAll('.sale-cat:checked')).map(cb => cb.value);
    const catsStr = selectedCats.join(',');
    const url = `/api/reports/?categories=${catsStr}`;
    
    try {
        const token = Auth.getAccess();
        const resp = await fetch(url, {
            headers: { 'Authorization': `Bearer ${token}` }
        });
        if (!resp.ok) throw new Error('Ошибка скачивания');

        const blob = await resp.blob();
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = 'sale_report.xlsx';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(a.href);
        showToast('Файл скачан!');
    } catch (err) {
        showToast('Ошибка: ' + err.message);
    }
}


// ==========================================
// 6. ЭКСПОРТ И ИМПОРТ CSV (E8)
// ==========================================

async function exportCSV() {
    showToast('Формируем файл...');
    try {
        const token = Auth.getAccess();
        const resp = await fetch('/api/export/csv/', {
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (!resp.ok) throw new Error('Ошибка сервера');

        const blob = await resp.blob();
        const a = document.createElement('a');
        a.href = URL.createObjectURL(blob);
        a.download = 'autojournal_export.csv';
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(a.href);
        showToast('Файл успешно скачан!');
    } catch (err) {
        showToast('Ошибка экспорта: ' + err.message);
    }
}

async function importCSV(input) {
    const file = input.files[0];
    if (!file) return;

    showToast('Загружаем данные...');
    
    const formData = new FormData();
    formData.append('file', file);

    try {
        const token = Auth.getAccess();
        const resp = await fetch('/api/import/csv/', {
            method: 'POST',
            headers: { 'Authorization': `Bearer ${token}` },
            body: formData
        });

        const data = await resp.json();

        if (resp.ok) {
            if (data.errors && data.errors.length > 0) {
                showToast(`Импортировано: ${data.imported}. Ошибок: ${data.errors.length}`);
                console.error("Ошибки импорта:", data.errors);
            } else {
                showToast(`Успешно импортировано записей: ${data.imported}`);
            }
            loadRecords(currentFilter); // Обновляем список
        } else {
            const errMsg = data.file ? data.file.join(', ') : 'Ошибка импорта';
            showToast('Ошибка: ' + errMsg);
        }
    } catch (err) {
        showToast('Ошибка сети при импорте');
    } finally {
        input.value = ''; // Сбрасываем input, чтобы можно было загрузить тот же файл снова
    }
}

// ==========================================
// 7. УДАЛЕНИЕ ЗАПИСИ
// ==========================================

async function confirmDelete(type, id, title) {
    // Спрашиваем подтверждение у пользователя
    const isConfirmed = confirm(`Удалить запись "${title || 'без названия'}"?`);
    if (!isConfirmed) return;

    // Определяем, на какой адрес отправлять DELETE
    let url = '';
    if (type === 'fuel') url = `/api/refuelings/${id}/`;
    else if (type === 'service') url = `/api/service-records/${id}/`;
    else url = `/api/expenses/${id}/`;

    try {
        const token = Auth.getAccess();
        const resp = await fetch(url, {
            method: 'DELETE',
            headers: { 'Authorization': `Bearer ${token}` }
        });

        if (resp.ok || resp.status === 204) {
            showToast('Запись удалена');
            loadRecords(currentFilter); // Обновляем список
        } else {
            showToast('Ошибка при удалении');
        }
    } catch (err) {
        showToast('Ошибка сети');
    }
}

// ==========================================
// 8. РЕДАКТИРОВАНИЕ ЗАПИСИ
// ==========================================

async function editRecord(record) {
    let url = '';

    if (record.type === 'fuel') {
        url = `/api/refuelings/${record.id}/`;
    } else if (record.type === 'service') {
        url = `/api/service-records/${record.id}/`;
    } else {
        url = `/api/expenses/${record.id}/`;
    }

    try {
        const token = Auth.getAccess();

        const response = await fetch(url, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (!response.ok) {
            throw new Error('Не удалось загрузить запись');
        }

        const data = await response.json();

        const form = document.getElementById('form-add-record');

        editingRecord = {
            id: record.id,
            type: record.type
        };

        form.reset();

        form.elements.type.disabled = false;
        form.elements.type.value = record.type;

        form.elements.date.value = data.date || '';
        form.elements.cost.value = data.cost ?? '';
        form.elements.mileage.value = data.mileage ?? '';

        if (record.type === 'fuel') {
            form.elements.description.value = data.fuel_type || '';
            form.elements.liters.value = data.liters ?? '';
        } else if (record.type === 'service') {
            form.elements.description.value = data.work_type || '';
        } else {
            form.elements.description.value = data.description || '';
            form.elements.valid_until.value = data.valid_until || '';
        }

        updateFormFields();

        const title = sheet.querySelector('h3');
        if (title) title.textContent = 'Редактирование записи';

        const submitButton = form.querySelector('button[type="submit"]');
        if (submitButton) submitButton.textContent = 'Сохранить изменения';

        openSheet();

    } catch (error) {
        console.error(error);
        showToast('Не удалось открыть запись для изменения');
    }
}