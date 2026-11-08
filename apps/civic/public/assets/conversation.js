// No persistence. A cleared/cancelled session cannot be repopulated by a late reply.
export class ChatSession {
  constructor({fetcher = (...args) => fetch(...args), onChange = () => {}, contentVersion}) {
    this.fetcher = fetcher;
    this.onChange = onChange;
    this.contentVersion = contentVersion;
    this.turns = [];
    this.pending = false;
    this.generation = 0;
    this.controller = null;
  }
  messages(question) {
    const previous = this.turns.filter(t => t.answer).slice(-4).flatMap(t => [
      {role:'user', content:t.question},
      {role:'assistant', content:t.answer.paragraphs.map(p=>p.text).join('\n\n') || t.answer.message}
    ]);
    // Keep full turns, dropping the oldest if the server's total limit would be exceeded.
    while(previous.reduce((n,m)=>n+m.content.length,0)+question.length>18000) previous.splice(0,2);
    return [...previous,{role:'user',content:question}];
  }
  async send(question) {
    question = question.trim();
    if(this.pending || !question || question.length>1500) return;
    const messages = this.messages(question);
    const generation = ++this.generation;
    const controller = new AbortController();
    this.controller = controller;
    const turn = {question,answer:null,error:null};
    this.turns.push(turn);
    this.pending = true;
    this.onChange();
    const timeout = setTimeout(()=>controller.abort(),60000);
    try {
      const response = await this.fetcher('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},
        body:JSON.stringify({messages,contentVersion:this.contentVersion}),signal:controller.signal});
      const data = await response.json();
      if(generation!==this.generation) return;
      if(!response.ok) throw new Error(data.error?.message || 'The reply could not be completed.');
      if(!Array.isArray(data.paragraphs)||!Array.isArray(data.citations)) throw new Error('The server returned an unreadable reply.');
      turn.answer = data;
    } catch(error) {
      if(generation!==this.generation) return;
      turn.error = error.name==='AbortError' ? 'Stopped waiting for the reply. OpenAI may still process a request already sent.' : error.message || 'The server could not be reached.';
    } finally {
      clearTimeout(timeout);
      if(generation===this.generation){this.pending=false;this.controller=null;this.onChange();}
    }
  }
  stop() {
    if(!this.pending) return;
    this.generation++;
    this.controller?.abort();this.controller=null;this.pending=false;
    this.turns.at(-1).error='Stopped waiting. OpenAI may still process a request already sent.';
    this.onChange();
  }
  clear() {
    this.generation++;
    this.controller?.abort();this.controller=null;this.pending=false;this.turns=[];
  }
}
