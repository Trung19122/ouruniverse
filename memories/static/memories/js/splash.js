// Hiệu ứng mờ dần ngắn khi bấm ENTER OUR WORLD rồi mới chuyển trang.
// Không có JS thì link vẫn hoạt động bình thường.
(function () {
  var link = document.getElementById('enterWorldBtn');
  if (!link) return;

  link.addEventListener('click', function (e) {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    e.preventDefault();
    document.body.classList.add('leaving');
    setTimeout(function () { window.location.href = link.href; }, 450);
  });

  // Quay lại bằng nút Back (bfcache): bỏ trạng thái mờ.
  window.addEventListener('pageshow', function () {
    document.body.classList.remove('leaving');
  });
})();
