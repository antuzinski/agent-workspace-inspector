#!/usr/bin/env node
// Run one quota-only monitor per client. Keep its stops separate from the
// general daemon, which also handles network errors and scheduled prompts.
import { join } from 'node:path';
import { homedir } from 'node:os';
import { existsSync, writeFileSync, rmSync, readFileSync } from 'node:fs';

const [client = 'codex', action = 'run'] = process.argv.slice(2);
if (!['codex', 'claude'].includes(client) || !['run', 'status', 'stop'].includes(action)) {
  console.error('node bin/watch-limits.js [codex|claude] [run|status|stop]');
  process.exit(2);
}
const base = process.env.UNSNOOZE_STATE_DIR || join(homedir(), '.unsnooze');
process.env.UNSNOOZE_STATE_DIR = join(base, 'limits-' + client);
const { STATE_DIR, RESUMER_LOCK } = await import('../src/config.js');
const { readState } = await import('../src/state.js');
const { pidAlive } = await import('../src/spawn.js');
const { runResumer } = await import('../src/resumer.js');
const { createWatcher, defaultSources, dispatchCandidate } = await import('../src/watcher.js');
const stop = join(STATE_DIR, 'stop');
function running(lock) {
  try {
    const pid = Number(readFileSync(lock, 'utf8'));
    return pid > 0 && pidAlive(pid);
  } catch { return false; }
}
if (action === 'status') {
  const state = readState();
  console.log(JSON.stringify({ running: running(RESUMER_LOCK),
    lastScan: state.lastQuotaScan && new Date(state.lastQuotaScan),
    sessions: Object.values(state.sessions).map(s => ({
      id: s.sessionId, status: s.status, nextCheck: s.status === 'stopped' ? new Date(s.resetAt) : undefined,
      attempts: s.attempts, error: s.lastError,
    })) }, null, 2));
} else if (action === 'stop') {
  if (running(RESUMER_LOCK)) writeFileSync(stop, '');
} else {
  if (running(RESUMER_LOCK) || running(join(base, 'resumer.lock'))) {
    throw new Error('An Unsnooze resumer is already running for this client');
  }
  rmSync(stop, { force: true });
  const watcher = client === 'claude' ? createWatcher({
    sources: defaultSources().filter(s => s.agent === 'claude').map(s => ({ ...s, usage: null })),
    onStop(candidate) {
      if (!candidate.cwd || !/^[a-f0-9-]{36}$/i.test(candidate.sessionId) || candidate.limitType === 'model') return;
      dispatchCandidate({ ...candidate, limitWatch: true });
    },
  }) : null;
  const signal = { get aborted() { return existsSync(stop); } };
  await runResumer({ persistent: true, watcher, limitAgent: client, signal });
}
