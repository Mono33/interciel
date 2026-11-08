// Pure domain functions: safe to test without a browser or an AI provider.
export const DESTINATIONS = ['law', 'concern', 'changes', 'consultations'];
export const SOURCES = Object.freeze({
  article3: { title: 'Senato della Repubblica · Articolo 3', url: 'https://www.senato.it/istituzione/la-costituzione/principi-fondamentali/articolo-3', jurisdiction: 'IT', checkedAt: '2026-11-07', reviewStatus: 'pending', reviewedAt: null },
  environment: { title: 'Gazzetta Ufficiale · L. cost. 11 febbraio 2022, n. 1', url: 'https://www.gazzettaufficiale.it/eli/id/2022/02/22/22G00019/sg', jurisdiction: 'IT', checkedAt: '2026-11-07', reviewStatus: 'pending', reviewedAt: null },
  unar: { title: 'UNAR · Contact Center', url: 'https://unar.pcm.gov.it/portale/contact-center', jurisdiction: 'IT', checkedAt: '2026-11-07', checkMethod: 'official-search-index', reviewStatus: 'pending', reviewedAt: null },
  eu: { title: 'European Commission · Have your say', url: 'https://have-your-say.ec.europa.eu/', jurisdiction: 'EU', checkedAt: '2026-11-07', reviewStatus: 'pending', reviewedAt: null },
  italy: { title: 'Governo italiano · Consultazione', url: 'https://www.consultazione.gov.it/it/', jurisdiction: 'IT', checkedAt: '2026-11-07', reviewStatus: 'pending', reviewedAt: null },
  emergency: { title: 'Ministero degli Affari Esteri · Servizio 112', url: 'https://www.esteri.it/it/servizi-opportunita/italiani-all-estero/assistenzaconsolare/servizio-112/', jurisdiction: 'EU', checkedAt: '2026-11-07', reviewStatus: 'pending', reviewedAt: null }
});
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
  if (!c.adult || c.safe !== 'yes') return [];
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
