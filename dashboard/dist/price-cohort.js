// Scope a verified source dataset to the separately reviewed price view.
export function validatePriceCohort(dataset, policy) {
  if (!dataset || !policy || policy.dataset_id !== dataset.id ||
      policy.source_sha256 !== dataset.manifest?.artifacts?.['observations.csv'] ||
      !Array.isArray(policy.excluded_ids) || policy.source_rows !== dataset.rows.length ||
      !Number.isInteger(policy.retained_rows)) throw new Error('Tập rà soát giá không khớp dataset đang mở.');
  const excluded = new Set(policy.excluded_ids);
  const observed = new Set(dataset.rows.map(row => row.observation_id));
  if (excluded.size !== policy.excluded_ids.length || observed.size !== dataset.rows.length ||
      [...excluded].some(id => !observed.has(id)) || policy.retained_rows !== dataset.rows.length - excluded.size)
    throw new Error('Danh sách tin rà soát giá không khớp dataset đang mở.');
  return {excluded, viewId: policy.view_id, retained: policy.retained_rows};
}

export function scopedRows(rows, cohort) {
  return cohort ? rows.filter(row => !cohort.excluded.has(row.observation_id)) : rows;
}
