// Màn hình mật mã: bàn phím số, 8 chấm, gửi mật mã lên server để kiểm tra.
// Mật mã KHÔNG được lưu ở đâu cả (không localStorage, không cookie): chỉ nằm trong biến
// `pin` cho tới lúc gửi đi. Đúng hay sai là do server quyết định.
(function () {
  var gate = document.getElementById('gate');
  if (!gate) return;

  var LENGTH = parseInt(gate.getAttribute('data-pin-length'), 10) || 8;
  var dots = document.getElementById('dots');
  var dotEls = dots.querySelectorAll('span');
  var hint = document.getElementById('gateHint');
  var errorEl = document.getElementById('gateError');
  var form = document.getElementById('gateForm');
  var field = document.getElementById('pinField');
  var unlockBtn = document.getElementById('unlockBtn');
  var unlockLabel = document.getElementById('unlockLabel');
  var backspaceBtn = document.getElementById('backspaceBtn');
  var keyBtns = gate.querySelectorAll('button[data-key]');
  var controls = gate.querySelectorAll('button[data-key], #backspaceBtn, #unlockBtn');
  var reduceMotion = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);

  var LABEL_IDLE = unlockLabel.textContent;
  var LABEL_CHECKING = 'ĐANG KIỂM TRA…';
  var HINT_OK = 'Chào mừng trở về vũ trụ yêu thương.';
  var MSG_NETWORK = 'Không kết nối được. Thử lại nhé.';
  var MSG_GENERIC = 'Có lỗi xảy ra. Tải lại trang rồi thử lại nhé.';

  var pin = '';
  var locked = false; // đang gửi, hoặc đang chờ hết thời gian khóa

  function render() {
    for (var i = 0; i < dotEls.length; i++) {
      dotEls[i].classList.toggle('on', i < pin.length);
    }
    dots.setAttribute('aria-label', 'Đã nhập ' + pin.length + ' trên ' + LENGTH + ' chữ số');
  }

  function showError(msg) {
    errorEl.textContent = msg;
    errorEl.hidden = false;
  }

  function clearError() {
    errorEl.hidden = true;
    errorEl.textContent = '';
  }

  function setLocked(state) {
    locked = state;
    for (var i = 0; i < controls.length; i++) controls[i].disabled = state;
  }

  function setChecking(state) {
    gate.classList.toggle('is-checking', state);
    unlockLabel.textContent = state ? LABEL_CHECKING : LABEL_IDLE;
  }

  function press(digit) {
    if (locked || pin.length >= LENGTH) return;
    pin += digit;
    clearError();
    render();
    if (pin.length === LENGTH) {
      setTimeout(function () { if (pin.length === LENGTH) submit(); }, 180);
    }
  }

  function erase() {
    if (locked) return;
    pin = pin.slice(0, -1);
    clearError();
    render();
  }

  function success(next, accountName) {
    gate.classList.add('gate--ok');
    hint.textContent = accountName ? 'Chào mừng ' + accountName + ' trở về.' : HINT_OK;
    hint.classList.add('is-ok');
    var wait = reduceMotion ? 0 : 900;
    setTimeout(function () { document.body.classList.add('leaving'); }, Math.max(wait - 400, 0));
    setTimeout(function () { window.location.href = next; }, wait);
  }

  function failure(data) {
    dots.classList.add('is-error');
    if (!reduceMotion) dots.classList.add('shake');
    showError(data.message || MSG_GENERIC);

    setTimeout(function () {
      dots.classList.remove('is-error', 'shake');
      pin = '';
      render();
      if (data.locked) {
        var seconds = Math.max(parseInt(data.retry_after, 10) || 60, 1);
        setTimeout(function () { clearError(); setLocked(false); }, seconds * 1000);
      } else {
        setLocked(false);
      }
    }, 700);
  }

  function submit() {
    if (locked) return;
    if (pin.length < LENGTH) {
      showError('Mật mã gồm ' + LENGTH + ' chữ số.');
      return;
    }

    setLocked(true);
    setChecking(true);
    clearError();
    field.value = pin;

    fetch(form.getAttribute('action') || window.location.pathname, {
      method: 'POST',
      body: new FormData(form),
      credentials: 'same-origin',
      headers: { 'X-Requested-With': 'XMLHttpRequest' }
    })
      .then(function (res) {
        return res.json().then(
          function (data) { return data; },
          function () { return {}; }   // server trả về không phải JSON (ví dụ lỗi CSRF)
        );
      })
      .then(function (data) {
        field.value = '';
        setChecking(false);
        if (data && data.ok && data.next) {
          success(data.next, data.account_name);
        } else {
          failure(data || {});
        }
      })
      .catch(function () {
        field.value = '';
        setChecking(false);
        pin = '';
        render();
        showError(MSG_NETWORK);
        setLocked(false);
      });
  }

  // Bấm trên màn hình
  for (var i = 0; i < keyBtns.length; i++) {
    keyBtns[i].addEventListener('click', function (e) {
      press(e.currentTarget.getAttribute('data-key'));
    });
  }
  backspaceBtn.addEventListener('click', erase);
  unlockBtn.addEventListener('click', submit);

  // Bàn phím thật (máy tính)
  document.addEventListener('keydown', function (e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key && e.key.length === 1 && e.key >= '0' && e.key <= '9') {
      press(e.key);
    } else if (e.key === 'Backspace') {
      erase();
    } else if (e.key === 'Enter' && e.target === document.body) {
      submit();
    }
  });

  // Quay lại bằng nút Back (bfcache): bỏ trạng thái mờ.
  window.addEventListener('pageshow', function () {
    document.body.classList.remove('leaving');
  });

  render();
})();
