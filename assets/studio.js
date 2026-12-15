(() => {
  const picker = document.querySelector('[data-studio-theme]');
  const appearance = window.portfolioAppearance;
  if (picker && appearance) {
    picker.value = appearance.theme;
    picker.closest('label').hidden = false;
    picker.addEventListener('change', () => {
      appearance.theme = picker.value;
      window.applyPortfolioTheme(picker.value);
      try { localStorage.setItem('portfolio-appearance', JSON.stringify(appearance)); } catch {}
    });
  }
  const filters = document.querySelector('[data-book-filters]');
  if (!filters) return;
  const search = filters.querySelector('[data-release-search]');
  const shelf = filters.querySelector('[data-book-shelf]');
  const readable = filters.querySelector('[data-book-readable]');
  const cards = [...document.querySelectorAll('[data-release-card]')];
  const result = document.querySelector('[data-release-status]');
  const totals = result.textContent;
  filters.hidden = false;

  function filterBooks() {
    const query = search.value.trim().toLocaleLowerCase();
    let count = 0;
    for (const card of cards) {
      card.hidden = (Boolean(shelf.value) && card.dataset.shelf !== shelf.value)
        || (readable.checked && card.dataset.readable !== 'true')
        || !card.textContent.toLocaleLowerCase().includes(query);
      if (!card.hidden) count++;
    }
    result.textContent = query || shelf.value || readable.checked
      ? `${count} ${count === 1 ? 'book' : 'books'} found`
      : totals;
  }
  search.addEventListener('input', filterBooks);
  shelf.addEventListener('change', filterBooks);
  readable.addEventListener('change', filterBooks);
})();
(() => {
  const spot = document.querySelector('.resume-book');
  if (!spot) return;
  window.addEventListener('pageshow', () => {
    try {
      const id = localStorage.getItem('last-edition');
      const card = [...document.querySelectorAll('[data-edition]')].find(x => x.dataset.edition === id);
      const page = Number(localStorage.getItem('portfolio-reader:'+id));
      if (!card || page < 2) return;
      const link = document.createElement('a');
      link.className = 'button';
      link.href = '/reader/?book='+encodeURIComponent(id);
      link.textContent = 'Continue on page '+page;
      spot.replaceChildren(card.querySelector('span').textContent,link);
      spot.hidden = false;
    } catch {}
  });
})();
