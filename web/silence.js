// Shared pure timing policy, tested separately from microphone hardware.
(function(root){
 class SilenceGate{
  constructor(now=0,quietMs=3000,maxMs=90000){this.start=now;this.last=now;this.heard=false;this.quietMs=quietMs;this.maxMs=maxMs;}
  activity(now){this.heard=true;this.last=now;}
  check(now){if(now-this.start>=this.maxMs)return 'limit';if(this.heard&&now-this.last>=this.quietMs)return 'silence';if(!this.heard&&now-this.start>=12000)return 'empty';return '';}
 }
 root.SilenceGate=SilenceGate;
 if(typeof module!=='undefined')module.exports=SilenceGate;
})(typeof window!=='undefined'?window:globalThis);
