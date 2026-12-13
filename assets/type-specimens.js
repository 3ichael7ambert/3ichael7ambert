const preview = document.querySelector('[data-type-preview]');
const specimens = document.querySelectorAll('[data-type-specimen]');
if (preview && specimens.length) {
  const defaults = Array.from(specimens, (specimen) => specimen.textContent);
  preview.hidden = false;
  preview.querySelector('input').addEventListener('input', (event) => {
    const value = event.target.value.trim();
    specimens.forEach((specimen, index) => {
      specimen.textContent = value || defaults[index];
    });
  });
}
