(function () {
  var form = document.getElementById('letter-compose-form');
  if (!form) return;

  var body = document.getElementById('id_body');
  var counter = document.getElementById('char-counter');
  var scheduleToggle = document.getElementById('id_schedule_for_later');
  var opensAt = document.getElementById('id_opens_at');
  var scheduleDate = document.getElementById('schedule-date');
  var attachmentInput = document.getElementById('id_attachment');
  var keepsakePreview = document.getElementById('keepsake-preview');
  var keepsakePolaroid = document.getElementById('keepsake-polaroid');
  var keepsakeImage = document.getElementById('keepsake-image');
  var keepsakeUploadText = document.getElementById('keepsake-upload-text');
  var keepsakeCount = document.getElementById('keepsake-count');
  var previewDialog = document.getElementById('letter-preview-dialog');
  var uploadedPreviewUrl = null;

  function updateCounter() {
    if (counter && body) counter.textContent = body.value.length + ' / 2000 ký tự';
  }

  function updateSchedule() {
    if (!scheduleToggle || !opensAt || !scheduleDate) return;
    opensAt.disabled = !scheduleToggle.checked;
    scheduleDate.classList.toggle('is-disabled', !scheduleToggle.checked);
  }

  function updateKeepsake() {
    if (!keepsakePreview || !keepsakePolaroid || !keepsakeImage) return;
    var uploadedFile = attachmentInput && attachmentInput.files[0];
    if (uploadedFile) {
      if (uploadedPreviewUrl) URL.revokeObjectURL(uploadedPreviewUrl);
      uploadedPreviewUrl = URL.createObjectURL(uploadedFile);
      keepsakePreview.classList.remove('is-empty');
      keepsakePreview.dataset.hasPhoto = 'true';
      keepsakePolaroid.hidden = false;
      keepsakeImage.src = uploadedPreviewUrl;
      if (keepsakeUploadText) keepsakeUploadText.textContent = 'Thay đổi hình ảnh kỷ niệm';
      if (keepsakeCount) keepsakeCount.textContent = '1/1 ảnh';
      return;
    }
    if (uploadedPreviewUrl) {
      URL.revokeObjectURL(uploadedPreviewUrl);
      uploadedPreviewUrl = null;
    }

    keepsakePreview.classList.add('is-empty');
    keepsakePreview.removeAttribute('data-has-photo');
    keepsakePolaroid.hidden = true;
    keepsakeImage.removeAttribute('src');
    if (keepsakeUploadText) keepsakeUploadText.textContent = 'Chọn ảnh đính kèm';
    if (keepsakeCount) keepsakeCount.textContent = '0/1 ảnh';
  }

  if (body) body.addEventListener('input', updateCounter);
  if (scheduleToggle) scheduleToggle.addEventListener('change', updateSchedule);
  if (attachmentInput) attachmentInput.addEventListener('change', function () {
    updateKeepsake();
  });
  var removeAttachment = document.getElementById('remove-attachment');
  if (removeAttachment && attachmentInput) {
    removeAttachment.addEventListener('click', function () {
      attachmentInput.value = '';
      updateKeepsake();
    });
  }

  document.getElementById('preview-letter').addEventListener('click', function () {
    var previewKeepsake = document.getElementById('preview-keepsake');
    document.getElementById('preview-salutation').textContent = document.getElementById('id_salutation').value;
    document.getElementById('preview-title').textContent = document.getElementById('id_title').value || 'Lá thư của chúng mình';
    document.getElementById('preview-body').textContent = body.value || 'Nội dung lá thư sẽ hiện ở đây.';
    document.getElementById('preview-signature').textContent = document.getElementById('id_signature').value;
    if (attachmentInput && attachmentInput.files[0]) {
      previewKeepsake.src = uploadedPreviewUrl;
      previewKeepsake.alt = 'Ảnh tải lên từ thiết bị';
      previewKeepsake.hidden = false;
    } else {
      previewKeepsake.removeAttribute('src');
      previewKeepsake.hidden = true;
    }
    previewDialog.showModal();
  });

  document.querySelector('[data-close-preview]').addEventListener('click', function () {
    previewDialog.close();
  });

  updateCounter();
  updateSchedule();
  updateKeepsake();
})();
