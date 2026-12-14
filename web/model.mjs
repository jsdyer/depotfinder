export function normalize(value) {
  return String(value ?? '').normalize('NFD').replace(/\p{M}/gu,'').toLocaleLowerCase('en-CA').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
}

// Older callers can still search the original edition by province abbreviation.
const originalAreas = {calgary: 'Calgary Alberta AB', manitoba: 'Manitoba MB'};

export function findDepots(rows, material, place, cityPreset = null, sources = {}) {
  const query = normalize(place);
  const words = query.split(' ').filter(Boolean);
  return rows.filter(row => {
    if (material && !row.materials.includes(material)) return false;
    if (cityPreset?.scope === 'source') return row.source === cityPreset.source;
    if (cityPreset) return normalize(row.place) === query && (!cityPreset.source || row.source === cityPreset.source);
    const postal = normalize(row.postal).replaceAll(' ', '');
    const text = normalize([row.place, row.address, row.name, row.postal, postal, sources[row.source]?.search_terms ?? originalAreas[row.source] ?? row.source].join(' '));
    return words.every(word => text.includes(word));
  });
}

// Count listings, even if two share an address. Each label counts once per listing.
export function overlap(rows, selected) {
  const matches = rows.filter(row => selected.every(label => row.materials.includes(label)));
  const counts = new Map();
  for (const row of matches) {
    for (const label of new Set(row.materials)) {
      if (!selected.includes(label)) counts.set(label, (counts.get(label) || 0) + 1);
    }
  }
  const bars = Array.from(counts, ([label, count]) => ({label, count}))
    .sort((a,b) => b.count - a.count || a.label.localeCompare(b.label, 'en-CA'));
  return {matches, bars};
}

export function namedExample(examples, directory, city, selected) {
  return examples.find(ex => {
    const required = [ex.material, ...(ex.also || [])];
    return ex.source === directory && (ex.scope === 'source' ? !city : ex.place === city)
      && selected.length === required.length && selected.every(item => required.includes(item));
  });
}

// Search the current place filter. Never combine different program directories.
// One representative of each (directory, community, coverage) is enough to
// optimize the number of labels covered, then stops, then same-town ties.
export function splitBasket(rows, selected) {
  const labels = [...new Set(selected)];
  const choices = new Map();
  for (const row of rows) {
    const items = labels.filter(label => row.materials.includes(label));
    if (!items.length) continue;
    const key = JSON.stringify([row.source, row.place, items]);
    if (!choices.has(key)) choices.set(key, {row, items});
  }

  const options = [...choices.values()];
  let stops = [], covered = 0, oneTown = false;
  function consider(first, second) {
    if (second && first.row.source !== second.row.source) return;
    const extra = second?.items.filter(item => !first.items.includes(item)) || [];
    const count = first.items.length + extra.length;
    const same = Boolean(first.row.place && first.row.place === second?.row.place);
    if (count < covered || (count === covered && (!second || stops.length === 1 || oneTown || !same))) return;
    stops = [first];
    if (extra.length) stops.push({row:second.row, items:extra});
    covered = count;
    oneTown = same;
  }

  for (const first of options) consider(first);
  if (covered < labels.length) {
    for (let i=0; i<options.length; i++) {
      for (let j=i+1; j<options.length; j++) consider(options[i], options[j]);
      if (covered === labels.length && oneTown) break;
    }
  }
  const missing = labels.filter(label => !stops.some(stop => stop.items.includes(label)));
  return {stops, missing};
}
