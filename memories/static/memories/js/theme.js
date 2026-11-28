// Đổi theme và nhớ lựa chọn riêng trên từng thiết bị (localStorage).
// Theme đã lưu được áp dụng sớm bằng đoạn script nhỏ trong <head> của base.html.
(function () {
  var KEY = 'ou-theme';
  var root = document.documentElement;
  var btn = document.getElementById('themeToggle');
  if (!btn) return;

  function sync() {
    btn.setAttribute('aria-pressed', root.dataset.theme === 'dark' ? 'true' : 'false');
  }

  btn.addEventListener('click', function () {
    var next = root.dataset.theme === 'dark' ? 'soft' : 'dark';
    root.dataset.theme = next;
    try { localStorage.setItem(KEY, next); } catch (e) {}
    sync();
  });

  sync();
})();
