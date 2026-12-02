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
