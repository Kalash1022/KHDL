import {REVIEW_DATASET, REVIEW_SOURCE_SHA256, TITLE_BRAND_DECISIONS} from './brand-title-decisions.js';

// Only spelling variants of the same category; do not group different marques.
const ALIASES = new Map([
  ['rolls royce', 'Rolls-Royce'], ['rolls-royce', 'Rolls-Royce'],
  ['mini', 'MINI'], ['lynk & co', 'Lynk & Co'], ['lynk&co', 'Lynk & Co'],
  ['baic', 'BAIC'], ['hãng khác', 'Hãng khác'],
]);

export function reviewBrands(dataset) {
  const verified = dataset.id === REVIEW_DATASET &&
    dataset.manifest?.artifacts?.['observations.csv'] === REVIEW_SOURCE_SHA256;
  const rows = dataset.rows.map(row => {
    const original = row.brand;
    const nfc = typeof original === 'string' ? original.normalize('NFC').trim() : original;
    let brand = nfc ? (ALIASES.get(nfc.toLocaleLowerCase('vi')) || nfc) : nfc;
    let method = brand !== original ? 'Chuẩn hóa cách viết' : '';
    const decision = verified && row.source === 'chotot' && brand === 'Hãng khác'
      ? TITLE_BRAND_DECISIONS[row.observation_id] : null;
    if (decision && decision.title === row.title) {
      brand = decision.brand;
      method = 'Bổ sung từ tiêu đề đã rà soát';
    }
    return {...row, brand, brand_original: original, brand_review_method: method};
  });
  return {...dataset, rows, originalRows: dataset.rows};
}
