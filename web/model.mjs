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
