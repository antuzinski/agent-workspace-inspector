// Local observations, not billing estimates. Never store raw tool input here.
import { openSync, fstatSync, readSync, closeSync } from 'node:fs';

export function usageSnapshot(file) {
  if (!file) return null;
  let fd;
  try {
    fd = openSync(file, 'r');
    const size = fstatSync(fd).size;
    const length = Math.min(size, 512 * 1024);
    const bytes = Buffer.alloc(length);
    readSync(fd, bytes, 0, length, size - length);
    const lines = bytes.toString('utf8').split('\n');
    for (let i = lines.length - 1; i >= 0; i--) {
      if (!lines[i].includes('token_count')) continue;
      try {
        const row = JSON.parse(lines[i]);
        if (row.type !== 'event_msg' || row.payload?.type !== 'token_count') continue;
        const info = row.payload.info;
        if (info?.total_token_usage) return {
          observedAt: Date.now(), sourceAt: row.timestamp,
          total: info.total_token_usage, last: info.last_token_usage || null,
          contextWindow: info.model_context_window || null,
        };
      } catch { /* partial tail record */ }
    }
  } catch { /* unavailable observation is not zero usage */ }
  finally { if (fd !== undefined) closeSync(fd); }
  return null;
}

export function pruneObservations(state) {
  state.checkpointObservations = Object.fromEntries(
    Object.entries(state.checkpointObservations || {})
      .sort((a, b) => b[1].savedAt - a[1].savedAt).slice(0, 500),
  );
}

// JEV only supplies scores. Only turn a score into advice when an independently
// observable defect narrows the action; never invent a textual critique.
export function actionableFeedback(checkpoint, evaluation) {
  if (evaluation.status !== 'ok' || evaluation.verdict === 'pass') return [];
  const p = evaluation.probabilities || {};
  const s = checkpoint.semantic;
  const messages = [];
  if (p.next_step_executable < 0.5 && /^(?:continue(?: work| task)?|продолжить(?: работу| задачу)?|далее|дальше|todo)[.!\s]*$/iu.test(s.next_responsibility)) {
    messages.push('next_responsibility содержит только общее «продолжить». Укажи конкретное следующее действие, объект и ожидаемый результат.');
  }
  if (p.sufficient_for_continuation < 0.5 && !s.confirmed.length && !s.changes_artifacts.length && !s.open_issues.length) {
    messages.push('confirmed, changes_artifacts и open_issues пусты. Добавь известные факты или явно укажи, какой информации не хватает; не выдумывай прогресс.');
  }
  return messages;
}
