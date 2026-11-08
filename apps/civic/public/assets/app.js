import { DESTINATIONS, searchCollection, SOURCES, CONTENT, installContent, sourceUrl, emptyConcern, canContinue, routeIds, createDraft, escapeHTML as esc } from './domain.js';
import { ChatSession } from './conversation.js';

const icons = {
  home: '<path d="m3 10 9-7 9 7v10H3z"/><path d="M9 20v-7h6v7"/>',
  law: '<path d="M12 5v15M3 4c4-1 7 0 9 2 2-2 5-3 9-2v15c-4-1-7 0-9 2-2-2-5-3-9-2z"/>',
  concern: '<path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6z"/><path d="m8 12 3 3 5-6"/>',
  changes: '<path d="M5 3h10l4 4v14H5zM14 3v5h5M8 12h8M8 16h6"/>',
  consultations: '<path d="M4 7h16v10H9l-5 4zM8 11h8M8 14h5"/>',
  arrow: '<path d="M4 12h16m-6-6 6 6-6 6"/>',
  back: '<path d="M20 12H4m6-6-6 6 6 6"/>',
  search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>',
  external: '<path d="M14 3h7v7m0-7L10 14M11 5H4v15h15v-7"/>',
  lock: '<rect x="5" y="10" width="14" height="11" rx="3"/><path d="M8 10V7a4 4 0 0 1 8 0v3m-4 4v3"/>',
  check: '<path d="m5 12 4 4L19 6"/>',
  globe: '<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-10v1"/>',
  download: '<path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>'
};
const icon = (name, cls = '') => `<svg class="icon ${cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons[name] || icons.info}</svg>`;
const titles = {home: 'Your starting point', law: 'Know the law', concern: 'Raise a concern', changes: 'Law changes', consultations: 'Public consultations', about: 'About this preview'};
const descriptions = {
  law: 'Make sense of your rights, the law, and the institutions around you.',
  concern: 'Explore your options and prepare an account, at your own pace.',
  changes: 'Understand what changed, when it applies, and why it matters.',
  consultations: 'Discover how public decisions are made and how to take part.'
};
const contextLabels = {work: 'Work', housing: 'Housing', services: 'Public or private services', education: 'Education', online: 'Online', other: 'Another setting'};
const draftLabels = {draftTitle: 'My account — personal draft', notSubmitted: 'NOT SUBMITTED · Prepared for my review', context: 'Setting', contexts: contextLabels, when: 'General timeframe', notSpecified: 'Not specified', account: 'What I want to describe', goal: 'What I would like help with', draftFooter: 'This account reflects what I entered. Interciel has not assessed the facts or made a legal finding. No organisation has received this draft.'};
let concern = emptyConcern();
let lawTab = 'overview';
let directoryFilter = 'all';
let quizAnswer = null;
let conversation = []; // Local topic-search turns; never sent to the provider.
let chat;
let chatMode='ai';
let aiStatus={configured:false,reason:'loading',evidenceCount:0};
let composerText = '';
let toastTimer;

