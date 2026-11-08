import test from 'node:test';
import assert from 'node:assert/strict';
import {ChatSession} from '../public/assets/conversation.js';
const result={status:'answered',paragraphs:[{text:'Fixture reply',citations:['article3-p1']}],citations:[],message:null};
const ok=()=>({ok:true,json:async()=>result});

test('only explicit chat turns are sent; follow-up context is bounded',async()=>{
  const requests=[];
  const chat=new ChatSession({contentVersion:'test-version',fetcher:async(url,options)=>{requests.push(JSON.parse(options.body));return ok();}});
  for(let i=0;i<7;i++)await chat.send('Question '+i);
  assert.equal(requests.at(-1).messages.length,9);
  assert.equal(requests.at(-1).messages[0].content,'Question 2');
  assert.deepEqual(Object.keys(requests[0]),['messages','contentVersion']);
});
test('clear aborts and ignores a late reply',async()=>{
  let finish,signal;
  const chat=new ChatSession({contentVersion:'test',fetcher:(_url,options)=>{signal=options.signal;return new Promise(resolve=>{finish=resolve;});}});
  const pending=chat.send('Fictional question');chat.clear();finish(ok());await pending;
  assert.equal(signal.aborted,true);assert.deepEqual(chat.turns,[]);assert.equal(chat.pending,false);
});
test('stop retains an honest cancellation and prevents late response replacement',async()=>{
  let finish;
  const chat=new ChatSession({contentVersion:'test',fetcher:()=>new Promise(resolve=>{finish=resolve;})});
  const pending=chat.send('Question');chat.stop();finish(ok());await pending;
  assert.equal(chat.turns[0].answer,null);assert.match(chat.turns[0].error,/may still process/);
});
test('provider errors are visible and are not recycled as assistant context',async()=>{
  const chat=new ChatSession({contentVersion:'test',fetcher:async()=>({ok:false,json:async()=>({error:{message:'AI unavailable'}})})});
  await chat.send('Fictional question');assert.equal(chat.turns[0].error,'AI unavailable');
  assert.deepEqual(chat.messages('Try again'),[{role:'user',content:'Try again'}]);
});
test('double submits and oversized questions do not issue additional requests',async()=>{
  let finish,calls=0;
  const chat=new ChatSession({contentVersion:'test',fetcher:()=>{calls++;return new Promise(resolve=>{finish=resolve;});}});
  await chat.send('x'.repeat(1501));assert.equal(calls,0);
  const pending=chat.send('First');await chat.send('Second');assert.equal(calls,1);finish(ok());await pending;
});
