const main = document.querySelector('#main');
let status, brief, session = null, recent = [], busy = false, failure = '', recorder = null, stream = null;
let recording = false, started = 0, timer = null, pending = null, editor = '', dirty = false;
let noteEditor = '', noteDirty = false, captureParent = null, warned = false;
let seconds = 0, briefs = {}, pilot = 'book', reviewIndex = 0;
const esc = (value='') => String(value).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const uuid = () => crypto.randomUUID().replaceAll('-', '');
const clock = s => `${Math.floor(s/60)}:${String(Math.floor(s%60)).padStart(2,'0')}`;
const current = () => session?.status === 'completed' ? session.turns[reviewIndex] : session?.turns.at(-1);
const selected = () => current()?.answers.find(a => a.id === current().selected);
const media = name => `/api/sessions/${session.id}/media/${encodeURIComponent(name)}`;
const limit = () => session?.maxAnswerSeconds || 180;
const adaptive = () => session?.mode === 'adaptive' || session?.mode === 'local';
const modeLabel = () => session?.mode === 'local' ? 'relances locales · Ollama' : session?.mode === 'adaptive' ? 'relances OpenAI' : 'répétition guidée';
const disabled = condition => condition ? 'disabled' : '';
function notice(message) { const box=document.querySelector('#notice'); box.textContent=message; box.classList.add('visible'); clearTimeout(notice.timeout); notice.timeout=setTimeout(()=>box.classList.remove('visible'),7000); }
async function api(path, body, options={}) {
  const response=await fetch(path, body === undefined ? options : {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body),...options});
  const value=await response.json();
  if(!response.ok) throw new Error(value.error || 'La requête a échoué.');
  return value;
}
async function openDB() {return new Promise((resolve,reject)=>{ const request=indexedDB.open('interciel-studio-pending',1); request.onupgradeneeded=()=>request.result.createObjectStore('pending');request.onsuccess=()=>resolve(request.result);request.onerror=()=>reject(new Error('Stockage de récupération indisponible.')); });}
async function disk(action, value) {const db=await openDB();return new Promise((resolve,reject)=>{const tx=db.transaction('pending',action==='get'?'readonly':'readwrite');const store=tx.objectStore('pending');const req=action==='get'?store.get('audio'):action==='put'?store.put(value,'audio'):store.delete('audio');tx.oncomplete=()=>{resolve(req.result);db.close();};tx.onerror=()=>{reject(new Error('Impossible de sauvegarder la copie de récupération.'));db.close();};});}
function apply(value){if(session?.id!==value.id)reviewIndex=0;session=value;editor=selected()?.text||'';dirty=false;noteEditor=selected()?.editorialNote||'';noteDirty=false;history.replaceState(null,'',`#${session.id}`);}
async function perform(task) { if(busy||recording) return;busy=true;failure='';render();try{await task();}catch(error){failure=error.message;notice(error.message);}finally{busy=false;render();} }
async function operation(action,data={}) {return api(`/api/sessions/${session.id}/${action}`, data);}
function home(){
 return `<p class="eyebrow">Louis Mono × Jarvis</p><h1>Une idée. Deux voix.<br>Votre prochain entretien.</h1><p class="lead">Parlez librement de votre livre. Jarvis pose les questions ; vous apportez les idées, les nuances et votre voix.</p>
 <div class="grid"><section class="panel"><span class="pill">Épisode pilote · Français · Environ ${brief.targetMinutes} min</span><label for="pilot">Choisir un épisode</label><select id="pilot" ${disabled(busy)}>${Object.entries(briefs).map(([id,b])=>`<option value="${id}" ${id===pilot?'selected':''}>${esc(b.title)}</option>`).join('')}</select><h2 class="spacer">${esc(brief.title)}</h2><p>${pilot==='politics'?'IA, responsabilité, gouvernance et ressources : six questions pour prolonger votre réflexion.':'Pas de script à préparer. Commencez simplement par expliquer ce que ce titre signifie pour vous.'}</p><label for="mode">Votre façon de commencer</label><select id="mode"><option value="guided">Répétition guidée · ${brief.maxQuestions} questions préparées</option><option value="local" ${disabled(!status.localAdaptive)}>Entretien adaptatif local · ${esc(status.localModel)} ${status.localAdaptive?'':'· démarrer Ollama'}</option><option value="adaptive" ${disabled(!status.adaptive)}>Entretien adaptatif · relances OpenAI ${status.adaptive?'':'· clé nécessaire'}</option></select><label for="max-seconds">Durée maximale par prise</label><select id="max-seconds"><option value="300">5 minutes · avertissement 30 secondes avant</option><option value="180">3 minutes · avertissement 30 secondes avant</option></select><p class="small muted" id="mode-note">Les questions guidées ne changent pas en fonction de vos réponses. Votre voix reste sur ce Mac tant que vous ne demandez pas une transcription cloud.</p><button class="primary" id="start" ${disabled(busy)}> ${busy?'Préparation de la voix…':'Entrer dans le studio'}</button>
 <details><summary>Sur quoi Jarvis s’appuie-t-il ?</summary><p class="small">${esc(brief.scope)}</p><p class="small">${esc(brief.source.facts)} <a href="${esc(brief.source.url)}" target="_blank" rel="noopener noreferrer">Présentation de l’auteur</a> · consultée le 28 novembre 2026.</p>${(brief.sources||[]).map(x=>`<p class="small"><a href="${esc(x.url)}" target="_blank" rel="noopener noreferrer">${esc(x.title)}</a> — ${esc(x.note)}</p>`).join('')}</details></section>
 <aside class="panel quiet"><div class="hero-orb" aria-hidden="true"><span>∿</span></div><h3>Votre voix, au centre.</h3><ul class="steps"><li>Écoutez la question de Jarvis.</li><li>Enregistrez votre réponse, à votre rythme.</li><li>Réécoutez, reprenez ou poursuivez.</li><li>Gardez vos pistes et une copie d’écoute.</li></ul><p class="small muted">Un casque est conseillé. Le micro ne s’active qu’après votre clic. Choisissez 3 ou 5 minutes par prise. Vous pourrez ajouter une suite sans effacer l’original.</p></aside></div>
 <section class="panel spacer"><h3>Prêt sur ce Mac</h3><p class="small">Voix : ${status.speech?['macos','piper'].includes(status.voice)?'française, synthétique et locale':'ElevenLabs (cloud)':'non configurée'} · Enregistrement : ${status.recording?'disponible':'FFmpeg manquant'} · Ollama : ${status.localAdaptive?'prêt ('+esc(status.localModel)+')':'à démarrer'} · Relances cloud : ${status.adaptive?'OpenAI configuré, à vérifier en réel':'OpenAI non configuré'}</p><p class="small muted">${status.adaptive?'En mode adaptatif OpenAI uniquement, les réponses textuelles sont transmises à OpenAI. Le mode local utilise Ollama.':'Vous pouvez déjà tester les questions parlées et enregistrer vos réponses. Pour les relances adaptatives, lancez apps/studio/setup.py dans votre terminal puis redémarrez le serveur.'} ${status.voice==='elevenlabs'?'Les questions sont transmises à ElevenLabs pour la voix. ':''}Les fournisseurs cloud peuvent conserver des données selon leurs conditions. Aucun compte n’est connecté automatiquement depuis Civic ou Jarvis.</p></section>
 ${recent.length?`<section class="spacer"><h3>Vos entretiens sur ce Mac</h3><div class="stack">${recent.map(s=>`<button class="resume" data-id="${s.id}" ${disabled(busy)}>${s.status==='completed'?'Relire':'Reprendre'} · ${esc(s.title||'Entretien')} · ${new Date(s.created*1000).toLocaleString('fr-FR')} · ${s.mode==='guided'?'guidé':s.mode==='local'?'adaptatif local':'adaptatif OpenAI'} · ${s.status==='completed'?'terminé':s.status==='paused'?'en pause':'en cours'}</button>`).join('')}</div></section>`:''}`;
}
function room(){if(session.status==='completed')return reviewRoom();const t=current(), take=selected(), complete=session.status==='completed', paused=session.status==='paused';
 const total=session.turns.reduce((sum,q)=>sum+(q.answers.find(a=>a.id===q.selected)?.duration||0),0);
 return `<div class="row between"><p class="eyebrow">L’entretien · ${modeLabel()}</p><button id="home" ${disabled(busy||recording||pending)}>Accueil</button></div>
 <h1>${complete?'Une première conversation,<br>à réécouter.':'Prenez le temps<br>de formuler votre idée.'}</h1>
 <div class="grid"><section class="panel"><div class="row between"><span class="pill">${complete?'Entretien terminé':paused?'En pause':`Question ${session.turns.length} / ${session.brief.maxQuestions||4}`}</span><span class="small muted">${clock(total)} de réponses sélectionnées</span></div>
 <div class="hero-orb spacer ${recording?'recording':busy?'busy':''}" aria-hidden="true"><span>∿</span></div><p class="status center" role="status">${recording?'Votre micro enregistre':busy?'Traitement en cours…':complete?'Les prises sauvegardées sont prêtes':paused?'Le micro est coupé':'Micro coupé · vous gardez la main'}</p>
 <p class="question">${esc(complete?session.closing.question:t.question)}</p>
 <p class="small muted">${complete?'Conclusion préparée':t.origin==='ollama'?'Relance locale générée par Ollama':t.origin==='openai'?'Relance générée par OpenAI à partir de vos réponses':'Question préparée · pas une relance adaptative'} · Voix synthétique</p>
 ${(complete?session.closing.audio:t.audio)?`<audio id="jarvis-audio" controls preload="metadata" src="${media(complete?session.closing.audio:t.audio)}" aria-label="Écouter Jarvis"></audio>`:`<p class="error">${esc((complete?session.closing.speechError:t.speechError)||'Audio de Jarvis indisponible.')}</p>${!complete?`<button id="speech" ${disabled(busy||recording)}>Réessayer la voix</button>`:''}`}
 ${!complete?`<div class="row spacer"><button id="record" class="${recording?'danger':'primary'}" ${disabled(busy||paused||!!pending||!status.recording)}>${recording?'Terminer ma réponse':take?'Enregistrer une autre prise':'Enregistrer ma réponse'}</button><span id="record-time" class="time" ${recording?'':'hidden'}>${clock(seconds)} / ${clock(limit())}</span></div><p id="record-warning" class="error" role="status" ${recording&&seconds>=limit()-30?'':'hidden'}>Il reste moins de 30 secondes. Terminez votre phrase; une suite pourra être ajoutée.</p><p class="small muted">${recording?'Terminez avec le bouton. Arrêt automatique à '+clock(limit())+'.':'Chaque nouvelle prise est conservée. Jarvis attend que vous choisissiez de continuer.'}</p>
 ${take?.audio?`<label>Votre prise sauvegardée</label><audio controls preload="metadata" src="${media(take.audio)}" aria-label="Réécouter votre réponse"></audio>`:''}
 ${t.answers.length>1?`<label for="take">Prise sélectionnée pour l’export</label><select id="take" ${disabled(busy||recording||paused)}>${t.answers.map((a,i)=>`<option value="${a.id}" ${a.id===t.selected?'selected':''}>Prise ${i+1} · ${a.audio?clock(a.duration):'texte seul'}</option>`).join('')}</select>`:''}
 <details id="transcript-panel" ${adaptive()||editor?'open':''}><summary>${adaptive()?'Votre réponse pour la relance':'Transcription ou réponse écrite (facultatif)'}</summary><p class="small muted">${status.transcription?'« Transcrire sur ce Mac » utilise Whisper local. Seul « Transcrire avec OpenAI » envoie la prise au cloud. Relisez avant de continuer.':'Vous pouvez transcrire sur ce Mac ou saisir vous-même vos mots.'}</p><button id="transcribe-local" ${disabled(busy||recording||paused||!status.localTranscription||!take?.audio||(take?.originalTranscript!=null&&!take?.transcriptStale))}>Transcrire sur ce Mac</button><button id="transcribe" ${disabled(busy||recording||paused||!status.transcription||!take?.audio||(take?.originalTranscript!=null&&!take?.transcriptStale))}>Transcrire avec OpenAI</button><label for="answer-text">Vos mots · modifiables</label><textarea id="answer-text" maxlength="12000" placeholder="Saisissez ou corrigez votre réponse…" ${disabled(busy||recording||paused)}>${esc(editor)}</textarea><button id="save-text" ${disabled(busy||recording||paused)}>Sauvegarder le texte</button></details>
 <hr class="separator"><div class="row"><button id="next" class="primary" ${disabled(busy||recording||paused||!!pending)}>${session.turns.length===(session.brief.maxQuestions||4)?'Conclure l’entretien':adaptive()?'Demander une relance':'Question suivante'}</button><button id="skip" ${disabled(busy||recording||paused||!!pending)}>Passer</button></div>${session.mode==='local'?'<p class="small muted">La relance utilise vos trois derniers échanges au maximum dans Ollama, sur ce Mac. Aucun repli automatique vers OpenAI.</p>':''}${session.mode==='adaptive'?'<p class="small muted">La relance transmet vos réponses textuelles et l’historique de cet entretien à OpenAI. Le manuscrit et les données Civic ne sont pas joints.</p>':''}`:''}
 </section><aside><section class="panel quiet"><h3>Votre fil conducteur</h3><p class="small">${esc(session.brief.title)}</p><ul class="steps">${session.brief.questions.map((q,i)=>`<li>${i+1}. ${esc(q)}</li>`).join('')}</ul><p class="small muted">${session.brief.targetMinutes} minutes est un repère, pas un compte à rebours. Aucun mot de réveil à répéter.</p></section>
 <section class="panel spacer"><h3>Votre enregistrement</h3><div class="stack">${!complete?`<button id="pause" ${disabled(busy||recording||!!pending)}>${paused?'Reprendre l’entretien':'Mettre en pause'}</button><button id="end" ${disabled(busy||recording||!!pending)}>Terminer ici</button>`:''}<button id="export" ${disabled(busy||recording||!!pending)}>Télécharger l’entretien (.zip)</button></div><p class="small muted">Pistes originales, texte et prises sélectionnées assemblées en WAV. Les réponses saisies sans audio restent uniquement dans le transcript.</p></section></aside></div>
 <details class="panel spacer"><summary>Questions et réponses sauvegardées (${session.turns.length})</summary>${session.turns.map((q,i)=>{const a=q.answers.find(a=>a.id===q.selected);return `<div class="history-entry"><h3>Question ${i+1}</h3><p>${esc(q.question)}</p><blockquote>${esc(a?.text||(a?.audio?'Réponse audio sauvegardée, sans transcription.':'Pas de réponse.'))}</blockquote>${a?.audio?`<audio controls preload="none" src="${media(a.audio)}" aria-label="Réponse ${i+1}"></audio>`:''}<p class="small muted">${q.answers.length} prise(s) conservée(s)</p></div>`;}).join('')}</details>`;
}
function reviewRoom(){
 const t=current(), take=selected(), audioCount=session.turns.filter(q=>q.answers.find(a=>a.id===q.selected)?.audioReviewedAt).length, textCount=session.turns.filter(q=>q.answers.find(a=>a.id===q.selected)?.reviewedAt).length;
 const locked=busy||recording||!!pending;
 return `<div class="row between"><p class="eyebrow">Atelier de relecture</p><button id="home" ${disabled(locked)}>Accueil</button></div>
 <h1>Vos mots, votre dernier regard.</h1><p class="lead">${esc(session.brief.title)}</p><p>${audioCount} / ${session.turns.length} réponses audio approuvées · ${textCount} / ${session.turns.length} transcriptions relues</p>
 <nav class="row" aria-label="Choisir une réponse">${session.turns.map((q,i)=>`<button data-review="${i}" aria-pressed="${i===reviewIndex}" class="${i===reviewIndex?'primary':''}" ${disabled(locked)}>Réponse ${i+1}${q.answers.find(a=>a.id===q.selected)?.audioReviewedAt?' ✓':''}</button>`).join('')}</nav>
 <div class="grid"><section class="panel"><h2>Question ${reviewIndex+1}</h2><p>${esc(t.question)}</p>${t.audio?`<audio controls preload="metadata" src="${media(t.audio)}" aria-label="Question de Jarvis"></audio>`:''}
 ${t.answers.length?`<label for="take">Prise sélectionnée</label><select id="take" ${disabled(locked)}>${t.answers.map((a,i)=>`<option value="${a.id}" ${a.id===t.selected?'selected':''}>Prise ${i+1} · ${a.audio?clock(a.duration):'texte seul'}</option>`).join('')}</select>`:'<p>Aucune réponse enregistrée.</p>'}
 ${take?.audio?`<audio controls preload="metadata" src="${media(take.audio)}" aria-label="Votre réponse originale"></audio><p class="small">${take.audioReviewedAt?'Audio approuvé par vous.':'Audio à écouter avant approbation.'}</p><button id="review-audio" ${disabled(locked)}>Approuver cette réponse audio</button>
 <h3 class="spacer">Compléter votre réponse</h3><p class="small">Une suite est ajoutée après votre prise dans l’export. Votre voix originale reste intacte. Pour une fin coupée, reprenez à la phrase interrompue; le raccord restera à écouter.</p>
 <button id="record-continuation" class="${recording?'danger':'primary'}" ${disabled(busy||!!pending||!status.recording)}>${recording?'Terminer la suite':'Enregistrer une suite'}</button><span id="record-time" class="time" ${recording?'':'hidden'}>${clock(seconds)} / ${clock(limit())}</span>
 <p id="record-warning" class="error" role="status" ${recording&&seconds>=limit()-30?'':'hidden'}>Il reste moins de 30 secondes. Terminez votre phrase.</p>
 ${(take.continuations||[]).map((c,i)=>`<div class="history-entry"><p>Suite ${i+1} · ${clock(c.duration)} · ${c.included===false?'exclue':'incluse dans l’export'}</p><audio controls preload="metadata" src="${media(c.audio)}" aria-label="Suite ${i+1}"></audio><button data-clip="${c.id}" data-include="${c.included===false}" ${disabled(locked)}>${c.included===false?'Inclure cette suite':'Exclure cette suite'}</button></div>`).join('')}`:''}
 ${take?`<hr class="separator"><h3>Transcription de l’enregistrement</h3><p class="small muted">${take.reviewedAt?'Transcription relue par vous.':'Transcription à relire après écoute.'} ${take.transcriptStale?'Les suites audio ont changé : retranscrivez avant de valider.':''} Source : ${esc(take.originalTranscriptSource||take.transcriptSource||'aucune')}.</p>
 <div class="row"><button id="transcribe-local" ${disabled(locked||!status.localTranscription||!take.audio||(take.originalTranscript!=null&&!take.transcriptStale))}>Transcrire sur ce Mac</button><button id="transcribe" ${disabled(locked||!status.transcription||!take.audio||(take.originalTranscript!=null&&!take.transcriptStale))}>Transcrire avec OpenAI</button></div><p class="small muted">La transcription locale reste sur ce Mac. OpenAI reçoit la prise et les suites incluses uniquement avec le bouton cloud. Une retranscription des suites conserve l’ancien texte dans l’historique.</p>
 <label for="answer-text">Texte prononcé · ne saisissez pas « je valide » ici</label><textarea id="answer-text" maxlength="12000" ${disabled(locked)}>${esc(editor)}</textarea><div class="row spacer"><button id="save-text" ${disabled(locked)}>Sauvegarder le texte</button><button id="review" ${disabled(locked||take.transcriptStale)}>Valider la transcription</button></div>
 <label for="editorial-note">Note ou ajout écrit · distinct de l’audio</label><textarea id="editorial-note" maxlength="12000" ${disabled(locked)}>${esc(noteEditor)}</textarea><button id="save-notes" ${disabled(locked)}>Sauvegarder la note</button><p class="small muted">Un ajout écrit n’est pas transformé en voix. Utilisez « Enregistrer une suite » pour le faire entendre.</p>
 ${take.originalTranscript!=null?`<details><summary>Première transcription automatique conservée</summary><blockquote>${esc(take.originalTranscript)}</blockquote></details>`:''}
 ${take.revisions?.length?`<details><summary>Historique conservé (${take.revisions.length})</summary>${take.revisions.slice().reverse().map(r=>`<p class="small">${new Date(r.at*1000).toLocaleString('fr-FR')}</p><blockquote>${esc(r.text||'[Texte vide]')}</blockquote>`).join('')}</details>`:''}`:''}</section>
 <aside class="panel quiet"><h3>Préparer votre copie</h3><p>L’approbation de l’audio et la validation du texte sont séparées. Les notes restent identifiées dans l’export.</p><div class="stack"><button id="export" ${disabled(locked)}>Télécharger les originaux (.zip)</button><button id="export-balanced" class="primary" ${disabled(locked)}>Télécharger la copie équilibrée</button></div><p class="small muted">Toutes les prises et suites sont conservées. Seules les suites incluses sont assemblées dans la copie d’écoute, après leur réponse d’origine.</p>${busy?'<p role="status">Traitement en cours…</p>':''}</aside></div>`;
}
function render(){if(!brief||!status)return;main.innerHTML=(failure?`<p class="error" role="alert">${esc(failure)}</p>`:'')+(pending?`<section class="panel"><h3>Une prise attend sa sauvegarde</h3><p class="small">Votre audio est conservé dans ce navigateur. Réessayez l’envoi local ou téléchargez-le avant de quitter.</p><div class="row"><button id="retry-upload" ${disabled(busy)}>Réessayer la sauvegarde</button><button id="download-pending">Télécharger cette prise</button><button id="discard-pending" class="danger" ${disabled(busy)}>Abandonner la copie en attente</button></div></section>`:'')+(session?room():home()); bind();}
function on(id,fn){document.getElementById(id)?.addEventListener('click',fn);}
async function saveEditor(){
 const text=editor, notes=noteEditor, saveNote=noteDirty, tid=current()?.id, aid=selected()?.id;
 if(dirty||(!selected()&&text.trim())) apply(await operation('text',{turn:tid,text,take:aid||null}));
 if(saveNote){try{apply(await operation('notes',{turn:tid,text:notes,take:aid}));}catch(error){noteEditor=notes;noteDirty=true;throw error;}}
}
function bind(){
 on('review-audio',()=>perform(async()=>{await saveEditor();apply(await operation('review',{turn:current().id,take:selected().id,kind:'audio'}));notice('Audio approuvé.');}));
 on('save-notes',()=>perform(async()=>{await saveEditor();notice('Note sauvegardée.');}));
 document.querySelector('#editorial-note')?.addEventListener('input',e=>{noteEditor=e.target.value;noteDirty=true;});
 on('record-continuation',()=>recording?stopRecording():beginRecording(selected().id));
 document.querySelectorAll('[data-clip]').forEach(el=>el.addEventListener('click',()=>perform(async()=>{await saveEditor();apply(await operation('continuation',{turn:current().id,take:selected().id,clip:el.dataset.clip,included:el.dataset.include==='true'}));})));
 document.querySelector('#pilot')?.addEventListener('change',e=>{pilot=e.target.value;brief=briefs[pilot];render();});
 document.querySelectorAll('[data-review]').forEach(el=>el.addEventListener('click',()=>perform(async()=>{await saveEditor();reviewIndex=Number(el.dataset.review);editor=selected()?.text||'';dirty=false;noteEditor=selected()?.editorialNote||'';noteDirty=false;})));
 on('review',()=>perform(async()=>{await saveEditor();apply(await operation('review',{turn:current().id,take:selected().id}));notice('Relecture validée.');}));
 on('transcribe-local',()=>perform(async()=>{await saveEditor();apply(await operation('transcribe',{turn:current().id,source:'local'}));}));
 on('export-balanced',()=>exportInterview(true));
 on('start',()=>{const mode=document.querySelector('#mode').value,maxSeconds=Number(document.querySelector('#max-seconds').value);perform(async()=>apply(await api('/api/sessions',{mode,pilot,maxSeconds})));});
 document.querySelector('#mode')?.addEventListener('change',e=>{document.querySelector('#mode-note').textContent=e.target.value==='local'?'Whisper transcrit sur ce Mac; Ollama génère la relance à partir du texte. Aucun repli vers le cloud.':e.target.value==='adaptive'?'Jarvis adaptera ses relances à vos réponses. Les textes seront transmis à OpenAI ; la voix dépend du fournisseur configuré.':'Les questions guidées sont préparées. Aucun appel AI n’est nécessaire pour les parcourir.';});
 document.querySelectorAll('.resume').forEach(el=>el.addEventListener('click',()=>perform(async()=>apply(await api('/api/sessions/'+el.dataset.id)))));
 on('home',()=>perform(async()=>{await saveEditor();session=null;history.replaceState(null,'',location.pathname);recent=await api('/api/sessions');}));
 on('record',()=>recording?stopRecording():beginRecording());
 document.querySelector('#answer-text')?.addEventListener('input',e=>{editor=e.target.value;dirty=true;});
 on('save-text',()=>perform(async()=>{await saveEditor();notice('Texte sauvegardé.');}));
 document.querySelector('#take')?.addEventListener('change',e=>{const aid=e.target.value;perform(async()=>{await saveEditor();apply(await operation('select',{turn:current().id,take:aid}));});});
 on('transcribe',()=>perform(async()=>{await saveEditor();apply(await operation('transcribe',{turn:current().id}));}));
 on('next',()=>perform(async()=>{await saveEditor();apply(await operation('next',{turn:current().id}));}));
 on('skip',()=>perform(async()=>{await saveEditor();apply(await operation('next',{turn:current().id,skip:true}));}));
 on('speech',()=>perform(async()=>apply(await operation('speech',{turn:current().id}))));
 on('pause',()=>perform(async()=>{await saveEditor();apply(await operation('pause'));}));
 on('end',()=>perform(async()=>{await saveEditor();apply(await operation('end'));}));
 on('export',()=>exportInterview(false));
 on('retry-upload',()=>perform(upload));
 on('discard-pending',()=>{if(confirm('Abandonner uniquement cette copie en attente ? Téléchargez-la d’abord si vous souhaitez la conserver.'))perform(async()=>{await disk('delete');pending=null;});});
 on('download-pending',()=>download(pending.blob,'louis-prise.'+(pending.blob.type.includes('mp4')?'m4a':pending.blob.type.includes('ogg')?'ogg':'webm')));
 const audio=document.querySelector('#jarvis-audio');audio?.addEventListener('play',()=>{const button=document.querySelector('#record');if(button)button.disabled=true;});
 const enableRecord=()=>{const button=document.querySelector('#record');if(button)button.disabled=busy||recording||session.status!=='active'||!!pending||!status.recording;};audio?.addEventListener('pause',enableRecord);audio?.addEventListener('ended',enableRecord);
}
async function exportInterview(balanced){return perform(async()=>{await saveEditor();const res=await fetch(`/api/sessions/${session.id}/export${balanced?'?balanced=1':''}`);if(!res.ok)throw new Error((await res.json()).error);download(await res.blob(),balanced?'interciel-entretien-equilibre.zip':'interciel-entretien.zip');notice('Export préparé. Vérifiez le téléchargement.');});}
function download(blob,name){const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000);}
async function beginRecording(parent=null){
 if(busy||recording||pending)return;
 if(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder){failure='Ce navigateur ne permet pas cet enregistrement. Ouvrez localhost dans Safari ou Chrome sur votre Mac.';render();return;}
 busy=true;failure='';render();
 try{
  await saveEditor();
  // Require durable recovery storage before asking for the microphone.
  const db=await openDB();db.close();
  document.querySelectorAll('audio').forEach(a=>a.pause());
  stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true},video:false});
  const mime=['audio/webm;codecs=opus','audio/mp4','audio/ogg;codecs=opus'].find(t=>MediaRecorder.isTypeSupported(t));
  recorder=mime?new MediaRecorder(stream,{mimeType:mime}):new MediaRecorder(stream);
  const chunks=[], sid=session.id,tid=current().id,aid=uuid();captureParent=parent;warned=false;
  recorder.ondataavailable=e=>{if(e.data.size)chunks.push(e.data);};
  recorder.onerror=()=>{notice('Erreur du micro. Tentative de sauvegarde de la prise.');stopRecording();};
  recorder.onstop=async()=>{
   clearInterval(timer);stream?.getTracks().forEach(t=>t.stop());stream=null;recording=false;busy=true;
   const blob=new Blob(chunks,{type:recorder.mimeType||mime||'audio/webm'});pending={sid,tid,aid,blob,parent};
   render();
   try{await disk('put',pending);await upload();}catch(error){failure=error.message;notice('La prise attend sa sauvegarde. Vous pouvez la télécharger.');}
   finally{busy=false;render();}
  };
  recorder.start(1000);recording=true;started=Date.now();seconds=0;busy=false;render();
  timer=setInterval(()=>{seconds=Math.floor((Date.now()-started)/1000);const el=document.querySelector('#record-time');if(el)el.textContent=clock(seconds)+' / '+clock(limit());if(!warned&&seconds>=limit()-30){warned=true;const warning=document.querySelector('#record-warning');if(warning)warning.hidden=false;notice('Il reste 30 secondes. Vous pourrez ajouter une suite.');}if(seconds>=limit()){notice('Limite atteinte. Sauvegarde de la prise; vous pourrez ajouter une suite.');stopRecording();}},250);
 }catch(error){stream?.getTracks().forEach(t=>t.stop());stream=null;failure=error.name==='NotAllowedError'?'Micro refusé. Autorisez-le dans les réglages du navigateur, puis réessayez.':error.message;busy=false;render();}
}
function stopRecording(){if(recorder?.state==='recording')recorder.stop();}
async function upload(){
 if(!pending)return;
 const p=pending;
 const response=await fetch(`/api/sessions/${p.sid}/audio?turn=${p.tid}&take=${p.aid}${p.parent?'&parent='+p.parent:''}`,{method:'POST',headers:{'Content-Type':p.blob.type},body:p.blob});
 const value=await response.json();if(!response.ok)throw new Error(value.error);
 await disk('delete');pending=null;apply(value);if(p.parent){reviewIndex=session.turns.findIndex(t=>t.id===p.tid);apply(value);}notice('Votre prise est sauvegardée sur ce Mac.');
}
window.addEventListener('beforeunload',e=>{if(recording||pending||dirty||noteDirty||busy){e.preventDefault();e.returnValue='';}});
async function boot(){try{[status,briefs,recent]=await Promise.all([api('/api/status'),api('/api/briefs'),api('/api/sessions')]);brief=briefs[pilot];try{pending=await disk('get')||null;}catch(_){/* Recording will explicitly report unavailable recovery storage. */}const sid=pending?.sid||location.hash.slice(1);if(/^[a-f0-9]{32}$/.test(sid))apply(await api('/api/sessions/'+sid));render();}catch(error){main.textContent='Impossible de charger le Studio : '+error.message;}}
boot();
