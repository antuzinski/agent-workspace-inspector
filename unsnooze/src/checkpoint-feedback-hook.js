// Codex hook: silent observations, at most one bounded feedback delivery.
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { readState, updateState } from './state.js';
import { checkpointFor } from './durable-context.js';
import { usageSnapshot } from './checkpoint-observation.js';

export function checkpointFeedbackHook(payload) {
  const event = payload.hook_event_name;
  const session = payload.session_id;
  if (!session || payload.agent_id || !['PreToolUse', 'PostToolUse', 'UserPromptSubmit'].includes(event)) return {};
  const raw = JSON.stringify(payload.tool_input || {});
  const saving = /checkpoint\s+save\s+--stdin/.test(raw);
  const initial = readState();
  const cp = checkpointFor(initial, session);
  const pending = initial.checkpointPendingObservations?.[session];
  const feedback = cp?.quality?.jev;
  const deliver = event !== 'PreToolUse' && cp?.freshness?.status === 'current'
    && feedback?.feedback?.length && !feedback.feedbackDeliveredAt && !cp.quality.repairAttempt;
  if (!saving && !pending && !deliver) return {};
  const snapshot = usageSnapshot(payload.transcript_path);
  let message;
  updateState(state => {
    state.checkpointPendingObservations ||= {};
    if (saving && event === 'PreToolUse') {
      state.checkpointPendingObservations[session] = {
        startedAt: Date.now(), toolId: payload.tool_use_id || null,
        previousCheckpointId: cp?.checkpointId || null,
        commandChars: raw.length, before: snapshot,
      };
      // Bound abandoned observations too.
      for (const [key, value] of Object.entries(state.checkpointPendingObservations)) {
        if (Date.now() - value.startedAt > 86400000) delete state.checkpointPendingObservations[key];
      }
    }
    const active = state.checkpointPendingObservations[session];
    if (active && event === 'PostToolUse'
        && ((active.toolId && active.toolId === payload.tool_use_id) || (!active.toolId && saving))) {
      const current = checkpointFor(state, session);
      const record = state.checkpointObservations?.[current?.checkpointId];
      if (record && current.checkpointId !== active.previousCheckpointId) {
        Object.assign(record, {
          commandChars: active.commandChars, beforeTool: active.before, afterTool: snapshot,
          usageMeaning: 'Adjacent counters; generation may precede pre-hook, post-hook may lag. Not checkpoint billing.',
        });
      }
      delete state.checkpointPendingObservations[session];
    }
    const current = checkpointFor(state, session);
    const judgment = current?.quality?.jev;
    if (deliver && current?.checkpointId === cp.checkpointId && !judgment.feedbackDeliveredAt) {
      judgment.feedbackDeliveredAt = Date.now();
      const evaluation = state.jevEvaluations?.[current.checkpointId];
      if (evaluation) evaluation.feedbackDeliveredAt = judgment.feedbackDeliveredAt;
      message = `Локальная проверка checkpoint (${current.checkpointId}), поддержанная оценкой JEV: ${judgment.feedback.join(' ')} Исправь только эту запись один раз обычной командой checkpoint save. Если замечание неприменимо, не меняй запись. Не перепроверяй всю задачу, не ищи дополнительные источники и не жди новой оценки. Не выводи служебное замечание пользователю.`;
    }
    return state;
  });
  return message ? { hookSpecificOutput: { hookEventName: event, additionalContext: message } } : {};
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  let raw = '';
  process.stdin.setEncoding('utf8');
  process.stdin.on('data', chunk => { raw += chunk; });
  process.stdin.on('end', () => {
    try { console.log(JSON.stringify(checkpointFeedbackHook(JSON.parse(raw)))); }
    catch { console.error('Checkpoint observation hook unavailable; task may continue.'); console.log('{}'); }
  });
}
