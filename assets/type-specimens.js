const preview = document.querySelector('[data-type-preview]');
const specimens = Array.from(document.querySelectorAll('[data-type-specimen]'));
if (preview && specimens.length) {
  const input = preview.querySelector('[data-type-text]');
  const size = preview.querySelector('[data-type-size]');
  const sizeLabel = preview.querySelector('output');
  const defaults = specimens.map((specimen) => specimen.textContent);
  const grid = specimens[0].closest('.tools-grid');

  function updateText() {
    const value = input.value.trim();
    specimens.forEach((specimen, index) => {
      specimen.textContent = value || defaults[index];
    });
  }

  function updateSize() {
    grid.style.setProperty('--specimen-size', `${Number(size.value) / 16}rem`);
    sizeLabel.value = `${size.value}px`;
  }

  preview.hidden = false;
  input.addEventListener('input', updateText);
  size.addEventListener('input', updateSize);
  preview.addEventListener('click', (event) => {
    const preset = event.target.closest('button[data-sample]');
    if (!preset) return;
    input.value = preset.dataset.sample;
    if (!input.value) {
      size.value = size.defaultValue;
      updateSize();
    }
    updateText();
  });
}
