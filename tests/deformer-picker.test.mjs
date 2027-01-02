import test from 'node:test';
import assert from 'node:assert/strict';
import * as catalog from '../app/unweave/web/js/core/constants.js';
import * as picker from '../app/unweave/web/js/features/plan-model.js';

const ids = 'drums bass vocals piano ac_guitar e_guitar wind pitched_perc keys sitar sfx strings'.split(' ');

test('DeFormer uses upstream IDs and mixer labels without changing automatic plans', () => {
  assert.deepEqual(catalog.DEFORMER_STEMS?.map(([id]) => id), ids);
  assert.deepEqual(picker.STEM_ORDER, catalog.DEFAULT_STEMS);
  for (const id of ids) assert.equal(catalog.STEM_LABEL_KEYS[id], `stem.${id}`);
});

test('switching models never leaks incompatible stems or model into automatic and karaoke requests', () => {
  assert.equal(typeof picker.quickRequest, 'function');
  const selected = ['guitar', 'ac_guitar', 'lead', 'rhythm', 'e_guitar'];
  for (const model of ['deformer-s', 'deformer-m']) {
    assert.deepEqual(picker.quickRequest('custom', model, selected),
      {preset: 'custom', model, stems: ['ac_guitar', 'e_guitar']});
    assert.deepEqual(picker.quickRequest('vocals', model, selected), {preset: 'vocals', stems: ['guitar']});
  }
  assert.deepEqual(picker.quickRequest('custom', 'auto', selected), {preset: 'custom', stems: ['guitar']});
});
