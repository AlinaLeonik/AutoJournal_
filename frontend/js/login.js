(function () {
  // Уже вошли: сразу в кабинет
  if (Auth.isLoggedIn()) {
    window.location.href = '/dashboard/';
    return;
  }

  const tabLogin = document.getElementById('tab-login');
  const tabRegister = document.getElementById('tab-register');
  const formLogin = document.getElementById('form-login');
  const formRegister = document.getElementById('form-register');

  function showTab(which) {
    const isLogin = which === 'login';
    tabLogin.setAttribute('aria-selected', isLogin);
    tabRegister.setAttribute('aria-selected', !isLogin);
    formLogin.hidden = !isLogin;
    formRegister.hidden = isLogin;
  }
  tabLogin.addEventListener('click', () => showTab('login'));
  tabRegister.addEventListener('click', () => showTab('register'));

  function showError(form, message) {
    const box = form.querySelector('.form-error');
    box.textContent = message;
    box.hidden = !message;
  }

  async function login(username, password) {
    return rawFetch('/api/auth/login/', {
      method: 'POST',
      body: { username, password },
      auth: false,
    });
  }

  function finishLogin(res, form) {
    if (res.ok) {
      Auth.save(res.data);
      window.location.href = '/dashboard/';
      return;
    }
    if (res.status === 401) {
      showError(form, 'Неверный логин или пароль.');
    } else {
      showError(form, errorText(res));
    }
  }

  async function withLoading(form, action) {
    const button = form.querySelector('button[type="submit"]');
    const label = button.textContent;
    button.disabled = true;
    button.textContent = 'Подождите...';
    showError(form, '');
    try {
      await action();
    } finally {
      button.disabled = false;
      button.textContent = label;
    }
  }

  formLogin.addEventListener('submit', (e) => {
    e.preventDefault();
    withLoading(formLogin, async () => {
      const res = await login(
        formLogin.elements.username.value.trim(),
        formLogin.elements.password.value
      );
      finishLogin(res, formLogin);
    });
  });

  formRegister.addEventListener('submit', (e) => {
    e.preventDefault();
    withLoading(formRegister, async () => {
      const username = formRegister.elements.username.value.trim();
      const email = formRegister.elements.email.value.trim();
      const password = formRegister.elements.password.value;

      const body = { username, password };
      if (email) body.email = email;

      const created = await rawFetch('/api/auth/register/', {
        method: 'POST',
        body,
        auth: false,
      });
      if (!created.ok) {
        showError(formRegister, errorText(created));
        return;
      }
      // Аккаунт создан: сразу входим
      finishLogin(await login(username, password), formRegister);
    });
  });
})();
