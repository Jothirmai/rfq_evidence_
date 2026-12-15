// Opposite assignment by cohort. No respondent sees the same case twice.
export function allocation(cases, cohort) {
  if (cohort !== 0 && cohort !== 1) throw new Error("Invalid cohort");
  const n = cases.length;
  if (n < 2 || n % 2) throw new Error("Use an even number of review tasks");
  const tasks = cases.map((entry, index) => ({
    ...entry, mode: (index + cohort) % 2 === 0 ? "deterministic" : "assisted",
  }));
  return cohort === 1 ? tasks.slice(Math.min(2,n)).concat(tasks.slice(0,Math.min(2,n))) : tasks;
}

export function evidenceOrder(task) {
  const index = task.passages.findIndex(p => p.tag === task.model_suggestion);
  if (task.mode !== "assisted" || index < 1) return task.passages.slice();
  return [task.passages[index], ...task.passages.slice(0, index), ...task.passages.slice(index + 1)];
}

export function score(task, tag, visibleMs, wallMs, opened, searches) {
  if (!Number.isFinite(visibleMs) || !Number.isFinite(wallMs) || visibleMs < 0 || visibleMs > wallMs) {
    throw new Error("Invalid study elapsed time");
  }
  if (tag !== null && !task.passages.some(p => p.tag === tag)) throw new Error("Unknown passage");
  return {
    case: task.id, mode: task.mode, answer: tag, correct: tag === task.reference,
    visible_ms: Math.round(visibleMs), wall_ms: Math.round(wallMs), opened, searches,
  };
}
