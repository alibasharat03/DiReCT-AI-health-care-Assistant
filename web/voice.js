/* Direct-page voice controller: no iframe, postMessage or form widget bridge. */
(function(root){
class VoiceController{
 constructor(o={}){this.w=o.env||root;this.submit=o.submit;this.status=o.status||(()=>{});this.transcript=o.transcript||(()=>{});this.level=o.level||(()=>{});this.handsfree=o.handsfree||(()=>true);this.enabled=false;this.active=false;this.seq=0;this.timer=null;this.openTimer=null;this.finishTimer=null;this.rec=null;this.stream=null;this.ctx=null;this.parts=[];this.sent=false;this.finishing=false;this.listeningAllowed=false;this.contextKey='';this.prompt='';this.attempt=0;}
 stopAudio(){this.active=false;this.finishing=false;this.w.clearInterval(this.timer);this.w.clearTimeout(this.openTimer);this.w.clearTimeout(this.finishTimer);if(this.rec){let r=this.rec;this.rec=null;r.onend=null;r.onerror=null;r.onresult=null;r.abort();}if(this.stream){this.stream.getTracks().forEach(t=>t.stop());this.stream=null;}if(this.ctx){this.ctx.close().catch(()=>{});this.ctx=null;}this.level(0);}
 cancelSpeech(){this.seq++;if(this.w.speechSynthesis)this.w.speechSynthesis.cancel();}
 pause(){this.enabled=false;this.attempt++;this.stopAudio();this.cancelSpeech();this.status('Voice paused. Repeat the question to resume.');}
 screenOff(){this.attempt++;this.stopAudio();this.cancelSpeech();}
 ask(key,text,canListen=true){this.contextKey=key;this.prompt=text;this.listeningAllowed=canListen;this.stopAudio();this.cancelSpeech();if(!this.enabled)return;this.speak();}
 repeat(){this.enabled=true;this.speak();}
 speak(){this.stopAudio();this.cancelSpeech();const seq=this.seq,key=this.contextKey;
  const done=()=>{if(seq!==this.seq||key!==this.contextKey||!this.enabled)return;if(this.listeningAllowed&&this.handsfree()){this.status('Your turn. Opening microphone…');this.openTimer=this.w.setTimeout(()=>{if(seq===this.seq&&key===this.contextKey&&this.enabled)this.listen();},400);}else this.status(this.listeningAllowed?'Your turn. Speak or choose an answer.':'Please follow the message on screen.');};
  if(!this.w.speechSynthesis||!this.w.SpeechSynthesisUtterance){this.status('Speech output is unavailable. Please read the question.');done();return;}
  const u=new this.w.SpeechSynthesisUtterance(this.prompt);u.lang='en-GB';u.rate=.96;this.status('Reading your question…');u.onend=done;u.onerror=e=>{if(!['canceled','interrupted'].includes(e.error))done();};this.w.speechSynthesis.speak(u);
 }
 async listen(){
  if(!this.listeningAllowed)return;const Recognition=this.w.SpeechRecognition||this.w.webkitSpeechRecognition;
  if(!Recognition){this.status('Voice input is not supported here. Please use Chrome/Edge or the answer buttons.');return;}
  this.enabled=true;this.stopAudio();this.cancelSpeech();const id=++this.attempt,key=this.contextKey;this.parts=[];this.sent=false;this.status('Opening microphone…');
  try{
   const media=await this.w.navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true,autoGainControl:true}});
   if(id!==this.attempt||key!==this.contextKey){media.getTracks().forEach(t=>t.stop());return;}
   this.stream=media;this.ctx=new (this.w.AudioContext||this.w.webkitAudioContext)();await this.ctx.resume();if(id!==this.attempt||!this.ctx)return;
   const analyser=this.ctx.createAnalyser();analyser.fftSize=2048;this.ctx.createMediaStreamSource(media).connect(analyser);const samples=new Float32Array(analyser.fftSize);
   this.gate=new this.w.SilenceGate(this.w.Date.now(),3000,90000);this.active=true;this.finishing=false;this.rec=new Recognition();this.rec.lang='en-GB';this.rec.continuous=true;this.rec.interimResults=true;let base=0;
   this.rec.onstart=()=>this.status('Listening — tell me your answer.');
   this.rec.onresult=e=>{for(let i=e.resultIndex;i<e.results.length;i++)this.parts[base+i]=e.results[i][0].transcript.trim();if(this.active&&!this.gate.heard&&this.parts.some(Boolean))this.gate.activity(this.w.Date.now());this.transcript(this.parts.join(' ').trim());};
   this.rec.onerror=e=>{if(this.finishing)return;if(e.error==='no-speech'){this.finish();return;}this.stopAudio();this.status('Voice error: '+e.error+'. Please try Speak now or use an answer button.');};
   this.rec.onend=()=>{if(this.finishing){this.deliver();return;}if(this.active){base=this.parts.length;try{this.rec.start();}catch(e){this.finish();}}};
   this.rec.start();this.timer=this.w.setInterval(()=>{if(!this.active||!this.ctx)return;analyser.getFloatTimeDomainData(samples);let sum=0;for(let x of samples)sum+=x*x;let rms=Math.sqrt(sum/samples.length);this.level(Math.min(100,rms*1300));if(rms>.018)this.gate.activity(this.w.Date.now());if(this.gate.check(this.w.Date.now()))this.finish();},100);
  }catch(e){this.stopAudio();this.status('Microphone unavailable. Allow microphone access, or use the answer buttons.');}
 }
 finish(){if(!this.active||this.finishing)return;this.active=false;this.finishing=true;this.w.clearInterval(this.timer);this.status('Finishing your answer…');try{this.rec.stop();}catch(e){this.deliver();}if(!this.sent)this.finishTimer=this.w.setTimeout(()=>this.deliver(),900);}
 async deliver(){if(this.sent)return;this.sent=true;const text=this.parts.join(' ').trim();this.stopAudio();if(!text){this.status('I did not hear an answer. Tap Repeat question or Speak now to try again.');return;}this.status('Saving your answer…');try{await this.submit(text);}catch(e){this.status('Could not send the answer. Use Retry answer; your words are kept on screen.');}}
}
root.VoiceController=VoiceController;if(typeof module!=='undefined')module.exports=VoiceController;
})(typeof window!=='undefined'?window:globalThis);
