(() => {
  const find = id => document.getElementById(id);
  const rows = Array.from(find('versions').children);
  const input = find('query');
  const series = find('series');
  const more = find('more');
  const pageSize = 8;
  let limit = pageSize;

  function render() {
    const query = input.value.trim().toLowerCase().replace(/^v/, '');
    let matches = 0;
    for (const row of rows) {
      const match = (!series.value || row.dataset.series === series.value)
        && row.dataset.tag.toLowerCase().includes(query);
      if (match) matches += 1;
      row.hidden = !match || matches > limit;
      if (row.hidden) row.querySelector('details').open = false;
    }
    find('count').textContent = matches;
    find('empty').hidden = matches !== 0;
    more.hidden = matches <= limit;
  }

  function filter() {
    limit = pageSize;
    render();
  }
  input.addEventListener('input', filter);
  series.addEventListener('change', filter);
  find('clear').addEventListener('click', () => {
    input.value = series.value = '';
    filter();
    input.focus();
  });
  more.addEventListener('click', () => {
    const shown = rows.filter(row => !row.hidden).length;
    limit += pageSize;
    render();
    const next = rows.filter(row => !row.hidden)[shown];
    if (next) next.querySelector('a').focus({preventScroll: true});
  });

  for (const button of document.querySelectorAll('.hash button')) {
    const code = button.previousElementSibling;
    let timer;
    button.hidden = false;
    button.addEventListener('click', async () => {
      try {
        await navigator.clipboard.writeText(code.textContent);
        button.textContent = '已复制';
      } catch {
        const range = document.createRange();
        range.selectNodeContents(code);
        const selection = window.getSelection();
        selection.removeAllRanges();
        selection.addRange(range);
        button.textContent = '已选中，请手动复制';
      }
      clearTimeout(timer);
      timer = setTimeout(() => { button.textContent = '复制校验值'; }, 2500);
    });
  }
  find('filters').hidden = false;
  render();
  window.addEventListener('pageshow', render);
})();
