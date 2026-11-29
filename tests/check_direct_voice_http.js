// Real HTTP to Python; microphone/provider/voice output are simulated.
const assert=require('assert'),fs=require('fs'),crypto=require('crypto');
const Voice=require('../web/voice.js'),Gate=require('../web/silence.js');
let cookie='',csrf='',v,now=0,rec,interval,spoken=[],starts=0,lastTranscript='',pending;
const timers=new Map();let timerID=0;
const base=process.argv[2];
async function request(path,body){const r=await fetch(base+path,{method:body===undefined?'GET':'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf,'Cookie':cookie},body:body===undefined?undefined:JSON.stringify(body)});const sc=r.headers.get('set-cookie');if(sc)cookie=sc.split(';')[0];const data=await r.json();assert.equal(r.status,200,JSON.stringify(data));return data;}
class Recognition{constructor(){rec=this;}start(){starts++;this.onstart?.();}stop(){this.onend?.();}abort(){}}
class AudioContext{async resume(){}createAnalyser(){return{fftSize:2048,getFloatTimeDomainData(a){a.fill(0);}};}createMediaStreamSource(){return{connect(){}};}close(){return Promise.resolve();}}
const env={SpeechRecognition:Recognition,SilenceGate:Gate,AudioContext,Date:{now:()=>now},navigator:{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[{stop(){}}]})}},SpeechSynthesisUtterance:class{constructor(text){this.text=text;}},speechSynthesis:{cancel(){},speak(u){spoken.push(u);}},setTimeout:(fn,ms)=>{let id=++timerID;timers.set(id,{fn,due:now+ms});return id;},clearTimeout:id=>timers.delete(id),setInterval:fn=>(interval=fn,++timerID),clearInterval(){}};
async function flush(){for(let i=0;i<8;i++)await Promise.resolve();}
async function tick(ms){const target=now+ms;while(true){let entries=[...timers].filter(([id,t])=>t.due<=target).sort((a,b)=>a[1].due-b[1].due);if(!entries.length)break;const[id,t]=entries[0];timers.delete(id);now=t.due;t.fn();await flush();}now=target;await flush();}
const voice=new Voice({env,submit:text=>{pending=(async()=>{v=await request('/api/visits/'+v.id+'/answers',{event_id:crypto.randomUUID(),question:v.question.id,revision:v.revision,text});assert.equal(v.accepted,true);if(v.question)voice.ask(v.id+'-'+v.revision,v.question.text,v.question.kind!=='review');})();return pending;},transcript:text=>lastTranscript=text});
(async()=>{
 const boot=await request('/api/session');csrf=boot.csrf;assert.ok(boot.doctors.length>=8);v=await request('/api/visits',{patient_name:'Test Patient'});voice.enabled=true;voice.ask(v.id+'-'+v.revision,v.question.text);
 const phrases=['five feet eleven','thirty two','80 kg kg','male','I have moderate pain in chest'];
 for(const raw of phrases){const oldRevision=v.revision;const qText=v.question.text;assert.equal(spoken.at(-1).text,qText,'only the question should be spoken');spoken.at(-1).onend();await tick(400);assert.ok(voice.active,'mic should open automatically');
 rec.onresult({resultIndex:0,results:[Object.assign([{transcript:raw}],{isFinal:true})]});await tick(2999);interval();assert.equal(v.revision,oldRevision);await tick(1);interval();await pending;
 assert.equal(v.revision,oldRevision+1);assert.equal(lastTranscript,raw);console.log(raw+' => '+v.events.at(-1).answer+' => '+v.question.id);}
 assert.equal(v.answers.weight,'76-80 kg');assert.equal(v.answers.issue,'Chest pain');assert.equal(v.question.id,'chest_now');assert.equal(starts,5);
 voice.pause();console.log('PASS: actual browser-controller code -> actual HTTP -> Python -> next question; fake speech hardware only.');
})().catch(e=>{console.error(e);process.exitCode=1;});
