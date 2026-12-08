// ==========================================
// 1. БАЗОВЫЙ КАРКАС (E1)
// ==========================================

// Переключение экранов
document.querySelectorAll('.nav-item').forEach(btn => {
    btn.addEventListener('click', () => {
        // Убираем активный класс у всех кнопок и экранов
        document.querySelectorAll('.nav-item').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));

        // Добавляем активный класс нажатой кнопке и нужному экрану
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
    // При открытии шторки очищаем форму и ставим сегодняшнюю дату
    const form = document.getElementById('form-add-record');
    if (form) {
        form.reset();
        form.elements.date.value = new Date().toISOString().slice(0, 10);
        updateFormFields(); // Сбрасываем поля на дефолтные
    }
    openSheet();
});

// Переключение темы
function toggleTheme() {
    const html = document.documentElement;
    const currentTheme = html.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    
    html.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme); // Запоминаем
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
    
    // Удаляем через 3 секунды
    setTimeout(() => {
        toast.remove();
    }, 3000);
}


// ==========================================
// 2. ЭКРАН "ЗАПИСИ" (E3)
// ==========================================

const recordsList = document.getElementById('records-list');
let currentFilter = 'all';

// Функция загрузки записей
async function loadRecords(type = 'all') {
    recordsList.innerHTML = '<p class="loading">Загрузка...</p>';
    try {
        // Используем вашу функцию api() из api.js
        const resp = await api(`/api/records/?type=${type}&limit=50&offset=0`);
        if (!resp.ok) throw new Error('Ошибка загрузки');
        
        const data = resp.data;
        renderRecords(data);
    } catch (err) {
        recordsList.innerHTML = `<p class="error">Не удалось загрузить записи: ${err.message}</p>`;
    }
}

// Функция отрисовки карточек
function renderRecords(records) {
    recordsList.innerHTML = '';
    if (records.length === 0) {
        recordsList.innerHTML = '<p class="empty">Нет записей. Добавьте первую!</p>';
        return;
    }

    records.forEach(r => {
        // Красивые названия для типов
        const typeTitles = {
            'fuel': 'Заправка', 'service': 'ТО', 'ins': 'Страховка',
            'tax': 'Налог', 'tires': 'Шины', 'other': 'Другое'
        };
        
        // Форматируем дату
        const d = new Date(r.date);
        const dateStr = d.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric' });

        // Формируем подпись (дата, пробег, литры)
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

// Обработчики фильтров (чипсы)
document.querySelectorAll('#record-filters .chip').forEach(chip => {
    chip.addEventListener('click', (e) => {
        // Снимаем активный класс со всех
        document.querySelectorAll('#record-filters .chip').forEach(c => c.classList.remove('active'));
        // Добавляем нажатому
        e.target.classList.add('active');
        
        currentFilter = e.target.dataset.type;
        loadRecords(currentFilter);
    });
});

// Загружаем записи при переключении на вкладку "Записи"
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

// Функция для показа/скрытия полей в зависимости от типа
function updateFormFields() {
    if (!formType) return; // Защита, если формы нет на странице
    const type = formType.value;
    
    // Скрываем все специфичные поля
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
    updateFormFields(); // Инициализация при загрузке

    // Отправка формы
    document.getElementById('form-add-record').addEventListener('submit', async (e) => {
        e.preventDefault();
        const form = e.target;
        const btn = form.querySelector('button[type="submit"]');
        btn.disabled = true;

        const type = form.elements.type.value;
        
        // Собираем данные (используем FormData для файлов)
        const formData = new FormData();
        formData.append('date', form.elements.date.value || new Date().toISOString().slice(0, 10));
        
        if (form.elements.cost.value) formData.append('cost', form.elements.cost.value);
        if (form.elements.mileage.value) formData.append('mileage', form.elements.mileage.value);
        
        // Для разных моделей поле описания называется по-разному
        if (form.elements.description.value) {
            if (type === 'service') formData.append('work_type', form.elements.description.value);
            else if (type === 'fuel') formData.append('fuel_type', form.elements.description.value); // В заправке это fuel_type
            else formData.append('description', form.elements.description.value);
        }

        // Специфичные поля
        if (type === 'fuel' && form.elements.liters.value) formData.append('liters', form.elements.liters.value);
        if ((type === 'ins' || type === 'tax') && form.elements.valid_until.value) formData.append('valid_until', form.elements.valid_until.value);
        
        // Файл (если выбран)
        if (form.elements.receipt.files[0]) {
            formData.append('receipt', form.elements.receipt.files[0]);
        }

        // Определяем URL
        let url = '/api/expenses/';
        if (type === 'fuel') url = '/api/refuelings/';
        if (type === 'service') url = '/api/service-records/';
        
        // Для расходов нужно передать категорию
        if (['ins', 'tax', 'tires', 'other'].includes(type)) {
            formData.append('category', type);
        }

        try {
            // Отправляем через fetch напрямую, чтобы не ставить Content-Type (FormData сам его ставит)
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
                loadRecords(currentFilter); // Обновляем список
            } else {
                const err = await resp.json();
                // Превращаем объект ошибки в строку для отображения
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