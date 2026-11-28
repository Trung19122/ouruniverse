(function () {
  var input = document.getElementById('id_photos');
  var dropzone = document.getElementById('memory-dropzone');
  var preview = document.getElementById('memory-preview');
  var photoCount = document.getElementById('memory-photo-count');
  var form = document.getElementById('memory-form');
  var note = document.getElementById('id_note');
  var noteCount = document.getElementById('memory-note-count');
  var heartButton = document.getElementById('insert-heart');
  var submitButtons = document.querySelectorAll('.memory-form-header__submit, .memory-form__submit');
  var maxPhotos = 20;

  if (!input || !dropzone || !preview || !form) return;

  function renderPreviews() {
    preview.replaceChildren();
    var files = Array.prototype.slice.call(input.files || []);
    photoCount.textContent = files.length ? files.length + ' / ' + maxPhotos + ' ảnh đã chọn' : 'Chưa chọn ảnh';

    files.forEach(function (file, index) {
      var item = document.createElement('div');
      var image = document.createElement('img');
      var remove = document.createElement('button');
      var url = URL.createObjectURL(file);

      item.className = 'memory-preview__item';
      image.src = url;
      image.alt = 'Ảnh xem trước ' + (index + 1);
      image.onload = function () { URL.revokeObjectURL(url); };
      remove.className = 'memory-preview__remove';
      remove.type = 'button';
      remove.textContent = '×';
      remove.setAttribute('aria-label', 'Bỏ ảnh ' + (index + 1));
      remove.addEventListener('click', function () {
        var transfer = new DataTransfer();
        Array.prototype.forEach.call(input.files, function (selected, selectedIndex) {
          if (selectedIndex !== index) transfer.items.add(selected);
        });
        input.files = transfer.files;
        renderPreviews();
      });

      item.appendChild(image);
      item.appendChild(remove);
      preview.appendChild(item);
    });
  }

  input.addEventListener('change', function () {
    if (input.files.length > maxPhotos) {
      input.value = '';
      preview.replaceChildren();
      photoCount.textContent = 'Chỉ được chọn tối đa ' + maxPhotos + ' ảnh';
      return;
    }
    renderPreviews();
  });

  ['dragenter', 'dragover'].forEach(function (eventName) {
    dropzone.addEventListener(eventName, function (event) {
      event.preventDefault();
      dropzone.classList.add('is-dragging');
    });
  });
  ['dragleave', 'drop'].forEach(function (eventName) {
    dropzone.addEventListener(eventName, function (event) {
      event.preventDefault();
      dropzone.classList.remove('is-dragging');
    });
  });
  dropzone.addEventListener('drop', function (event) {
    if (event.dataTransfer.files.length > maxPhotos) {
      photoCount.textContent = 'Chỉ được chọn tối đa ' + maxPhotos + ' ảnh';
      return;
    }
    input.files = event.dataTransfer.files;
    renderPreviews();
  });

  if (note && noteCount) {
    var updateNoteCount = function () {
      noteCount.textContent = note.value.length + '/500';
    };
    note.addEventListener('input', updateNoteCount);
    updateNoteCount();
  }

  if (heartButton && note) {
    heartButton.addEventListener('click', function () {
      note.value = (note.value + ' ♡ ').slice(0, 500);
      note.dispatchEvent(new Event('input', { bubbles: true }));
      note.focus();
    });
  }

  form.addEventListener('submit', function () {
    submitButtons.forEach(function (button) {
      button.disabled = true;
      if (button.classList.contains('memory-form__submit')) {
        button.textContent = 'ĐANG LƯU KỶ NIỆM...';
      } else {
        button.textContent = 'Đang lưu';
      }
    });
  });
})();
