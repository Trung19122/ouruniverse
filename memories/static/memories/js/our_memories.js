(function () {
  var filters = document.querySelectorAll('.memory-filter');
  var cards = document.querySelectorAll('[data-memory]');
  var empty = document.getElementById('memory-empty');
  var addButton = document.getElementById('add-memory');
  var addDialog = document.getElementById('add-memory-dialog');

  filters.forEach(function (filterButton) {
    filterButton.addEventListener('click', function () {
      var selected = filterButton.getAttribute('data-filter');
      var visibleCount = 0;

      filters.forEach(function (button) {
        var active = button === filterButton;
        button.classList.toggle('is-active', active);
        button.setAttribute('aria-pressed', active ? 'true' : 'false');
      });

      cards.forEach(function (card) {
        var visible = selected === 'all' || card.getAttribute('data-author') === selected;
        card.hidden = !visible;
        if (visible) visibleCount += 1;
      });

      empty.hidden = visibleCount > 0;
    });
  });

  if (addButton && addDialog && typeof addDialog.showModal === 'function') {
    addButton.addEventListener('click', function () { addDialog.showModal(); });
  }
})();
