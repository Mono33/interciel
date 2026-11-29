// Controller regression tests with a fake microphone; no browser or hardware access.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import { randomUUID } from 'node:crypto';
const source=fs.readFileSync(new URL('../public/assets/app.js',import.meta.url),'utf8').replace(/\nboot\(\);\s*$/,'');
async function check(maxSeconds,parent){
 let now=1000,tick,stops=0,trackStops=0,stopTask;
 const elements={'#main':{},'#record-time':{textContent:''},'#record-warning':{hidden:true}};
 class FakeRecorder{
  static isTypeSupported(){return true;}
  constructor(){this.mimeType='audio/webm';this.state='inactive';}
  start(){this.state='recording';this.ondataavailable({data:new Blob(['test audio'],{type:this.mimeType})});}
  stop(){this.state='inactive';stops++;stopTask=this.onstop();}
 }
 const sandbox={Blob,crypto:{randomUUID},MediaRecorder:FakeRecorder,Date:class extends Date{static now(){return now;}},
  document:{querySelector:s=>elements[s]||null,querySelectorAll:()=>[]},
  window:{MediaRecorder:FakeRecorder,addEventListener(){}},
  navigator:{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[{stop(){trackStops++;}}]})}},
  setInterval:fn=>{tick=fn;return 1;},clearInterval(){},setTimeout(){},clearTimeout(){},history:{replaceState(){}}};
 vm.createContext(sandbox);vm.runInContext(source,sandbox);
 vm.runInContext(`render=()=>{};notice=()=>{};openDB=async()=>({close(){}});disk=async()=>{};upload=async()=>{};
  session={id:'s',status:'completed',maxAnswerSeconds:${maxSeconds},turns:[{id:'t',selected:'a',answers:[{id:'a',audio:'original.webm',text:''}]}]};
  status={recording:true};`,sandbox);
 await vm.runInContext(`beginRecording(${JSON.stringify(parent)})`,sandbox);
 now=1000+(maxSeconds-31)*1000;tick();assert.equal(elements['#record-warning'].hidden,true);assert.equal(stops,0);
 now=1000+(maxSeconds-30)*1000;tick();assert.equal(elements['#record-warning'].hidden,false);assert.equal(stops,0);
 now=1000+maxSeconds*1000;tick();await stopTask;
 assert.equal(stops,1);assert.equal(trackStops,1);
 assert.equal(vm.runInContext('pending.parent',sandbox),parent);
 assert.equal(vm.runInContext('pending.tid',sandbox),'t');assert.equal(vm.runInContext('pending.blob.size',sandbox),10);
 assert.equal(vm.runInContext('recording',sandbox),false);
}
await check(180,'a');await check(300,null);
console.log('PASS: 3/5-minute warnings, automatic stop, track cleanup and continuation recovery target (simulated microphone).');
