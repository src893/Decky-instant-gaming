import assert from 'node:assert/strict';
import { test } from 'node:test';
import { loadTs } from './support.mjs';

const { parseScanReport } = await loadTs('src/domain/scan.ts');

test('a valid scan report is returned as is', () => {
  assert.deepEqual(parseScanReport({ total: 5, matched: 3, extra: 1 }), { total: 5, matched: 3 });
});

for (const bad of [null, undefined, 'x', {}, { total: '5', matched: 1 }, { total: 2, matched: 3 }, { total: -1, matched: 0 }, { total: 1.5, matched: 1 }]) {
  test(`an invalid scan report is rejected: ${JSON.stringify(bad)}`, () => {
    assert.throws(() => parseScanReport(bad), TypeError);
  });
}
