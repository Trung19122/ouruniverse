(function () {
  var openLetter = document.getElementById('open-letter');
  var navLinks = document.querySelectorAll('.home-nav__link');

  function show(dialog) {
    if (dialog && typeof dialog.showModal === 'function') dialog.showModal();
  }

  function closeDialog(button) {
    var dialog = button.closest('dialog');
    if (dialog) dialog.close();
  }

  document.querySelectorAll('[data-open-letter]').forEach(function (button) {
    button.addEventListener('click', function () {
      show(document.getElementById('letter-dialog-' + button.dataset.openLetter));
    });
  });
  document.querySelectorAll('[data-close-dialog]').forEach(function (button) {
    button.addEventListener('click', function () { closeDialog(button); });
  });

  navLinks.forEach(function (link) {
    link.addEventListener('click', function () {
      navLinks.forEach(function (item) {
        item.classList.remove('is-active');
        item.removeAttribute('aria-current');
      });
      link.classList.add('is-active');
      link.setAttribute('aria-current', 'page');
    });
  });
})();
