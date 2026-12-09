// Подключается ПОСЛЕ api.js и ui.js. Использует их функции: api, Auth, errorText,
// goToLogin, showToast.

// Без токена в кабинет не пускаем
if (!Auth.isLoggedIn()) {
    goToLogin();
}

// ==========================================
// Вспомогательные функции
// ==========================================

const byId = (id) => document.getElementById(id);

// Создаёт элемент. Текст вставляется через textContent, поэтому пользовательские
// данные (марка, VIN и т.д.) безопасны: HTML из них не выполнится.
function h(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = text;
    return node;
}

function fmtNum(value, minDigits = 0, maxDigits = 2) {
    return Number(value).toLocaleString('ru-RU', {
        minimumFractionDigits: minDigits,
        maximumFractionDigits: maxDigits,
    });
}

const fmtMoney = (value) => fmtNum(value, 0, 2) + ' BYN';


// ==========================================
// 8. ЭКРАН "ОБЗОР" (E2)
// ==========================================

async function loadOverview() {
    const box = byId('overview-content');
    const [header, analytics] = await Promise.all([
        api('/api/car/header/'),
        api('/api/analytics/'),
    ]);
    box.replaceChildren();

    // Автомобиля ещё нет: предлагаем добавить
    if (header.status === 404) {
        box.append(renderNoCar());
        return;
    }
    if (!header.ok) {
        box.append(h('p', 'error', errorText(header)));
        return;
    }

    box.append(renderCarCard(header.data));
    if (analytics.ok) {
        box.append(renderMonthCard(analytics.data.month));
    }
}

function renderNoCar() {
    const card = h('div', 'ov-card');
    card.append(
        h('h3', 'ov-h', 'Добавьте свой автомобиль'),
        h('p', 'mu', 'Без него нельзя вести журнал заправок и обслуживания.')
    );
    const btn = h('button', 'btn btn-primary', 'Добавить автомобиль');
    btn.style.marginTop = '14px';
    btn.addEventListener('click', () => openCarSheet('create'));
    card.append(btn);
    return card;
}

function statCell(value, caption) {
    const cell = h('div');
    cell.append(h('div', 'stat-num', value), h('div', 'stat-cap', caption));
    return cell;
}

function renderCarCard(car) {
    const card = h('div', 'ov-card');

    // Название и подпись: год, госномер, VIN
    const info = h('div');
    info.append(h('div', 'car-title', `${car.brand} ${car.model}`));
    const sub = [
        car.year ? `${car.year} год` : '',
        car.plate || '',
        car.vin ? `VIN ${car.vin}` : '',
    ].filter(Boolean).join(' · ');
    if (sub) info.append(h('div', 'car-sub', sub));

    const edit = h('button', 'icon-btn', 'Изменить');
    edit.addEventListener('click', () => openCarSheet('edit'));

    const top = h('div', 'ov-top');
    top.append(info, edit);

    // Три числа: пробег, расход, траты за год
    const noConsumption = car.avg_consumption === null || car.avg_consumption === undefined;
    const stats = h('div', 'stats-3');
    stats.append(
        statCell(fmtNum(car.mileage), 'км'),
        statCell(noConsumption ? '—' : fmtNum(car.avg_consumption, 2, 2), 'л/100 км'),
        statCell(
            car.year_total === null || car.year_total === undefined ? '—' : fmtNum(car.year_total, 0, 2),
            'BYN за год'
        )
    );

    card.append(top, stats);
    if (noConsumption) {
        card.append(h('p', 'ov-note', 'Расход появится после двух заправок с литрами и пробегом.'));
    }
    return card;
}

