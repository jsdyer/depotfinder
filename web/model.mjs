export function normalize(value) {
  return String(value ?? '').normalize('NFD').replace(/\p{M}/gu,'').toLocaleLowerCase('en-CA').replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
}

export function findDepots(rows, material, place) {
  const words = normalize(place).split(' ').filter(Boolean);
  return rows.filter(row => {
    if (material && !row.materials.includes(material)) return false;
    const postal = normalize(row.postal).replaceAll(' ', '');
    const text = normalize([row.place, row.address, row.name, row.postal, postal, row.source === 'calgary' ? 'Calgary Alberta AB' : 'Manitoba MB'].join(' '));
    return words.every(word => text.includes(word));
  });
}
