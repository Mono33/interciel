// Pure domain functions: safe to test without a browser or an AI provider.
export const DESTINATIONS = ['law', 'concern', 'changes', 'consultations'];
export let SOURCES = Object.freeze({});
export let CONTENT = null;
export function installContent(data) {
  if(data.schemaVersion!==1 || !data.version || !data.sources || !data.articles?.article3) throw new Error('Unsupported content registry');
  CONTENT=data;
  SOURCES=Object.freeze(data.sources);
}
export function sourceUrl(id) {
  if (!Object.hasOwn(SOURCES, id)) throw new Error('Unknown source ID');
  return SOURCES[id].url;
}
export function emptyConcern() {
  return { step: 0, adult: false, safe: '', kind: '', context: '', when: '', account: '', goal: '', draft: null, reviewed: false };
}
export function canContinue(c) {
  if (c.step === 0) return c.adult && c.safe === 'yes';
  if (!c.adult || c.safe !== 'yes') return false;
  if (!['unequal', 'other', 'unsure'].includes(c.kind)
      || !['work', 'housing', 'services', 'education', 'online', 'other'].includes(c.context)) return false;
  if (c.step === 1) return true;
  return [2, 3].includes(c.step) && c.account.trim().length >= 10 && c.account.length <= 3000;
}
export function routeIds(c) {
  // Descriptive directory entry only; no assessment of the user's narrative.
  if (!c.adult || c.safe !== 'yes' || SOURCES.unar?.status !== 'active' || CONTENT?.concernRoutes.unar.status !== 'active') return [];
  return ['unequal', 'unsure'].includes(c.kind) ? ['unar'] : [];
}
export function createDraft(c, labels) {
  return `${labels.draftTitle}\n${labels.notSubmitted}\n\n${labels.context}: ${labels.contexts[c.context] || c.context}\n${labels.when}: ${c.when.trim() || labels.notSpecified}\n\n${labels.account}:\n${c.account.trim()}\n\n${labels.goal}:\n${c.goal.trim() || labels.notSpecified}\n\n${labels.draftFooter}`;
}
export function escapeHTML(value) {
  return String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

// Keyword navigation only; no incident classification or generated advice.
const COLLECTION = [
  { route: 'law/article-3', label: 'Equality · Article 3', terms: ['equality', 'constitution', 'rights', 'law', 'article 3', 'dignity'] },
  { route: 'concern', label: 'Raise a concern', terms: ['housing', 'work', 'discrimination', 'concern', 'help', 'report'] },
  { route: 'changes', label: 'Law changes · a historical example', terms: ['changes', 'environment', 'amendment'] },
  { route: 'consultations', label: 'Public consultations · official directories', terms: ['consultations', 'public decisions', 'participation', 'participate'] }
];
export function searchCollection(query) {
  const words = String(query).toLowerCase().match(/[a-z0-9]+/g) || [];
  const normalized = ` ${words.join(' ')} `;
  if (!words.length) return [];
  return COLLECTION.filter(entry => entry.terms.some(term => normalized.includes(` ${term} `)))
    .map(({ route, label }) => ({ route, label }));
}
