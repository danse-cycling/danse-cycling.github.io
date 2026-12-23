const newsList = document.querySelector('#news-list');
const searchForm = document.querySelector('.news-search');
const queryInput = document.querySelector('#news-query');
const clearButton = document.querySelector('#news-clear');
const sortInput = document.querySelector('#news-sort');
const resultCount = document.querySelector('#news-count');
const emptyMessage = document.querySelector('#news-empty');

const articles = Array.from(newsList.children, (row) => {
  const date = row.querySelector('time').dateTime;
  const title = row.querySelector('.news-headline').textContent;
  return { row, date, searchText: normalize(`${title} ${date} ${date.replaceAll('-', '.')}`) };
});
const oldestFirst = [...articles].sort((left, right) => left.date.localeCompare(right.date));

const params = new URLSearchParams(window.location.search);
queryInput.value = params.get('q') ?? '';
sortInput.value = params.get('sort') === 'oldest' ? 'oldest' : 'newest';

function normalize(text) {
  return text.normalize('NFKC').toLowerCase();
}

function updateResults() {
  const query = queryInput.value.trim();
  const terms = normalize(query).split(/\s+/).filter(Boolean);
  let matches = 0;
  for (const article of articles) {
    const visible = terms.every((term) => article.searchText.includes(term));
    article.row.hidden = !visible;
    if (visible) matches += 1;
  }

  resultCount.textContent = terms.length ? `검색 결과 ${matches}건` : `전체 기사 ${matches}건`;
  newsList.hidden = matches === 0;
  emptyMessage.hidden = matches > 0;
  clearButton.hidden = queryInput.value.length === 0;

  const url = new URL(window.location.href);
  if (query) url.searchParams.set('q', query);
  else url.searchParams.delete('q');
  if (sortInput.value === 'oldest') url.searchParams.set('sort', 'oldest');
  else url.searchParams.delete('sort');
  if (url.href !== window.location.href) window.history.replaceState(null, '', url);
}

function reorderArticles() {
  const sorted = sortInput.value === 'oldest' ? oldestFirst : articles;
  newsList.append(...sorted.map(({ row }) => row));
}

queryInput.addEventListener('input', updateResults);
searchForm.addEventListener('submit', (event) => {
  event.preventDefault();
  updateResults();
});
clearButton.addEventListener('click', () => {
  queryInput.value = '';
  queryInput.focus();
  updateResults();
});
sortInput.addEventListener('change', () => {
  reorderArticles();
  updateResults();
});

if (sortInput.value === 'oldest') reorderArticles();
updateResults();
document.querySelector('.news-controls').hidden = false;
