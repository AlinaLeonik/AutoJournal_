// Общий код для всех страниц: токены и запросы к API.

const Auth = {
  getAccess: () => localStorage.getItem('access'),
  getRefresh: () => localStorage.getItem('refresh'),
  save(tokens) {
    if (tokens.access) localStorage.setItem('access', tokens.access);
    if (tokens.refresh) localStorage.setItem('refresh', tokens.refresh);
  },
  clear() {
    localStorage.removeItem('access');
    localStorage.removeItem('refresh');
  },
  isLoggedIn: () => !!localStorage.getItem('access'),
};

function goToLogin() {
  window.location.href = '/';
}

// Один запрос без повторных попыток. Возвращает { ok, status, data }.
async function rawFetch(url, { method = 'GET', body, auth = true } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  if (auth && Auth.getAccess()) {
    headers.Authorization = 'Bearer ' + Auth.getAccess();
  }
  try {
    const resp = await fetch(url, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
    const text = await resp.text();
    let data = null;
    if (text) {
      try { data = JSON.parse(text); } catch { data = text; }
    }
    return { ok: resp.ok, status: resp.status, data };
  } catch {
    // сервер недоступен
    return { ok: false, status: 0, data: null };
  }
}

// Обновление access-токена по refresh-токену (одновременно не больше одного запроса).
let refreshing = null;
function refreshTokens() {
  const refresh = Auth.getRefresh();
  if (!refresh) return Promise.resolve(false);
  if (!refreshing) {
    refreshing = rawFetch('/api/auth/token/refresh/', {
      method: 'POST',
      body: { refresh },
      auth: false,
    })
      .then((r) => {
        if (r.ok) { Auth.save(r.data); return true; }
        return false;
      })
      .finally(() => { refreshing = null; });
  }
  return refreshing;
}

// Запрос с токеном. Если access истёк (401), обновляем его и повторяем запрос.
async function api(url, options = {}) {
  let res = await rawFetch(url, options);
  if (res.status === 401 && options.auth !== false) {
    if (await refreshTokens()) {
      res = await rawFetch(url, options);
    } else {
      Auth.clear();
      goToLogin();
    }
  }
  return res;
}

const FIELD_LABELS = {
  username: 'Логин',
  password: 'Пароль',
  email: 'Почта',
  brand: 'Марка',
  model: 'Модель',
  year: 'Год выпуска',
  start_mileage: 'Начальный пробег',
};

// Превращает ответ с ошибкой от DRF в понятный текст.
function errorText(res, fallback = 'Что-то пошло не так. Попробуйте ещё раз.') {
  if (res.status === 0) return 'Нет связи с сервером. Проверьте, что он запущен.';
  const data = res.data;
  if (!data || typeof data !== 'object') return fallback;
  if (data.detail) return String(data.detail);
  const parts = Object.entries(data).map(([key, value]) => {
    const msg = Array.isArray(value) ? value.join(' ') : String(value);
    return key === 'non_field_errors' ? msg : `${FIELD_LABELS[key] || key}: ${msg}`;
  });
  return parts.join(' ') || fallback;
}
