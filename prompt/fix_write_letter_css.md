# Task: Fix broken "Write Letter" page styling (keepsake section) in the `memories` Django app

## Symptoms (seen in the browser)
On `memories/write_letter.html`:
1. Two huge black shapes appear: the inline SVG icons inside `.keepsake-heading label` (paperclip) and `.keepsake-upload-label` (image icon) render at full size.
2. The native browser file input ("Choose file / No file chosen") is visible instead of being hidden.
3. The Polaroid preview (`#keepsake-polaroid`) is visible with a broken image and the alt text "Ảnh đính kèm" even though no file is selected.
4. The "Kỷ vật đính kèm" title and the `0/1 ảnh` counter are unstyled (no yellow color, no uppercase, no flex layout).
5. The label "Chọn ảnh đính kèm" is rendered as a plain uppercase label instead of a pill-shaped button.

## Diagnosis (already verified by reading the files)
- `write_letter.html`, `write_letter.js` and `forms.py` are CORRECT. Do NOT rewrite their logic.
  - `LoveLetterCreateForm.attachment` already uses `class="keepsake-upload__input"`.
  - The JS already toggles `is-empty` on `#keepsake-preview` and `hidden` on `#keepsake-polaroid`.
- `static/memories/css/write_letter.css` in the repo already contains all `.keepsake-*` rules.
- The browser is therefore most likely loading a STALE or DIFFERENT copy of `write_letter.css` that lacks the `.keepsake-*` rules (the rest of the page looks fine because those rules exist in the older version).

## Steps

### 1. Find which CSS file is actually being served
- Locate every copy of `write_letter.css` in the project (e.g. `memories/static/memories/css/`, `static/`, `staticfiles/`, any `STATIC_ROOT`).
- Check `settings.py`: `STATIC_URL`, `STATICFILES_DIRS`, `STATIC_ROOT`, `STATICFILES_STORAGE` / `STORAGES` (e.g. ManifestStaticFilesStorage, WhiteNoise).
- Report which copy is the source of truth and which are outdated.
- Make sure the served file contains `.keepsake-polaroid`, `.keepsake-upload__input`, `.keepsake-upload-label`. If a stale copy exists in `STATIC_ROOT`/`staticfiles`, regenerate it with `python manage.py collectstatic --noinput --clear` (or delete the stale file). Do not hand-edit generated files.

### 2. Cache busting
In `memories/base.html` / the `extra_css` block of `write_letter.html`, make sure the stylesheet URL changes when the file changes. If the project does not use a hashed static storage, append a version query string, e.g. `{% static 'memories/css/write_letter.css' %}?v=2`.

### 3. Defensive hardening (small, safe changes only)
- In `write_letter.html`, add explicit size attributes to both inline SVGs so they can never blow up if CSS fails to load:
  - paperclip SVG in `.keepsake-heading label`: `width="14" height="14"`
  - image SVG in `.keepsake-upload-label`: `width="16" height="16"`
- In `write_letter.css`, append at the end of the keepsake rules:
  ```css
  #keepsake-image:not([src]) { display: none; }
  .keepsake-upload-label { text-transform: none; letter-spacing: normal; }
  ```
  (the second rule prevents `.keepsake-section > label` from restyling the upload pill.)

### 4. Verify
- Run the dev server, open the write-letter page, hard refresh.
- Confirm in DevTools (Network tab) that `write_letter.css` returns 200 and contains `.keepsake-polaroid`.
- Confirm: no native file input visible; no Polaroid while empty; SVG icons are small; title is yellow/uppercase; counter reads `0/1 ảnh`.
- Select an image: Polaroid appears with preview, counter becomes `1/1 ảnh`, upload button text becomes "Thay đổi hình ảnh kỷ niệm". Click the × button: everything resets.
- Check at 375px width and desktop width.

## Constraints
- Do not change form field names, IDs, or the JS logic.
- Do not change the visual design beyond what is needed for these fixes.
- Summarize at the end: which file was stale, what you changed, and what you verified.
