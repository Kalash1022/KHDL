import test from 'node:test';
import assert from 'node:assert/strict';
import {scopedRows, validatePriceCohort} from '../dist/price-cohort.js';

test('reviewed price cohort filters only matching observations and rejects mismatches', () => {
  const dataset = {id:'d', manifest:{artifacts:{'observations.csv':'abc'}},
    rows:[{observation_id:'one'}, {observation_id:'two'}, {observation_id:'three'}]};
  const policy = {dataset_id:'d', source_sha256:'abc', source_rows:3, retained_rows:2,
    view_id:'reviewed', excluded_ids:['two']};
  const cohort = validatePriceCohort(dataset, policy);
  assert.deepEqual(scopedRows(dataset.rows, cohort).map(r=>r.observation_id), ['one','three']);
  assert.equal(scopedRows(dataset.rows, null).length, 3);
  for (const invalid of [{...policy, source_sha256:'wrong'}, {...policy, excluded_ids:['missing']},
                         {...policy, excluded_ids:['two','two']}, {...policy, retained_rows:3}])
    assert.throws(() => validatePriceCohort(dataset, invalid));
});
