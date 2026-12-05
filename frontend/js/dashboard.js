(function () {
  // Без токена в кабинет не пускаем
  if (!Auth.isLoggedIn()) {
    goToLogin();
    return;
  }

  const $ = (selector) => document.querySelector(selector);

  // Создаёт элемент; текст вставляется через textContent, поэтому он безопасен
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

    // Левая часть: марка, модель, год
    const info = el('div');
    info.append(
      el('h1', 'vehicle-title', `${car.brand} ${car.model}`),
      el('p', 'vehicle-year', `${car.year} год`)
    );

    // Пробег в виде одометра: ведущие нули приглушены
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

    // Средний расход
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
      // Машины ещё нет: показываем форму добавления
      vehicle.hidden = true;
      addCar.hidden = false;
    } else {
      vehicle.replaceChildren(el('p', 'form-error', errorText(res)));
    }
  }

  // ---------- Добавление автомобиля ----------

  const formCar = $('#form-car');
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

  // ---------- Вкладки ----------

  const tabs = document.querySelectorAll('.tab');
  tabs.forEach((tab) => {
    tab.addEventListener('click', () => {
      tabs.forEach((t) => t.setAttribute('aria-selected', t === tab));
      document.querySelectorAll('.panel').forEach((panel) => {
        panel.hidden = panel.id !== 'panel-' + tab.dataset.tab;
      });
    });
  });

  // ---------- Выход ----------

  $('#logout').addEventListener('click', async () => {
    // Refresh-токен попадает в чёрный список на сервере
    await api('/api/auth/logout/', {
      method: 'POST',
      body: { refresh: Auth.getRefresh() },
    });
    Auth.clear();
    goToLogin();
  });

  loadVehicle();
})();
