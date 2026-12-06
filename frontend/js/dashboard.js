(function () {
  // Без токена в кабинет не пускаем
  if (!Auth.isLoggedIn()) {
    goToLogin();
    return;
  }

  const $ = (selector) => document.querySelector(selector);

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  // ---------- Шапка кабинета ----------
  function renderVehicle(car) {
    const box = $('#vehicle');
    box.replaceChildren();

    const info = el('div');
    info.append(
      el('h1', 'vehicle-title', `${car.brand} ${car.model}`),
      el('p', 'vehicle-year', `${car.year} год`)
    );

    const mileageText = String(car.mileage);
    const padded = mileageText.padStart(6, '0');
    const zeros = padded.length - mileageText.length;
    const odometer = el('div', 'odometer');
    odometer.setAttribute('role', 'img');
    odometer.setAttribute('aria-label', `Пробег ${car.mileage} км`);
    [...padded].forEach((char, i) => {
      odometer.append(el('span', i < zeros ? 'digit digit-dim' : 'digit', char));
    });
    const mileageBlock = el('div');
    mileageBlock.append(odometer, el('p', 'stat-caption', 'Пробег, км'));

    const consumptionBlock = el('div');
    const value = el('p', 'consumption');
    if (car.avg_consumption === null) {
      value.textContent = '—';
      consumptionBlock.append(
        value,
        el('p', 'stat-caption', 'Расход появится после двух заправок с литрами и пробегом')
      );
    } else {
      const number = Number(car.avg_consumption).toLocaleString('ru-RU', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      });
      value.append(number, el('small', '', 'л/100 км'));
      consumptionBlock.append(value, el('p', 'stat-caption', 'Средний расход'));
    }

    const stats = el('div', 'vehicle-stats');
    stats.append(mileageBlock, consumptionBlock);
    box.append(info, stats);
  }

  async function loadVehicle() {
    const res = await api('/api/car/header/');
    const vehicle = $('#vehicle');
    const addCar = $('#add-car');

    if (res.ok) {
      addCar.hidden = true;
      vehicle.hidden = false;
      renderVehicle(res.data);
    } else if (res.status === 404) {
      vehicle.hidden = true;
      addCar.hidden = false;
    } else {
      vehicle.replaceChildren(el('p', 'form-error', errorText(res)));
    }
  }

  // ---------- Добавление автомобиля ----------
  const formCar = $('#form-car');
  if (formCar) {
    formCar.addEventListener('submit', async (e) => {
      e.preventDefault();
      const errorBox = formCar.querySelector('.form-error');
      const button = formCar.querySelector('button[type="submit"]');
      errorBox.hidden = true;
      button.disabled = true;

      const res = await api('/api/car/create/', {
        method: 'POST',
        body: {
          brand: formCar.elements.brand.value.trim(),
          model: formCar.elements.model.value.trim(),
          year: Number(formCar.elements.year.value),
          start_mileage: Number(formCar.elements.start_mileage.value) || 0,
        },
      });

      button.disabled = false;
      if (res.ok) {
        formCar.reset();
        loadVehicle();
      } else {
        errorBox.textContent = errorText(res);
        errorBox.hidden = false;
      }
    });
  }

  // ---------- Вспомогательные функции ----------
  function formatDate(dateString) {
    const d = new Date(dateString);
    return d.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric' });
  }

  function formatMoney(amount) {
    if (!amount) return '';
    return Number(amount).toLocaleString('ru-RU', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' ₽';
  }

  // ---------- Обзор ----------
  async function loadOverview() {
    const box = $('#overview-list');
    const res = await api('/api/overview/');
    if (!res.ok) {
      box.replaceChildren(el('p', 'form-error', errorText(res)));
      return;
    }
    box.replaceChildren();
    if (res.data.length === 0) {
      box.append(el('p', 'empty', 'Пока нет записей. Добавьте заправку или ТО.'));
      return;
    }
    const list = el('ul', 'record-list');
    res.data.forEach(item => {
      const li = el('li', 'record-item');
      const title = item.type === 'fuel' ? `Заправка (${item.liters || 0} л)` : `ТО: ${item.title}`;
      li.innerHTML = `
        <div class="record-info">
          <strong>${title}</strong>
          <span class="record-date">${formatDate(item.date)}</span>
        </div>
        <div class="record-cost">${formatMoney(item.cost)}</div>
      `;
      list.append(li);
    });
    box.append(list);
  }

  // ---------- Заправки ----------
  async function loadFuel() {
    const box = $('#fuel-list');
    const res = await api('/api/refuelings/');
    if (!res.ok) return box.replaceChildren(el('p', 'form-error', errorText(res)));
    box.replaceChildren();
    if (res.data.length === 0) return box.append(el('p', 'empty', 'Заправок пока нет.'));
    
    const list = el('ul', 'record-list');
    res.data.forEach(item => {
      const li = el('li', 'record-item');
      li.innerHTML = `
        <div class="record-info">
          <strong>${item.liters ? item.liters + ' л' : 'Заправка на сумму'}</strong>
          <span class="record-date">${formatDate(item.date)} ${item.mileage ? '| ' + item.mileage + ' км' : ''}</span>
        </div>
        <div class="record-cost">${formatMoney(item.cost)}</div>
      `;
      list.append(li);
    });
    box.append(list);
  }

  // ---------- ТО ----------
  async function loadService() {
    const box = $('#service-list');
    const res = await api('/api/service-records/');
    if (!res.ok) return box.replaceChildren(el('p', 'form-error', errorText(res)));
    box.replaceChildren();
    if (res.data.length === 0) return box.append(el('p', 'empty', 'Записей о ТО пока нет.'));
    
    const list = el('ul', 'record-list');
    res.data.forEach(item => {
      const li = el('li', 'record-item');
      li.innerHTML = `
        <div class="record-info">
          <strong>${item.work_type}</strong>
          <span class="record-date">${formatDate(item.date)} | ${item.mileage} км</span>
        </div>
        <div class="record-cost">${formatMoney(item.cost)}</div>
      `;
      list.append(li);
    });
    box.append(list);
  }

  // ---------- Аналитика ----------
  async function loadAnalytics() {
    const box = $('#analytics-content');
    box.replaceChildren(el('p', 'loading', 'Загрузка...'));

    const now = new Date();
    const year = now.getFullYear();
    const month = now.getMonth() + 1;

    const res = await api(`/api/analytics/?year=${year}&month=${month}`);
    if (!res.ok) {
      box.replaceChildren(el('p', 'form-error', errorText(res)));
      return;
    }

    const data = res.data;
    box.replaceChildren();

    function renderPeriod(title, periodData) {
      const block = el('div', 'analytics-block');
      block.innerHTML = `<h3>${title}</h3>`;
      
      const total = el('p', 'analytics-total');
      total.innerHTML = `Всего потрачено: <strong>${formatMoney(periodData.total)}</strong>`;
      
      const list = el('ul', 'record-list');
      periodData.categories.forEach(cat => {
        const li = el('li', 'record-item');
        li.innerHTML = `
          <div class="record-info">
            <strong>${cat.name}</strong>
            <span class="record-date">${formatMoney(cat.sum)}</span>
          </div>
          <div class="record-cost">${cat.percent}%</div>
        `;
        list.append(li);
      });

      block.append(total, list);
      return block;
    }

    const monthName = now.toLocaleString('ru-RU', { month: 'long' });
    box.append(renderPeriod(`За ${monthName} ${year}`, data.month));
    box.append(renderPeriod(`За ${year} год`, data.year));
  }

  // ---------- Скачивание отчёта ----------
  window.downloadReport = async function() {
    const from = $('#report-from').value;
    const to = $('#report-to').value;
    
    let url = '/api/reports/';
    const params = new URLSearchParams();
    if (from) params.append('date_from', from);
    if (to) params.append('date_to', to);
    if (params.toString()) url += '?' + params.toString();

    const token = Auth.getAccess();
    const resp = await fetch(url, {
      headers: { 'Authorization': `Bearer ${token}` }
    });

    if (!resp.ok) {
      alert('Ошибка при скачивании отчёта. Проверьте даты.');
      return;
    }

    const blob = await resp.blob();
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'autojournal_report.xlsx';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(a.href);
  };

  // ---------- Модальные окна ----------
  window.openModal = function(type) {
    const dialog = $(`#modal-${type}`);
    const form = dialog.querySelector('form');
    form.reset();
    form.elements.date.value = new Date().toISOString().slice(0, 10);
    form.querySelector('.form-error').hidden = true;
    dialog.showModal();
  };

  window.closeModal = function(type) {
    $(`#modal-${type}`).close();
  };

  // ---------- Отправка форм ----------
  const formFuel = $('#form-fuel');
  if (formFuel) {
    formFuel.addEventListener('submit', async (e) => {
      e.preventDefault();
      const btn = formFuel.querySelector('button[type="submit"]');
      const errorBox = formFuel.querySelector('.form-error');
      btn.disabled = true;

      const body = {
        date: formFuel.elements.date.value,
        liters: formFuel.elements.liters.value ? Number(formFuel.elements.liters.value) : null,
        cost: formFuel.elements.cost.value ? Number(formFuel.elements.cost.value) : null,
        mileage: formFuel.elements.mileage.value ? Number(formFuel.elements.mileage.value) : null,
      };

      const res = await api('/api/refuelings/', { method: 'POST', body });
      btn.disabled = false;
      if (res.ok) {
        closeModal('fuel');
        loadFuel();
        loadOverview();
        loadVehicle();
      } else {
        errorBox.textContent = errorText(res);
        errorBox.hidden = false;
      }
    });
  }

  const formService = $('#form-service');
  if (formService) {
    formService.addEventListener('submit', async (e) => {
      e.preventDefault();
      const btn = formService.querySelector('button[type="submit"]');
      const errorBox = formService.querySelector('.form-error');
      btn.disabled = true;

      const body = {
        date: formService.elements.date.value,
        work_type: formService.elements.work_type.value,
        mileage: Number(formService.elements.mileage.value),
        cost: Number(formService.elements.cost.value),
      };

      const res = await api('/api/service-records/', { method: 'POST', body });
      btn.disabled = false;
      if (res.ok) {
        closeModal('service');
        loadService();
        loadOverview();
        loadVehicle();
      } else {
        errorBox.textContent = errorText(res);
        errorBox.hidden = false;
      }
    });
  }

  // ---------- Переключение вкладок ----------
  const tabs = document.querySelectorAll('.tab');
  tabs.forEach((tab) => {
    tab.addEventListener('click', () => {
      tabs.forEach((t) => t.setAttribute('aria-selected', t === tab));
      document.querySelectorAll('.panel').forEach((panel) => {
        panel.hidden = panel.id !== 'panel-' + tab.dataset.tab;
      });
      
      const tabName = tab.dataset.tab;
      if (tabName === 'overview') loadOverview();
      if (tabName === 'fuel') loadFuel();
      if (tabName === 'service') loadService();
      if (tabName === 'analytics') loadAnalytics();
    });
  });

  // ---------- Выход ----------
  $('#logout').addEventListener('click', async () => {
    await api('/api/auth/logout/', {
      method: 'POST',
      body: { refresh: Auth.getRefresh() },
    });
    Auth.clear();
    goToLogin();
  });

  // ---------- Инициализация ----------
  loadVehicle();
  loadOverview();
})();