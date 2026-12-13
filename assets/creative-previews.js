for (const button of document.querySelectorAll('[data-video-preview]')) {
  button.hidden = false;
  button.addEventListener('click', () => {
    const player = document.createElement('iframe');
    player.src = `https://www.youtube-nocookie.com/embed/${button.dataset.videoPreview}?autoplay=1`;
    player.title = button.textContent.trim();
    player.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
    player.allowFullscreen = true;
    player.referrerPolicy = 'strict-origin-when-cross-origin';
    button.closest('.demo-preview').replaceWith(player);
    player.focus();
  }, { once: true });
}

const chroma = document.querySelector('[data-chroma-preview]');
if (chroma) {
  const comparison = chroma.querySelector('.chroma-stage');
  const wipe = chroma.querySelector('input[type="range"]');
  const background = chroma.querySelector('select');
  const updateWipe = () => {
    comparison.style.setProperty('--source-width', `${wipe.value}%`);
    wipe.setAttribute('aria-valuetext', `${wipe.value}% blue-screen source`);
  };
  wipe.addEventListener('input', updateWipe);
  background.addEventListener('change', () => { comparison.dataset.background = background.value; });
  chroma.querySelector('.chroma-controls').hidden = false;
  updateWipe();
}
