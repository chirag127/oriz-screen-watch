import test from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, writeFileSync, readFileSync, readdirSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const script = fileURLToPath(new URL('./copy-data.mjs', import.meta.url));
test('dashboard data export includes only the public snapshot, never local state or settings', t => {
  const root = mkdtempSync(join(tmpdir(), 'screen-watch-export-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  mkdirSync(join(root, 'data'));
  mkdirSync(join(root, 'site'));
  writeFileSync(join(root, 'data', 'stocks.json'), '{"ts":"synthetic","stocks":[]}');
  for (const name of ['notify-state.json', 'watchlist.json', '.refresh.lock', '.env.local', '.stocks.tmp']) {
    writeFileSync(join(root, 'data', name), 'SYNTHETIC_PRIVATE_SENTINEL');
  }
  mkdirSync(join(root, 'site', 'dist', 'data'), { recursive: true });
  writeFileSync(join(root, 'site', 'dist', 'data', 'old-private.json'), 'SYNTHETIC_PRIVATE_SENTINEL');
  execFileSync(process.execPath, [script], { cwd: join(root, 'site') });
  assert.deepEqual(readdirSync(join(root, 'site', 'dist', 'data')), ['stocks.json']);
  assert.equal(JSON.parse(readFileSync(join(root, 'site', 'dist', 'data', 'stocks.json'))).ts, 'synthetic');
});
