import test from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:net';
import { randomUUID } from 'node:crypto';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

test('desktop quota stop waits for both windows and resumes only the original failed turn', async t => {
  const dir = mkdtempSync(join(tmpdir(), 'quota-test-'));
  const pipe = process.platform === 'win32' ? '\\\\.\\pipe\\test-' + randomUUID() : join(dir, 'test.sock');
  const id = randomUUID();
  process.env.UNSNOOZE_STATE_DIR = dir;
  process.env.CODEX_APP_TOOLS_PIPE_PATH = pipe;
  process.env.CODEX_THREAD_ID = id;
  const { watchDesktopConnections } = await import('../src/codex-desktop.js');
  const { dispatchOne, dueForDispatch, verifyOne } = await import('../src/resumer.js');
  const { readState } = await import('../src/state.js');
  let now = Date.now();
  t.mock.method(Date, 'now', () => now);
  const failed = () => ({ id: randomUUID(), status: 'failed', completedAt: now / 1000,
    error: { message: "You've hit your usage limit" } });
  let turn = failed();
  let weekly = 100;
  const sent = [];
  const server = createServer(socket => {
    let buffer = Buffer.alloc(0);
    socket.on('data', data => {
      buffer = Buffer.concat([buffer, data]);
      if (buffer.length < 4 || buffer.length < buffer.readUInt32LE() + 4) return;
      const { method, params } = JSON.parse(buffer.subarray(4));
      let result;
      if (method === 'tools/list') {
        result = { tools: [{ namespace: 'codex_app', name: 'list_threads' }] };
      } else {
        const replies = {
          list_threads: { threads: [{ id, hostId: 'local', kind: 'codex', updatedAt: now, cwd: dir }] },
          read_thread: { turns: [turn] },
          get_usage_limits: { ordinaryUsageAllowed: true, rateLimits: { limitId: 'codex',
            primary: { usedPercent: 1 }, secondary: { usedPercent: weekly } } },
        };
        if (params.tool === 'send_message_to_thread') {
          sent.push(params.arguments.threadId);
          turn = { id: randomUUID(), status: 'completed', completedAt: now / 1000 };
        }
        result = { success: true, contentItems: [{ type: 'inputText', text: JSON.stringify(replies[params.tool] || {}) }] };
      }
      const body = Buffer.from(JSON.stringify({ result }));
      const header = Buffer.alloc(4);
      header.writeUInt32LE(body.length);
      socket.end(Buffer.concat([header, body]));
    });
  });
  await new Promise(resolve => server.listen(pipe, resolve));
  t.after(() => { server.close(); rmSync(dir, { recursive: true, force: true }); });
  const scan = () => watchDesktopConnections({ limitsOnly: true });
  await scan();
  assert.equal(readState().sessions[id].status, 'stopped');
  assert.equal(dueForDispatch().length, 0);
  now += 31000;
  await dispatchOne(dueForDispatch()[0]);
  assert.deepEqual(sent, []);
  weekly = undefined;
  now += 31000;
  await dispatchOne(dueForDispatch()[0]);
  assert.deepEqual(sent, []);
  weekly = 2;
  now += 31000;
  await dispatchOne(dueForDispatch()[0]);
  assert.deepEqual(sent, [id]);
  await verifyOne(id);
  await scan();
  assert.equal(readState().sessions[id].status, 'resumed');
  assert.equal(dueForDispatch().length, 0);
  now += 60000;
  turn = failed();
  await scan();
  now += 31000;
  turn = { id: randomUUID(), status: 'interrupted' };
  await dispatchOne(dueForDispatch()[0]);
  assert.equal(readState().sessions[id].status, 'cancelled');
  assert.deepEqual(sent, [id]);

  const { claudeSource, dispatchCandidate } = await import('../src/watcher.js');
  const claudeId = randomUUID();
  const [candidate] = claudeSource({ roots: [] }).parse([JSON.stringify({
    isApiErrorMessage: true, error: 'rate_limit', cwd: dir, sessionId: claudeId,
    timestamp: new Date(now).toISOString(),
    message: { content: [{ type: 'text', text: "You've hit your 5-hour limit · resets in 2 minutes" }] },
  })]);
  dispatchCandidate({ ...candidate, limitWatch: true });
  const queued = readState().sessions[claudeId];
  assert.ok(queued.resetAt > now);
  now = queued.resetAt + 1;
  let args;
  const mux = { name: 'headless', async newWindow(session, cwd, command) {
    args = command.args;
    return { pane: 'pid:12345' };
  } };
  await dispatchOne(dueForDispatch()[0], { mux });
  assert.deepEqual(args.slice(-5, -1), ['claude', '--print', '--resume', claudeId]);
});