function currentRoute() {
  const value = location.hash.replace(/^#\/?/, '') || 'home';
  return Object.hasOwn(titles, value) || value === 'law/article-3' ? value : 'home';
}
const navLink = (route) => `<a href="#/${route}" class="nav-link ${currentRoute().split('/')[0] === route ? 'active' : ''}" ${currentRoute().split('/')[0] === route ? 'aria-current="page"' : ''}>${icon(route)}<span>${titles[route]}</span></a>`;
function sourceLink(id, label = 'Open official source') {
  return `<a class="source-link" href="${sourceUrl(id)}" target="_blank" rel="noopener noreferrer">${esc(label)}${icon('external')}</a>`;
}
const formatDate = value => value ? new Intl.DateTimeFormat('en-GB',{day:'numeric',month:'short',year:'numeric',timeZone:'UTC'}).format(new Date(value+'T00:00:00Z')) : 'Not reviewed';
function sourceCard(id, extra = '') {
  const source = SOURCES[id];
  return `<aside class="source-card"><div class="eyebrow">${icon('law')} SOURCE & REVIEW</div><h3>${esc(source.title)}</h3><dl><div><dt>Jurisdiction</dt><dd>${source.jurisdiction === 'IT' ? 'Italy' : 'European Union'}</dd></div><div><dt>Source check</dt><dd>${formatDate(source.checkedAt)}</dd></div><div><dt>Editorial review</dt><dd class="pending">${esc(source.reviewStatus)}</dd></div><div><dt>Source version</dt><dd>${esc(source.version)}</dd></div><div><dt>Recheck due</dt><dd>${formatDate(source.reviewDue)}${new Date(source.reviewDue+'T23:59:59Z')<new Date()?' · Recheck required':''}</dd></div></dl>${extra}${sourceLink(id)}<p class="fine">Official source. Source verification and professional editorial review are separate.</p></aside>`;
}
const badge = (label, cls = '') => `<span class="badge ${cls}">${label}</span>`;
function pageIntro(route, eyebrow = 'CIVIC & RIGHTS') {
  return `<div class="page-intro"><div class="eyebrow">${eyebrow}</div><h1>${titles[route]}</h1><p>${descriptions[route]}</p></div>`;
}

function render() {
  const route = currentRoute();
  document.title = `${titles[route] || 'Equality · Article 3'} · Interciel`;
  document.querySelector('#app').innerHTML = `
    <div class="workspace">
      <header class="topbar"><a href="#/home" class="brand" aria-label="Inter Ciel home"><img src="/assets/interciel-logo.png" alt="Inter Ciel · interciel.ai" width="230" height="70"></a><div class="top-actions"><div class="branch-context"><strong>Civic & Rights</strong><span>Italy · English</span></div><button class="text-button" data-action="clear">Clear session</button></div></header>
      <nav class="primary-nav" aria-label="Main navigation">${DESTINATIONS.map(r => navLink(r)).join('')}</nav>
      <main id="main" tabindex="-1">${route === 'home' ? homePage() : route === 'law' ? lawPage() : route === 'law/article-3' ? articlePage() : route === 'concern' ? concernPage() : route === 'changes' ? changesPage() : route === 'consultations' ? consultationsPage() : aboutPage()}</main>
      <footer class="footer"><a href="#/home">Inter Ciel · Understanding comes first.</a><a href="#/about">Local preview · Scope & privacy</a></footer>
    </div>
    <dialog id="clear-dialog" aria-labelledby="clear-title"><div class="dialog-content"><span class="icon-box">${icon('lock')}</span><h2 id="clear-title">Clear this session?</h2><p>Your conversation, account and draft will be erased from this tab. Files you already downloaded remain on your device.</p><div class="actions"><button class="button secondary" data-action="cancel-clear">Keep working</button><button class="button" data-action="confirm-clear">Clear session</button></div></div></dialog>`;
  bindEvents();
}

function aiConversationView() {
  return chat.turns.map((turn,index)=>`<div class="conversation-turn"><p class="user-message"><span class="message-label">You</span>${esc(turn.question)}</p><div class="collection-message"><span class="message-label">${turn.answer ? `${esc(turn.answer.provider)} · ${esc(turn.answer.model)} · AI explanation` : 'Interciel'}</span>${turn.answer ? `${turn.answer.paragraphs.map(p=>`<p>${esc(p.text)}</p><div class="citation-refs">${p.citations.map(id=>`<a href="#citation-${index}-${esc(id)}" data-citation="citation-${index}-${esc(id)}">${esc(turn.answer.citations.find(c=>c.id===id)?.locator || id)}</a>`).join('')}</div>`).join('')}${turn.answer.message?`<p>${esc(turn.answer.message)}</p>`:''}${turn.answer.citations.map(c=>`<details class="answer-source" id="citation-${index}-${esc(c.id)}"><summary>${esc(c.locator)} · View source passage</summary><blockquote lang="it">${esc(c.text)}</blockquote><p class="fine">${esc(c.title)} · ${esc(c.jurisdiction)} · Passage v${esc(c.version)} · Checked ${formatDate(c.checkedAt)}<br>AI explanation: not professionally reviewed.</p>${sourceLink(c.sourceId)}</details>`).join('')}<p class="fine">Collection ${esc(turn.answer.contentVersion)} · ${turn.answer.status==='answered'?'Compare this explanation with the original text.':'Coverage limit · no legal finding.'}</p>` : turn.error ? `<p class="chat-error" role="alert">${esc(turn.error)}</p><button class="text-button" data-retry="${index}" ${chat.pending?'disabled':''}>Try this question again</button>` : '<p class="thinking" role="status">Reading the source passages…</p>'}</div></div>`).join('');
}
function conversationView() {
  if(chatMode==='ai') return aiConversationView();
  return conversation.map(({ question, matches }) => `<div class="conversation-turn"><p class="user-message"><span class="message-label">You</span>${esc(question)}</p><div class="collection-message"><span class="message-label">Collection search · no AI</span><p>${matches.length ? 'Here are starting points in this preview. These links are topic matches, not an assessment of your situation.' : 'There is no matching topic in this small collection yet. You can still explore any of the four destinations above.'}</p>${matches.map(({ route, label }) => `<a class="search-result" href="#/${route}">${label}${icon('arrow')}</a>`).join('')}</div></div>`).join('');
}
function homePage() {
  const ai=chatMode==='ai';
  const available=aiStatus.configured && aiStatus.evidenceCount>0;
  const readiness = aiStatus.configured ? (aiStatus.evidenceCount?'Start with Article 3: equality, dignity and practical barriers.':'The source passages need rechecking before AI answers can resume.') : 'AI needs server-side setup. You can use collection search and all four destinations now.';
  return `<section class="conversation-home" aria-labelledby="welcome-title">
    <div class="welcome"><div class="eyebrow">YOUR RIGHTS. YOUR UNDERSTANDING.</div><h1 id="welcome-title">What would you like<br>to understand?</h1><p>Your rights. Your questions. Your next step.</p></div>
    <div class="chat-modes" role="group" aria-label="Conversation mode"><button class="filter-button ${ai?'active':''}" data-chat-mode="ai" aria-pressed="${ai}">Ask Interciel</button><button class="filter-button ${!ai?'active':''}" data-chat-mode="search" aria-pressed="${!ai}">Search collection</button></div>
    <p class="chat-readiness">${ai?readiness:'Find topics locally. No text is sent to an AI provider.'}</p>
    <div id="conversation" class="conversation" role="log" aria-label="Conversation" aria-live="polite" aria-busy="${ai&&chat.pending}">${conversationView()}</div>
    <form id="conversation-form" class="composer"><label for="collection-search">${ai?'Your question':'Find a starting point'}</label><textarea id="collection-search" rows="2" maxlength="1500" placeholder="${ai?'What does Article 3 mean by equality?':'Try equality, housing, or participation…'}" aria-describedby="composer-note">${esc(composerText)}</textarea><div class="composer-actions"><span>${icon('lock')} ${ai?'Source-based conversation':'Only in this tab'}</span>${ai&&chat.pending?'<button class="button secondary" data-action="stop-chat" type="button">Stop waiting</button>':`<button class="button" type="submit" ${ai&&!available?'disabled':''}>${ai?'Send question':'Explore'} ${icon('arrow')}</button>`}</div></form>
    <p id="composer-note" class="composer-note">${ai?'Sending shares your question and up to four previous AI turns with OpenAI. Your concern draft is never included automatically. Use fictional examples in this preview.':'Collection search runs locally. Switch to Ask Interciel for AI conversation.'}</p>
    <a href="#/law/article-3" class="suggested-topic">A place to begin: <strong>What does equality mean?</strong> ${icon('arrow')}</a>
    <div class="voice-preview"><button class="voice-control" type="button" disabled aria-label="Voice unavailable: not connected yet"><span class="orb" aria-hidden="true"><svg viewBox="0 0 300 300"><path d="M15 161C90 100 155 213 285 132" fill="none" stroke="#e8ddff" stroke-width="5"/><path d="M18 172C95 116 163 218 280 146" fill="none" stroke="#c9b5ff" stroke-width="2"/></svg></span></button><span><strong>A space for your voice</strong><small>Not connected yet</small></span></div>
  </section>`;
}

function lawPage() {
  return `${pageIntro('law','LEARN AT YOUR OWN PACE')}<div class="coverage-note">${icon('info')}<p>Our first collection starts with equality. Explanations are awaiting editorial review; the original source is always available.</p></div><div class="law-grid"><a href="#/law/article-3" class="law-feature"><div class="article-visual"><span>LA COSTITUZIONE</span><strong>Art. 3</strong><span>EGUAGLIANZA</span><div class="italian-line"><i></i><i></i><i></i></div></div><div class="law-feature-copy">${badge('Constitution · Italy')}<h2>Equality, dignity<br>and real opportunity.</h2><p>A plain-language introduction to both paragraphs of Article 3.</p><span class="inline-link">Read the explanation ${icon('arrow')}</span></div></a><aside class="panel"><div class="eyebrow">HOW TO READ WITH INTERCIEL</div><h3>See the distinction.</h3><ol class="reading-list"><li><strong>The original text</strong><span>What the source actually says.</span></li><li><strong>Plain language</strong><span>An explanation, with its limits.</span></li><li><strong>Who decides?</strong><span>Authority, responsibilities and context.</span></li></ol></aside></div>`;
}

function articlePage() {
  const article=CONTENT.articles.article3;
  if(article.status==='withdrawn'||SOURCES.article3.status==='withdrawn')return '<div class="page-intro"><h1>This entry has been withdrawn.</h1><p>It is unavailable while its content is reviewed. The other destinations remain accessible.</p></div>';
  const original=article.originalChunkIds.map(id=>CONTENT.chunks.find(c=>c.id===id));
  const tabContent = lawTab === 'original' ? `<div class="eyebrow">ORIGINAL ITALIAN · ARTICLE 3</div><h2>The words of the Constitution</h2><blockquote lang="it">${original.map(c=>`<p>${esc(c.text)}</p>`).join('')}</blockquote><p class="fine">Original text, with editorial cross-references omitted. Read the Senate page for its full presentation.</p>${sourceLink('article3')}` : lawTab === 'authority' ? `<div class="eyebrow">WHO DECIDES?</div><h2>${esc(article.authority.title)}</h2><p>${esc(article.authority.text)}</p><div class="explanation-box"><h3>Where this explanation stops</h3><p>${esc(article.authority.limits)}</p></div><p>Our next reviewed topic guides will connect principles to specific institutions and their limits. This entry does not assess an individual case.</p>` : `<div class="eyebrow">PLAIN-LANGUAGE EXPLANATION</div><h2>Equality has two dimensions.</h2>${article.principles.map((p,i)=>`<div class="principle"><span>0${i+1}</span><div><h3>${esc(p.title)}</h3><p>${esc(p.text)}</p></div></div>`).join('')}<div class="explanation-box"><h3>What this doesn’t tell you</h3><p>${esc(article.limits)}</p></div><div class="quiz"><h3>A moment to reflect</h3><p>${esc(article.reflection.question)}</p><div class="actions"><button class="choice ${quizAnswer === 'yes' ? 'selected' : ''}" data-quiz="yes">Yes, only formal equality</button><button class="choice ${quizAnswer === 'no' ? 'selected' : ''}" data-quiz="no">No, practical barriers too</button></div>${quizAnswer ? `<p class="quiz-feedback" role="status">${quizAnswer === 'no' ? 'Exactly.' : 'Look at the second paragraph.'} ${esc(article.reflection.explanation)}</p>` : ''}</div>`;
  return `<a class="back-link" href="#/law">${icon('back')} Know the law</a><div class="article-heading">${badge('ITALIAN CONSTITUTION')}<h1>${esc(article.title)}</h1><p>Article 3 · A starting point for understanding equality</p></div><div class="reading-layout"><article class="reading-panel"><div class="tabs" role="tablist" aria-label="Article view">${[['overview','In plain language'],['original','Original text'],['authority','Who decides?']].map(([id,label])=>`<button role="tab" id="tab-${id}" aria-controls="article-content" aria-selected="${lawTab===id}" tabindex="${lawTab===id?0:-1}" data-law-tab="${id}" class="${lawTab===id?'active':''}">${label}</button>`).join('')}</div><div id="article-content" role="tabpanel" aria-labelledby="tab-${lawTab}" class="article-body">${tabContent}</div></article><div class="reading-aside">${sourceCard('article3')}<div class="gentle-card"><h3>Something happened?</h3><p>You can explore your options without deciding to report anything.</p><a href="#/concern" class="inline-link">Raise a concern ${icon('arrow')}</a></div></div></div>`;
}

function concernPage() {
  const support=CONTENT.concernRoutes.unar;
  const steps = ['Before you begin','Your situation','Your account','Your options','Your draft'];
  const progress = `<ol class="stepper" aria-label="Concern progress">${steps.map((label,i)=>`<li class="${i===concern.step?'current':i<concern.step?'done':''}" ${i===concern.step?'aria-current="step"':''}><span>${i<concern.step?icon('check'):i+1}</span><small>${label}</small></li>`).join('')}</ol>`;
  let content = '';
  if (concern.step === 0) content = `<div class="eyebrow">A PRIVATE SPACE TO THINK</div><h2>You choose the next step.</h2><p>This first guide helps adults in Italy organize an account and explore a limited directory of support. Use a fictional example while testing.</p><label class="check-row"><input type="checkbox" id="adult" ${concern.adult?'checked':''}><span>I am 18 or over and want to explore this Italy-focused guide.</span></label><fieldset><legend>Are you safe to continue right now?</legend><div class="choice-grid">${[['yes','Yes, I can continue'],['no','I need urgent help']].map(([id,label])=>`<label class="choice ${concern.safe===id?'selected':''}"><input type="radio" name="safe" value="${id}" ${concern.safe===id?'checked':''}>${label}</label>`).join('')}</div></fieldset>${concern.safe==='no'?`<div class="urgent" role="alert"><h3>Contact emergency services</h3><p>For an emergency in Italy, call 112. This app does not contact emergency services or monitor your situation.</p>${sourceLink('emergency','Official emergency information')}</div>`:''}`;
  if (concern.step === 1) content = `<div class="eyebrow">STEP 2 OF 5</div><h2>What would you like to explore?</h2><p>You do not need to know the legal category. Your selection is a starting point, not a finding.</p><fieldset><legend>Which description is closest?</legend><div class="choice-grid">${[['unequal','Possible unequal treatment'],['other','Another rights-related concern'],['unsure','I’m not sure']].map(([id,label])=>`<label class="choice ${concern.kind===id?'selected':''}"><input type="radio" name="kind" value="${id}" ${concern.kind===id?'checked':''}>${label}</label>`).join('')}</div></fieldset><label class="field-label" for="context">Where did it happen?</label><select id="context"><option value="">Choose a setting</option>${Object.entries(contextLabels).map(([id,label])=>`<option value="${id}" ${concern.context===id?'selected':''}>${label}</option>`).join('')}</select>`;
  if (concern.step === 2) content = `<div class="eyebrow">STEP 3 OF 5</div><h2>Put it into your own words.</h2><p>Include only what you want in your draft. Avoid names, contact details and identifying information.</p><label class="field-label" for="when">General timeframe <span>(optional)</span></label><input id="when" maxlength="120" placeholder="For example, last week" value="${esc(concern.when)}"><label class="field-label" for="account">What would you like to describe?</label><textarea id="account" rows="6" minlength="10" maxlength="3000" placeholder="Describe the events in your own words. Keep anything uncertain clearly marked.">${esc(concern.account)}</textarea><div class="field-meta"><span>At least 10 characters. Your words will be kept unchanged.</span><span id="account-count">${concern.account.length}/3000</span></div><label class="field-label" for="goal">What would you like help with? <span>(optional)</span></label><textarea id="goal" rows="2" maxlength="1000" placeholder="For example, understanding the available support.">${esc(concern.goal)}</textarea>`;
  if (concern.step === 3) {
    const routes = routeIds(concern);
    content = `<div class="eyebrow">STEP 4 OF 5</div><h2>Explore an option. Keep the choice.</h2><p>This directory uses the category you selected. It has not analysed your account or determined which legal route applies.</p>${routes.length ? `<div class="route-card">${badge('OFFICIAL SERVICE · ITALY')}<h3>${esc(support.title)}</h3><p>${esc(support.summary)}</p><p class="fine">${esc(support.limits)}</p>${sourceLink('unar','Explore the official service')}<div class="review-line">Source located · Editorial review pending</div></div>` : `<div class="explanation-box"><h3>No matching reviewed route in this collection yet</h3><p>You can still prepare a factual account for your own use. This preview cannot recommend an authority for this category.</p></div>`}<div class="explanation-box"><h3>You can also simply prepare your account.</h3><p>Continue to an editable draft. Opening a website or creating a draft does not send a report.</p></div>`;
  }
  if (concern.step === 4) content = `<div class="eyebrow">STEP 5 OF 5</div><div class="draft-heading"><h2>Your words. Your draft.</h2>${badge('NOT SUBMITTED','amber')}</div><p>Read and edit the account below. Downloading saves a file to your device; it does not send it to anyone.</p><label class="field-label" for="draft">Editable personal account</label><textarea id="draft" rows="14" maxlength="10000">${esc(concern.draft)}</textarea><label class="check-row"><input type="checkbox" id="reviewed" ${concern.reviewed?'checked':''}><span>I have reviewed this draft and understand that nothing has been submitted.</span></label><div class="actions"><button class="button" data-action="download" ${!concern.reviewed?'disabled':''}>${icon('download')} Download my draft</button><button class="button secondary" data-action="clear">Clear session</button></div>`;
  return `${pageIntro('concern','UNDERSTAND · EXPLORE · CHOOSE')}${progress}<div class="concern-layout"><section class="wizard-panel">${content}${concern.step<4?`<div class="wizard-actions">${concern.step>0?`<button class="button secondary" data-action="back">${icon('back')} Back</button>`:'<span></span>'}<button class="button" data-action="next" ${!canContinue(concern)?'disabled':''}>${concern.step===3?'Prepare my draft':'Continue'} ${icon('arrow')}</button></div>`:`<button class="text-button back-draft" data-action="back">${icon('back')} Back to options</button>`}</section><aside class="concern-aside"><span class="icon-box soft">${icon('lock')}</span><h3>You stay in control.</h3><p>Your account stays in this browser tab. Refreshing or clearing the session erases it.</p><div class="aside-divider"></div><h4>At every step</h4><ul class="check-list"><li>${icon('check')} No account required</li><li>${icon('check')} No automatic submission</li><li>${icon('check')} No legal verdict</li><li>${icon('check')} Editable before export</li></ul><a href="#/law/article-3" class="inline-link">Explore equality first ${icon('arrow')}</a><p class="fine">This is an early local preview. Route descriptions and explanations await professional editorial review.</p></aside></div>`;
}

function changesPage() {
  const change=CONTENT.changes[0];
  if(change.status==='withdrawn'||SOURCES.environment.status==='withdrawn')return `${pageIntro('changes')}<p>This entry has been withdrawn for review.</p>`;
  return `${pageIntro('changes','UNDERSTAND WHAT CHANGED')}<div class="coverage-note">${icon('info')}<p>A selected historical example, not a complete or live feed of recent laws. Coverage will grow with editorial review.</p></div><div class="reading-layout"><article class="reading-panel article-body"><div class="actions">${badge('CONSTITUTIONAL AMENDMENT')}${badge('Historical example · 2022','muted')}</div><h2>${esc(change.title)}</h2><p>${esc(change.summary)}</p><div class="timeline"><div><span class="timeline-dot"></span><small>LAW DATED</small><strong>${formatDate(change.lawDate)}</strong></div><div><span class="timeline-dot"></span><small>PUBLISHED</small><strong>${formatDate(change.publishedAt)}</strong></div><div><span class="timeline-dot"></span><small>ENTERED INTO FORCE</small><strong>${formatDate(change.effectiveFrom)}</strong></div></div><div class="explanation-box"><h3>What should I take from this?</h3><p>A proposal, a published law and a rule in force are different statuses. Always check the relevant source and date before drawing a practical conclusion.</p></div>${sourceLink('environment','Read the published amendment')}</article>${sourceCard('environment')}</div>`;
}

function consultationsPage() {
  const directories = CONTENT.directories.filter(d=>d.status==='active'&&SOURCES[d.id].status==='active').filter(d=>directoryFilter==='all'||d.type===directoryFilter);
  return `${pageIntro('consultations','PARTICIPATE WITH UNDERSTANDING')}<div class="coverage-note">${icon('info')}<p>This first version links to official directories. It does not list or verify individual open consultations, eligibility or deadlines.</p></div><div class="filter-row" aria-label="Filter directories">${[['all','All directories'],['IT','Italy'],['EU','European Union']].map(([id,label])=>`<button class="filter-button ${directoryFilter===id?'active':''}" aria-pressed="${directoryFilter===id}" data-filter="${id}">${label}</button>`).join('')}</div><div class="directory-grid">${directories.map(d=>`<article class="directory-card"><span class="icon-box soft">${icon('consultations')}</span><span class="directory-region">${d.type}</span><div class="eyebrow">${d.label}</div><h2>${d.name}</h2><p>${d.body}</p>${sourceLink(d.id,'Explore the official directory')}${badge('Directory · check each opportunity','muted')}</article>`).join('')}</div><section class="participation-guide"><h2>Before you take part</h2><div class="guide-grid"><div><span>01</span><h3>Understand the proposal</h3><p>Read what is being considered and which decisions are still open.</p></div><div><span>02</span><h3>Check the conditions</h3><p>Find the closing date, participation rules and official instructions.</p></div><div><span>03</span><h3>Make your view your own</h3><p>Use your experience and supporting evidence. Review what you choose to send.</p></div></div></section>`;
}

function aboutPage() {
  return `<div class="page-intro"><div class="eyebrow">LOCAL PREVIEW · MILESTONE 2</div><h1>A foundation you can test.</h1><p>Four permanent destinations. Source-based text conversation when configured.<br>Built around the Interciel V3.1 vision.</p></div><div class="about-grid"><section class="panel"><h2>Working in this version</h2><ul class="plain-list"><li>Desktop and mobile navigation across all four destinations.</li><li>Article 3: explanation, original Italian text, authority context and a reflection question.</li><li>A five-step concern guide with editable, downloadable drafts.</li><li>A historical legal-change example and official consultation directories.</li><li>Versioned sources, cited AI paragraphs, and local session clearing.</li></ul></section><section class="panel"><h2>What comes next</h2><ol class="plain-list"><li>Review your frontend feedback and validate the content with a qualified reviewer.</li><li>Add reviewed Italian and French interfaces and explanations.</li><li>Evaluate the source-based AI conversation, expand reviewed coverage, then add push-to-talk.</li><li>Expand concern routes, changes and consultation coverage progressively.</li></ol></section></div><section class="panel privacy-panel"><h2>Your information in this preview</h2><p>The concern guide and collection search keep their text in this browser tab. Ask Interciel sends the question and up to four previous AI turns through this local server to OpenAI, together with selected source passages. It never automatically includes your concern draft. The app does not persist conversations, use analytics or submit reports. Refreshing or clearing removes local state; it cannot recall data already sent to OpenAI or files already downloaded. Stopping a reply stops waiting, but a provider request may still finish and incur cost. OpenAI requests set store=false; that is not a promise of zero provider retention. <a class="inline-link" href="https://developers.openai.com/api/docs/guides/your-data" target="_blank" rel="noopener noreferrer">OpenAI data controls</a>.</p><p>Opening an official link takes you to an external website with its own privacy terms. No account text is included in those links.</p><p>English is the first implemented interface language. Explanations and service descriptions are editorial drafts, not professionally approved guidance. A source-check date is not an expert-review date.</p><button class="button secondary" data-action="clear">Clear this session</button></section>`;
}

function bindEvents() {
  document.querySelectorAll('[data-action]').forEach(b=>b.addEventListener('click',()=>action(b.dataset.action)));
  document.querySelectorAll('[data-law-tab]').forEach(b=>b.addEventListener('click',()=>{lawTab=b.dataset.lawTab;render();document.querySelector(`#tab-${lawTab}`).focus();}));
  document.querySelectorAll('[data-law-tab]').forEach(b=>b.addEventListener('keydown',event=>{
    const tabs=['overview','original','authority'];
    if (!['ArrowLeft','ArrowRight','Home','End'].includes(event.key)) return;
    event.preventDefault();
    const index=tabs.indexOf(lawTab);
    lawTab=tabs[event.key==='Home'?0:event.key==='End'?2:(index+(event.key==='ArrowRight'?1:2))%3];
    render();document.querySelector(`#tab-${lawTab}`).focus();
  }));
  document.querySelectorAll('[data-quiz]').forEach(b=>b.addEventListener('click',()=>{quizAnswer=b.dataset.quiz;render();document.querySelector(`[data-quiz="${quizAnswer}"]`).focus();}));
  document.querySelectorAll('[data-filter]').forEach(b=>b.addEventListener('click',()=>{directoryFilter=b.dataset.filter;render();document.querySelector(`[data-filter="${directoryFilter}"]`).focus();}));
  for (const name of ['adult','context','when','account','goal','draft','reviewed']) {
    const el=document.getElementById(name);
    if (!el) continue;
    el.addEventListener(el.type==='checkbox'||el.tagName==='SELECT'?'change':'input',()=>{
      concern[name] = el.type==='checkbox' ? el.checked : el.value;
      if (['context','when','account','goal'].includes(name)) {concern.draft=null;concern.reviewed=false;}
      if (name==='draft') {concern.reviewed=false;const checked=document.querySelector('#reviewed');if(checked)checked.checked=false;}
      const next=document.querySelector('[data-action="next"]');if(next)next.disabled=!canContinue(concern);
      const download=document.querySelector('[data-action="download"]');if(download)download.disabled=!concern.reviewed;
      const count=document.querySelector('#account-count');if(count)count.textContent=`${concern.account.length}/3000`;
    });
  }
  document.querySelectorAll('input[name="safe"],input[name="kind"]').forEach(el=>el.addEventListener('change',()=>{concern[el.name]=el.value;render();document.querySelector(`input[name="${el.name}"][value="${el.value}"]`).focus();}));
  document.querySelectorAll('[data-chat-mode]').forEach(b=>b.addEventListener('click',()=>{chatMode=b.dataset.chatMode;render();document.querySelector('#collection-search')?.focus();}));
  document.querySelectorAll('[data-retry]').forEach(b=>b.addEventListener('click',()=>chat.send(chat.turns[Number(b.dataset.retry)].question)));
  document.querySelectorAll('[data-citation]').forEach(a=>a.addEventListener('click',event=>{event.preventDefault();const detail=document.getElementById(a.dataset.citation);detail.open=true;detail.scrollIntoView({block:'nearest'});}));
  const search=document.querySelector('#collection-search');
  search?.addEventListener('input',()=>{composerText=search.value;});
  document.querySelector('#conversation-form')?.addEventListener('submit',event=>{
    event.preventDefault();
    const question=search.value.trim();
    if(!question){search.focus();return;}
    if(chatMode==='ai'){
      if(!aiStatus.configured || !aiStatus.evidenceCount || chat.pending) return;
      composerText='';chat.send(question);
    } else {
      conversation.push({question,matches:searchCollection(question)});composerText='';render();
    }
    document.querySelector('#collection-search')?.focus();
  });
}

function action(name) {
  if(name==='stop-chat')chat.stop();
  if(name==='next' && canContinue(concern)) {
    concern.step=Math.min(4,concern.step+1);
    if(concern.step===4 && concern.draft===null)concern.draft=createDraft(concern,draftLabels);
    render();focusMain();
  }
  if(name==='back'){concern.step=Math.max(0,concern.step-1);render();focusMain();}
  if(name==='clear')document.querySelector('#clear-dialog').showModal();
  if(name==='cancel-clear')document.querySelector('#clear-dialog').close();
  if(name==='confirm-clear'){
    concern=emptyConcern();lawTab='overview';directoryFilter='all';quizAnswer=null;conversation=[];composerText='';chat?.clear();
    if(currentRoute()==='home'){render();focusMain();}else location.hash='/home';
    showToast('Session cleared. Downloaded files remain on your device.');
  }
  if(name==='download' && concern.reviewed && concern.draft!==null){
    const blob=new Blob([concern.draft],{type:'text/plain;charset=utf-8'});
    const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='interciel-personal-draft.txt';a.hidden=true;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);
    showToast('Download requested. Nothing has been submitted.');
  }
}
function showToast(text){const el=document.querySelector('#toast');el.textContent=text;el.classList.add('visible');clearTimeout(toastTimer);toastTimer=setTimeout(()=>el.classList.remove('visible'),5000);}
function focusMain(){document.querySelector('#main').focus({preventScroll:true});window.scrollTo({top:0,behavior:'instant'});}
document.querySelector('.skip-link').addEventListener('click',event=>{event.preventDefault();if(document.querySelector('#main'))focusMain();});
window.addEventListener('hashchange',()=>{if(CONTENT){render();focusMain();}});
window.addEventListener('pageshow',event=>{if(event.persisted){concern=emptyConcern();quizAnswer=null;conversation=[];composerText='';chat?.clear();lawTab='overview';directoryFilter='all';render();}});
async function start() {
  document.querySelector('#app').innerHTML='<main id="main"><p role="status">Loading the source collection…</p></main>';
  try {
    const response=await fetch('/api/content');
    if(!response.ok)throw new Error('content');
    installContent(await response.json());
    try{const status=await fetch('/api/status');if(!status.ok)throw new Error('status');aiStatus=await status.json();}
    catch{aiStatus={configured:false,reason:'unavailable',evidenceCount:0};}
    chat=new ChatSession({contentVersion:CONTENT.version,onChange:()=>{if(currentRoute()==='home'){render();const log=document.querySelector('#conversation');if(log)log.scrollTop=log.scrollHeight;}}});
    render();
  } catch {
    document.querySelector('#app').innerHTML='<main id="main"><h1>The source collection could not load.</h1><p>Check that the current Civic server is running, then reload this page. No AI request has been sent.</p><button class="button" id="retry-start">Retry</button></main>';
    document.querySelector('#retry-start').addEventListener('click',start);
  }
}
start();
