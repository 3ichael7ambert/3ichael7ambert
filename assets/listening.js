(() => {
  const catalog = document.querySelector('.listening');
  if (!catalog) return;
  const rows = [...catalog.querySelectorAll('li')];
  const groups = [...catalog.querySelectorAll('details')];
  const search = catalog.querySelector('input');
  const service = catalog.querySelector('select');
  const status = catalog.querySelector('[role=status]');
  const platforms = [...new Set([...catalog.querySelectorAll('li a')].map(a => a.textContent))];
  platforms.sort().forEach(name => service.add(new Option(name, name)));
  const normalize = s => s.toLowerCase().replace(/[^a-z0-9]/g,'');
  function filter() {
    const term = normalize(search.value);
    let total = 0;
    rows.forEach(row => {
      row.classList.remove('pick');
      row.hidden = !normalize(row.firstElementChild.textContent).includes(term) ||
        (service.value !== '' && ![...row.querySelectorAll('a')].some(a => a.textContent === service.value));
      if (!row.hidden) total++;
    });
    groups.forEach((group,i) => {
      group.hidden = !group.querySelector('li:not([hidden])');
      group.open = !!(term || service.value || !i);
    });
    status.textContent = total ? total + (total === 1 ? ' recording' : ' recordings') : 'No matches. Try another title or service.';
    catalog.querySelector('button').disabled = !total;
  }
  search.oninput = service.onchange = filter;
  catalog.querySelector('button').onclick = () => {
    const visible = rows.filter(r => !r.hidden);
    const pick = visible[Math.floor(Math.random() * visible.length)];
    rows.forEach(r => r.classList.toggle('pick',r === pick));
    pick.closest('details').open = true;
    pick.querySelector('a').focus({preventScroll:true});
    pick.scrollIntoView({block:'center',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'instant':'smooth'});
  };
  catalog.querySelector('.record-search').hidden = false;
  filter();
})();
