// Filter the already published directory without sending address text anywhere.
const field = document.querySelector('#street');
const districts = document.querySelector('#districts');
const normalize = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().replace(/[^a-z0-9]/g, '');
const rows = Array.from(document.querySelectorAll('[data-address]'), card => {
  const address = card.dataset.address;
  const quadrant = address.toUpperCase().replaceAll('.', '').match(/\b(NE|NW|SE|SW)\b/)?.[0];
  return {card, quadrant, text: normalize(card.querySelector('h2').textContent + ' ' + address)};
});
let selected = '';
function filter() {
  const query = normalize(field.value);
  let count = 0;
  for (const row of rows) {
    row.card.hidden = !row.text.includes(query) || Boolean(selected && row.quadrant !== selected);
    if (!row.card.hidden) count++;
  }
  for (const button of districts.children) button.setAttribute('aria-pressed', String(button.value === selected));
  document.querySelector('#visible-count').textContent = count
    ? 'Showing ' + count + ' of ' + rows.length + ' listings.'
    : 'No matching listings here. Try a shorter street name or show all.';
}
if (location.pathname.includes('/calgary-')) {
  for (const quadrant of ['NW', 'NE', 'SW', 'SE']) {
    const count = rows.filter(row => row.quadrant === quadrant).length;
    if (!count) continue;
    const button = document.createElement('button');
    button.type = 'button';
    button.value = quadrant;
    button.textContent = quadrant + ' (' + count + ')';
    button.addEventListener('click', () => { selected = selected === quadrant ? '' : quadrant; filter(); });
    districts.append(button);
  }
  field.labels[0].textContent = 'Find a depot by name, street or Calgary quadrant';
}
field.addEventListener('input', filter);
document.querySelector('#reset-list').addEventListener('click', () => {
  selected = '';
  field.value = '';
  filter();
  field.focus();
});
filter();
document.querySelector('#narrow').hidden = rows.length < 2;
