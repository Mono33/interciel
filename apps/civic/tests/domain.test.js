import test from 'node:test';
import assert from 'node:assert/strict';
import { DESTINATIONS, SOURCES, installContent, sourceUrl, emptyConcern, canContinue, routeIds, createDraft, escapeHTML } from '../public/assets/domain.js';

const {readFile}=await import('node:fs/promises');
installContent(JSON.parse(await readFile(new URL('../content/registry.json',import.meta.url),'utf8')));

const ready = () => ({ ...emptyConcern(), adult: true, safe: 'yes', kind: 'unequal', context: 'housing', account: 'Fictional example: I want to understand my options.' });

test('all four permanent entry points remain available', () => {
  assert.deepEqual(DESTINATIONS, ['law', 'concern', 'changes', 'consultations']);
});
test('unknown source IDs cannot become external destinations', () => {
  for (const id of ['unknown', '__proto__', 'constructor', 'https://example.com']) assert.throws(() => sourceUrl(id));
  for (const source of Object.values(SOURCES)) {
    assert.equal(new URL(source.url).protocol, 'https:');
    assert.equal(source.reviewStatus, 'pending');
    assert.equal(source.reviewedAt, null);
  }
});
test('urgent help and eligibility gate every step', () => {
  for (let step = 0; step < 5; step++) {
    assert.equal(canContinue({ ...ready(), step, adult: false }), false);
    assert.equal(canContinue({ ...ready(), step, safe: 'no' }), false);
  }
  assert.equal(canContinue(emptyConcern()), false);
  assert.equal(canContinue(ready()), true);
});
test('unknown categories and settings fail closed', () => {
  assert.equal(canContinue({ ...ready(), step: 1, kind: 'unknown' }), false);
  assert.equal(canContinue({ ...ready(), step: 1, context: 'unknown' }), false);
  assert.equal(canContinue({ ...ready(), step: 1 }), true);
});
test('narrative bounds and terminal steps are enforced', () => {
  for (const account of ['', '   short ', 'x'.repeat(3001)]) assert.equal(canContinue({ ...ready(), step: 2, account }), false);
  assert.equal(canContinue({ ...ready(), step: 2, account: 'x'.repeat(3000) }), true);
  assert.equal(canContinue({ ...ready(), step: 4 }), false);
  assert.equal(canContinue({ ...ready(), step: 99 }), false);
});
test('directory suggestions do not classify the narrative', () => {
  assert.deepEqual(routeIds(ready()), ['unar']);
  assert.deepEqual(routeIds({ ...ready(), kind: 'unsure' }), ['unar']);
  for (const overrides of [{kind:'other'}, {kind:'unknown'}, {adult:false}, {safe:'no'}]) assert.deepEqual(routeIds({ ...ready(), ...overrides }), []);
  assert.deepEqual(routeIds({ ...ready(), account: 'Entirely different fictional account.' }), ['unar']);
});
test('draft keeps the account and uncertainty without inventing allegations', () => {
  const account = 'I am unsure what happened.\nThe fictional employee said "maybe".';
  const labels = {draftTitle:'My draft', notSubmitted:'NOT SUBMITTED', context:'Setting', contexts:{housing:'Housing'}, when:'Time', notSpecified:'Not specified', account:'Account', goal:'Goal', draftFooter:'No organisation has received this draft.'};
  const draft = createDraft({ ...ready(), account, goal:'Understand my options' }, labels);
  assert.ok(draft.includes(account));
  assert.ok(draft.includes('NOT SUBMITTED'));
  assert.ok(draft.includes('No organisation has received this draft.'));
  assert.ok(draft.includes('Time: Not specified'));
});
test('user markup is escaped before HTML rendering', () => {
  assert.equal(escapeHTML('</textarea><img src=x onerror="alert(1)"> & \'x\''), '&lt;/textarea&gt;&lt;img src=x onerror=&quot;alert(1)&quot;&gt; &amp; &#39;x&#39;');
});
test('new sessions share no concern state', () => {
  const first = emptyConcern(); first.account = 'Fictional private text'; first.reviewed = true;
  assert.equal(emptyConcern().account, '');
  assert.equal(emptyConcern().reviewed, false);
});

test('collection search finds topics in a question without generating an assessment', async () => {
  const { searchCollection } = await import('../public/assets/domain.js');
  assert.deepEqual(searchCollection('What does EQUALITY mean?'), [{route:'law/article-3',label:'Equality · Article 3'}]);
  assert.deepEqual(searchCollection('I want help with housing').map(x=>x.route), ['concern']);
  assert.deepEqual(searchCollection('law changes').map(x=>x.route), ['law/article-3','changes']);
  assert.deepEqual(searchCollection('How can I participate?').map(x=>x.route), ['consultations']);
  for (const query of ['', '   ', '...', 'unlisted topic', 'homework']) assert.deepEqual(searchCollection(query), []);
  assert.deepEqual(searchCollection('<img src=x onerror=alert(1)>'), []);
  assert.ok(searchCollection('equality housing').every(x=>Object.keys(x).join(',')==='route,label'));
});
