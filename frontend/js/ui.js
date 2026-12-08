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