function renderMonthCard(month) {
    const card = h('div', 'ov-card');
    card.append(h('h3', 'ov-h', 'Расходы в этом месяце'));

    const categories = ((month && month.categories) || []).filter((c) => parseFloat(c.sum) > 0);
    if (categories.length === 0) {
        card.append(h('p', 'mu', 'Пока нет трат'));
        return card;
    }

    categories.forEach((c) => {
        const row = h('div', 'row-line');
        row.append(h('span', '', c.name), h('b', '', fmtMoney(c.sum)));
        card.append(row);
    });

    const total = h('div', 'row-line');
    total.append(h('b', '', 'Итого'), h('b', 'ov-total', fmtMoney(month.total)));
    card.append(total);
    return card;
}

// Обзор обновляется при каждом переходе на вкладку
document.querySelector('[data-screen="overview"]').addEventListener('click', loadOverview);


// ==========================================
// 9. ФОРМА АВТОМОБИЛЯ (E7)
// ==========================================

const carOverlay = byId('car-overlay');
const carSheet = byId('car-sheet');
let carMode = 'edit'; // 'edit' (правка) или 'create' (первое добавление)

function setCarError(message) {
    const box = byId('car-error');
    box.textContent = message;
    box.hidden = !message;
}

function closeCarSheet() {
    carOverlay.classList.remove('active');
    carSheet.classList.remove('active');
}

async function openCarSheet(mode) {
    const form = byId('form-car');
    form.reset();
    setCarError('');
    form.elements.start_mileage.value = 0;
    form.elements.service_interval.value = 10000;

    if (mode === 'edit') {
        const res = await api('/api/car/');
        if (res.status === 404) {
            mode = 'create'; // машины нет: вместо правки открываем добавление
        } else if (!res.ok) {
            showToast(errorText(res));
            return;
        } else {
            ['brand', 'model', 'year', 'plate', 'vin', 'start_mileage', 'service_interval'].forEach((name) => {
                const value = res.data[name];
                if (value !== undefined && value !== null) form.elements[name].value = value;
            });
        }
    }

    carMode = mode;
    byId('car-sheet-title').textContent = mode === 'edit' ? 'Мой автомобиль' : 'Новый автомобиль';
    carOverlay.classList.add('active');
    carSheet.classList.add('active');
}

byId('form-car').addEventListener('submit', async (e) => {
    e.preventDefault();
    const form = e.target;
    const button = form.querySelector('button[type="submit"]');
    const f = form.elements;
    button.disabled = true;
    setCarError('');

    const body = {
        brand: f.brand.value.trim(),
        model: f.model.value.trim(),
        year: Number(f.year.value),
        plate: f.plate.value.trim(),
        vin: f.vin.value.trim().toUpperCase(),
        start_mileage: Number(f.start_mileage.value) || 0,
        service_interval: Number(f.service_interval.value) || 10000,
    };

    const editing = carMode === 'edit';
    const res = await api(editing ? '/api/car/' : '/api/car/create/', {
        method: editing ? 'PATCH' : 'POST',
        body,
    });
    button.disabled = false;

    if (res.ok) {
        showToast(editing ? 'Данные автомобиля сохранены' : 'Автомобиль добавлен');
        closeCarSheet();
        loadOverview();
    } else {
        setCarError(errorText(res));
    }
});


// ==========================================
// 10. МЕНЮ "ЕЩЁ": ПРИВЕТСТВИЕ И ВЫХОД (E5)
// ==========================================

let greetingLoaded = false;

async function loadMore() {
    if (greetingLoaded) return;
    const res = await api('/api/auth/me/');
    if (res.ok) {
        byId('more-greeting').textContent = `Привет, ${res.data.username}!`;
        greetingLoaded = true;
    }
}

document.querySelector('[data-screen="more"]').addEventListener('click', loadMore);

async function logout() {
    try {
        // refresh-токен попадает в чёрный список на сервере
        await api('/api/auth/logout/', {
            method: 'POST',
            body: { refresh: Auth.getRefresh() },
        });
    } catch (err) {
        // даже если сервер не ответил, локально всё равно выходим
    }
    Auth.clear();
    goToLogin();
}


// Первая загрузка: открыт экран "Обзор"
loadOverview();
