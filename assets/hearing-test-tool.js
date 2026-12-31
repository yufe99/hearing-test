(function(){
"use strict";
/* ---------- Router ---------- */
var views=["home","test","age","audiogram","guide","reviews","methodology","disclaimer","privacy","terms","contact"];
function show(id,push){
  if(views.indexOf(id)<0) id="home";
  views.forEach(function(v){document.getElementById("view-"+v).classList.toggle("active",v===id);});
  document.querySelectorAll("nav.main button").forEach(function(b){b.classList.toggle("active",b.getAttribute("data-nav")===id);});
  window.scrollTo({top:0,behavior:"instant" in window?"instant":"auto"});
  if(push!==false){ try{ history.pushState(null,"","#"+id); }catch(e){} }
}
document.addEventListener("click",function(e){
  var t=e.target.closest("[data-nav]"); if(!t) return;
  e.preventDefault(); show(t.getAttribute("data-nav"));
});
window.addEventListener("hashchange",function(){ show(location.hash.replace("#","")||"home",false); });
if(location.hash) show(location.hash.replace("#",""),false);

/* ---------- Toast ---------- */
var toastEl=document.getElementById("toast"),toastTimer=null;
function toast(msg){toastEl.textContent=msg;toastEl.classList.add("show");clearTimeout(toastTimer);toastTimer=setTimeout(function(){toastEl.classList.remove("show");},3400);}

/* ---------- Tool events (use / result) ----------
   Fired through the existing Plausible integration (plausible.shipsolo.io).
   Analytics must never block the tool: guarded by try/catch and existence checks. */
var useFired=false, resultFired=false, finishReason="completed";
function trackEvent(name, props){
  try{
    if(window.plausible){ window.plausible(name, {props: props || {}}); }
  }catch(e){ /* event loss is acceptable; the tool keeps working */ }
}

/* ---------- Audio engine ---------- */
var actx=null, calibGain=0.28, currentNodes=null;
function ctx(){ if(!actx){ var AC=window.AudioContext||window.webkitAudioContext; actx=new AC(); } if(actx.state==="suspended") actx.resume(); return actx; }
function stopTone(){ if(currentNodes){ try{currentNodes.osc.stop();}catch(e){} try{currentNodes.osc.disconnect();currentNodes.gain.disconnect();if(currentNodes.panner)currentNodes.panner.disconnect();}catch(e){} currentNodes=null; } }
function dbToGain(db){ var g=calibGain*Math.pow(10,(db-45)/20); return Math.min(0.95,Math.max(0.0004,g)); }
function playTone(freq,db,ear,dur){
  stopTone(); var c=ctx(), t=c.currentTime;
  var osc=c.createOscillator(); osc.type="sine"; osc.frequency.value=freq;
  var g=c.createGain(); var pan=c.createStereoPanner ? c.createStereoPanner() : null;
  var level=dbToGain(db);
  g.gain.setValueAtTime(0.0001,t);
  g.gain.exponentialRampToValueAtTime(level,t+0.08);
  g.gain.setValueAtTime(level,t+Math.max(0.09,dur-0.12));
  g.gain.exponentialRampToValueAtTime(0.0001,t+dur);
  if(pan){ pan.pan.value = ear==="L"?-1 : ear==="R"?1 : 0; osc.connect(g); g.connect(pan); pan.connect(c.destination); }
  else { osc.connect(g); g.connect(c.destination); }
  osc.start(t); osc.stop(t+dur+0.05);
  currentNodes={osc:osc,gain:g,panner:pan};
  return dur*1000;
}
function fmtF(f){ return f>=1000 ? (f/1000).toLocaleString("en-US")+",000 Hz".slice(0,0) || f.toLocaleString("en-US")+" Hz" : f+" Hz"; }
function fmtFreq(f){ return f.toLocaleString("en-US")+" Hz"; }

/* ---------- Mode selection ---------- */
var mode="quick";
function setMode(m){
  mode=m;
  [["homeModeQuick","quick"],["homeModeFull","full"],["testModeQuick","quick"],["testModeFull","full"]].forEach(function(p){
    var el=document.getElementById(p[0]); if(el) el.classList.toggle("selected",p[1]===m);
  });
}
document.getElementById("homeModeQuick").onclick=function(){setMode("quick");};
document.getElementById("homeModeFull").onclick=function(){setMode("full");};
document.getElementById("testModeQuick").onclick=function(){setMode("quick");};
document.getElementById("testModeFull").onclick=function(){setMode("full");};
document.getElementById("homeStart").onclick=function(){ show("test"); setStep(1); window.scrollTo(0,0); };
document.getElementById("heroStart").onclick=function(){ show("test"); setStep(1); window.scrollTo(0,0); };

/* ---------- Calibration ---------- */
var calSlider=document.getElementById("calSlider");
/* Calibration gain is kept low on purpose: tones up to the 70 dB maximum
   (+25 dB over the 45 dB calibration tone) must stay below the 0.95 gain cap,
   otherwise louder steps would all play at the same capped volume. */
calSlider.addEventListener("input",function(){ calibGain=calSlider.value/100*0.12; });
calibGain=calSlider.value/100*0.12;
document.getElementById("calPlay").onclick=function(){
  playTone(1000,45,"both",1.6);
  document.getElementById("calStatus").textContent="Playing at your calibration level — adjust the slider until it is clear and comfortable.";
};
document.getElementById("chkLeft").onclick=function(){ playTone(750,45,"L",1.2); toast("That tone should be in your LEFT ear only."); };
document.getElementById("chkRight").onclick=function(){ playTone(750,45,"R",1.2); toast("That tone should be in your RIGHT ear only."); };

/* ---------- Screening test engine ---------- */
var QUICK_FREQS=[250,500,1000,2000,4000,8000];
var FULL_FREQS=[125,250,500,1000,2000,4000,6000,8000,12000,16000,18000,20000];
var seq=[], si=0, results={R:{},L:{}}, cur=null, awaiting=false, testDone=false;

function setStep(n){
  [1,2,3].forEach(function(i){ document.getElementById("testStep"+i).style.display = i===n?"block":"none"; });
  document.querySelectorAll("#testSteps .step-pill").forEach(function(p){ p.classList.toggle("on", +p.getAttribute("data-sp")===n); });
  if(n===1) stopTone();
}
function buildSeq(){
  var freqs = mode==="quick"?QUICK_FREQS:FULL_FREQS;
  seq=[]; results={R:{},L:{}};
  ["R","L"].forEach(function(ear){ freqs.forEach(function(f){ seq.push({ear:ear,freq:f}); }); });
  si=0; testDone=false;
  useFired=false; resultFired=false; finishReason="completed";
}
/* staircase: levels tried per tone */
function startItem(){
  if(si>=seq.length){ finishTest(); return; }
  var item=seq[si];
  cur={ear:item.ear,freq:item.freq,level:50,phase:"descend",lastHeard:null,tries:0};
  document.getElementById("tEar").textContent = item.ear==="R"?"Right ear":"Left ear";
  document.getElementById("tFreq").textContent = fmtFreq(item.freq);
  document.getElementById("tCount").textContent = "Tone "+(si+1)+" of "+seq.length+" · "+(mode==="quick"?"Quick screening":"Full threshold test");
  document.getElementById("tProg").style.width = (si/seq.length*100)+"%";
  document.getElementById("tLevel").textContent="Listen… tap as soon as you hear the tone, even if it is very faint.";
  present();
}
function present(){
  awaiting=true;
  var pulse=document.getElementById("tPulse"); pulse.classList.add("playing");
  playTone(cur.freq,cur.level,cur.ear,1.4);
  setTimeout(function(){pulse.classList.remove("playing");},1450);
}
var MAX_LEVEL=70; /* loudest step; not hearing it is recorded as no response, never as a threshold */
function answer(heard){
  if(!awaiting||!cur) return; awaiting=false; stopTone();
  cur.tries++;
  if(cur.phase==="descend"){
    if(heard){ cur.lastHeard=cur.level; cur.level-=10; if(cur.level<0){ record(0); return; } }
    else if(cur.lastHeard!==null){ cur.phase="confirm"; cur.level=cur.lastHeard; }
    else { cur.phase="ascend"; cur.level+=10; if(cur.level>MAX_LEVEL){ record(null); return; } }
  } else if(cur.phase==="ascend"){
    if(heard){ cur.phase="confirm"; } /* re-present the same level once to confirm */
    else { cur.level+=10; if(cur.level>MAX_LEVEL){ record(null); return; } }
  } else { /* confirm / confirm2: verification at the candidate threshold */
    if(heard){ record(cur.level); return; }
    cur.level+=5; cur.phase="confirm2";
    if(cur.level>MAX_LEVEL){ record(null); return; }
  }
  present();
}
function record(val){
  results[cur.ear][cur.freq]=val;
  si++; startItem();
}
document.getElementById("btnHeard").onclick=function(){answer(true);};
document.getElementById("btnNot").onclick=function(){ answer(false); };
document.getElementById("btnReplay").onclick=function(){ if(cur){awaiting=true; present();} };
document.getElementById("btnQuit").onclick=function(){
  stopTone();
  if(si<4){ toast("A few more tones are needed before there is anything to show — test reset."); setStep(1); return; }
  seq.length=si; finishReason="ended_early"; finishTest();
};
document.getElementById("testStart").onclick=function(){
  buildSeq(); setStep(2); startItem();
  if(!useFired){ useFired=true; trackEvent("use",{mode:mode}); }
};

function finishTest(){
  stopTone(); testDone=true; setStep(3);
  if(!resultFired){
    resultFired=true;
    var noResponse=0;
    ["R","L"].forEach(function(ear){ Object.keys(results[ear]).forEach(function(f){ if(results[ear][f]===null) noResponse++; }); });
    var props={mode:mode, reason:finishReason};
    if(noResponse>0) props.no_response=noResponse;
    trackEvent("result", props);
  }
  document.getElementById("tProg").style.width="100%";
  document.getElementById("rMeta").textContent=(mode==="quick"?"Quick screening":"Full threshold test")+" · Completed "+new Date().toLocaleDateString("en-US",{year:"numeric",month:"long",day:"numeric"})+" · Tested frequencies: "+(mode==="quick"?"250 Hz – 8 kHz":"125 Hz – 20 kHz");
  drawAudiogram();
  document.getElementById("rSummary").innerHTML=buildSummary();
  document.getElementById("view-test").scrollIntoView();
}
function avgThreshold(ear){
  var vals=Object.keys(results[ear]).map(function(k){return results[ear][k];}).filter(function(v){return v!==null&&v!==undefined;});
  if(!vals.length) return null;
  /* speech frequencies weighted: use 500/1000/2000/4000 when present */
  var speech=[500,1000,2000,4000].map(function(f){return results[ear][f];}).filter(function(v){return v!==null&&v!==undefined;});
  var use=speech.length>=2?speech:vals;
  return Math.round(use.reduce(function(a,b){return a+b;},0)/use.length);
}
function band(avg){
  if(avg===null) return "not measured";
  if(avg<=25) return "within the typical screening range (0–25 dB)";
  if(avg<=40) return "above the typical screening range — soft sounds needed more volume (26–40 dB)";
  if(avg<=70) return "well above the typical screening range (41–70 dB)";
  return "well above the typical screening range (over 70 dB)";
}
function buildSummary(){
  var ra=avgThreshold("R"), la=avgThreshold("L");
  var html="<h3>What your screening suggests</h3>";
  html+="<p><strong>Right ear:</strong> average threshold across speech frequencies "+(ra===null?"could not be measured":("≈ "+ra+" dB — "+band(ra)))+".<br><strong>Left ear:</strong> "+(la===null?"could not be measured":("≈ "+la+" dB — "+band(la)))+".</p>";
  var raised=(ra!==null&&ra>25)||(la!==null&&la>25);
  var asym=ra!==null&&la!==null&&Math.abs(ra-la)>=15;
  var noResp=0;
  ["R","L"].forEach(function(ear){ Object.keys(results[ear]).forEach(function(f){ if(results[ear][f]===null) noResp++; }); });
  if(asym) html+="<p><strong>One ear differs clearly from the other</strong> in this screening (a gap of about "+Math.abs(ra-la)+" dB). Differences between ears are something professionals take seriously — please book an in-person hearing evaluation rather than re-testing online.</p>";
  if(raised||ra===null||la===null||noResp>0){
    html+="<p>Because one or both ears needed more volume than the typical screening range at speech frequencies, the sensible next step is a <strong>professional, in-person hearing evaluation</strong>, where calibrated equipment can measure your hearing properly and a professional can explain your options. This screening cannot say why thresholds were raised, and it does not diagnose any condition.</p>";
    if(noResp>0) html+="<p class='small'><strong>Some tones were not heard even at the maximum level</strong> this screening plays, so no threshold could be recorded for them (marked “no response” on the chart). First check your headphones, connections and volume and retake the test in a quiet room; if tones are still not heard, book a professional evaluation rather than relying on this result.</p>";
  }
  else html+="<p>Your thresholds at speech frequencies fell within the typical screening range on this equipment. That is reassuring, but it is not a clean bill of health: this screening cannot detect every hearing or ear condition, and if you notice changes — or people keep telling you the TV is loud — book a professional evaluation anyway.</p>";
  html+="<p class='small'>Remember: home headphones are not calibrated, so treat these numbers as an indication to discuss with a professional, not as measurements.</p>";
  return html;
}

/* ---------- Audiogram (SVG) ---------- */
function drawAudiogram(){
  var freqs=(mode==="quick"?QUICK_FREQS:FULL_FREQS);
  var W=720,H=430,pl=64,pr=18,pt=26,pb=52, iw=W-pl-pr, ih=H-pt-pb;
  var fmin=Math.log10(100), fmax=Math.log10(20000);
  function X(f){ return pl + (Math.log10(f)-fmin)/(fmax-fmin)*iw; }
  function Y(db){ return pt + (db+10)/100*ih; }
  var s='<svg viewBox="0 0 '+W+' '+H+'" width="100%" role="img" aria-label="Audiogram chart of screening thresholds" style="min-width:520px">';
  s+='<rect x="'+pl+'" y="'+Y(0)+'" width="'+iw+'" height="'+(Y(25)-Y(0))+'" fill="var(--brand)" opacity="0.10"/>';
  for(var db=-10;db<=90;db+=10){
    s+='<line x1="'+pl+'" y1="'+Y(db)+'" x2="'+(W-pr)+'" y2="'+Y(db)+'" stroke="var(--line)" stroke-width="'+(db===0?1.6:1)+'"/>';
    s+='<text x="'+(pl-10)+'" y="'+(Y(db)+4)+'" text-anchor="end" font-size="12" fill="var(--muted)">'+db+'</text>';
  }
  s+='<text x="16" y="'+(pt+ih/2)+'" transform="rotate(-90 16 '+(pt+ih/2)+')" text-anchor="middle" font-size="12" fill="var(--muted)">Threshold (dB HL, approx.)</text>';
  freqs.forEach(function(f){
    s+='<line x1="'+X(f)+'" y1="'+pt+'" x2="'+X(f)+'" y2="'+(pt+ih)+'" stroke="var(--line)" stroke-dasharray="3 4"/>';
    s+='<text x="'+X(f)+'" y="'+(pt+ih+22)+'" text-anchor="middle" font-size="12" fill="var(--muted)">'+(f>=1000?(f/1000)+"k":f)+'</text>';
  });
  s+='<text x="'+(pl+iw/2)+'" y="'+(H-6)+'" text-anchor="middle" font-size="12" fill="var(--muted)">Frequency (Hz)</text>';
  function series(ear,color,shape){
    var pts=freqs.filter(function(f){return results[ear][f]!==null&&results[ear][f]!==undefined;});
    if(pts.length>1){
      s+='<polyline fill="none" stroke="'+color+'" stroke-width="2.4" points="'+pts.map(function(f){return X(f)+","+Y(results[ear][f]);}).join(" ")+'"/>';
    }
    pts.forEach(function(f){
      var x=X(f),y=Y(results[ear][f]);
      if(shape==="o") s+='<circle cx="'+x+'" cy="'+y+'" r="6.5" fill="var(--surface)" stroke="'+color+'" stroke-width="2.6"/>';
      else s+='<path d="M'+(x-6)+' '+(y-6)+' L'+(x+6)+' '+(y+6)+' M'+(x+6)+' '+(y-6)+' L'+(x-6)+' '+(y+6)+'" stroke="'+color+'" stroke-width="2.6" stroke-linecap="round"/>';
    });
    var missed=freqs.filter(function(f){return results[ear][f]===null;});
    missed.forEach(function(f){ s+='<text x="'+X(f)+'" y="'+(pt+ih-8)+'" text-anchor="middle" font-size="11" fill="var(--muted)">no response</text>'; });
  }
  series("R","var(--red)","o"); series("L","var(--blue)","x");
  s+="</svg>";
  document.getElementById("audiogram").innerHTML=s;
}

/* ---------- Report download & share ---------- */
function reportText(){
  var lines=["HEARING SCREENING REPORT — Hearing Test","Date: "+new Date().toLocaleString("en-US"),"Mode: "+(mode==="quick"?"Quick screening (250 Hz – 8 kHz)":"Full threshold test (125 Hz – 20 kHz)"),""];
  ["R","L"].forEach(function(ear){
    lines.push((ear==="R"?"RIGHT EAR":"LEFT EAR")+":");
    Object.keys(results[ear]).sort(function(a,b){return a-b;}).forEach(function(f){
      var v=results[ear][f];
      lines.push("  "+fmtFreq(+f)+": "+(v===null?"no response at maximum level":"≈ "+v+" dB HL (approx.)"));
    });
    var a=avgThreshold(ear);
    lines.push("  Speech-frequency average: "+(a===null?"n/a":"≈ "+a+" dB — "+band(a)));
    lines.push("");
  });
  lines.push("IMPORTANT: This is a screening result from uncalibrated home equipment. It is NOT a diagnosis and does not establish whether you have hearing loss. Only a professional hearing evaluation can diagnose hearing conditions. If you have concerns, please see a hearing care professional.");
  return lines.join("\n");
}
document.getElementById("btnDownload").onclick=function(){
  var blob=new Blob([reportText()],{type:"text/plain"});
  var a=document.createElement("a"); a.href=URL.createObjectURL(blob); a.download="hearing-screening-report.txt"; a.click();
  setTimeout(function(){URL.revokeObjectURL(a.href);},2000);
  toast("Report downloaded. Consider bringing it to a professional hearing evaluation.");
};
function shareText(text){
  if(navigator.share){ navigator.share({title:"My hearing screening",text:text}).catch(function(){}); }
  else if(navigator.clipboard){ navigator.clipboard.writeText(text).then(function(){toast("Copied — paste it anywhere to share.");}); }
  else toast("Sharing isn't available in this browser.");
}
document.getElementById("btnShare").onclick=function(){
  var ra=avgThreshold("R"),la=avgThreshold("L");
  shareText("I took a free online hearing screening. Right ear ≈ "+(ra===null?"not measured":ra+" dB")+", left ear ≈ "+(la===null?"not measured":la+" dB")+" (screening only — not a diagnosis). Try it: search “Hearing Test” online screening.");
};
document.getElementById("btnEmailResult").onclick=function(){
  /* Opens the visitor's own email app with the summary addressed to
     themselves. Nothing is sent to or stored by this site. */
  var subject=encodeURIComponent("My hearing screening summary");
  var body=encodeURIComponent(reportText()+"\n\nFree screening: https://hearingtest.biz/");
  window.location.href="mailto:?subject="+subject+"&body="+body;
};
document.getElementById("btnRetake").onclick=function(){ setStep(1); };

/* ---------- Hearing age test ---------- */
var AGE_STEPS=[20000,19000,18000,17000,16000,15000,14000,13000,12000,11000,10000,9000,8000];
var AGE_MAP=[[18000,"under 20"],[17000,"around 20–24"],[16000,"around 25–29"],[15000,"around 30–34"],[14000,"around 35–39"],[13000,"around 40–44"],[12000,"around 45–49"],[11000,"around 50–54"],[10000,"around 55–59"],[9000,"around 60+"]];
var ageSeq=[], ai=0, ageResult=null, ageCheat=false, ageCatchDone=false, agePending=null;
function ageShow(n){ [1,2,3].forEach(function(i){document.getElementById("ageStep"+i).style.display=i===n?"block":"none";}); }
document.getElementById("ageStart").onclick=function(){
  ageSeq=AGE_STEPS.slice(); ai=0; ageResult=null; ageCheat=false; ageCatchDone=false; agePending=null;
  /* insert one silent catch trial at a random early position */
  var pos=2+Math.floor(Math.random()*3);
  ageSeq.splice(pos,0,0);
  ageShow(2); agePresent();
};
function agePresent(){
  var f=ageSeq[ai];
  /* The silent catch trial must look identical to a real tone, or it catches nobody. */
  document.getElementById("aFreq").textContent = f===0 ? fmtFreq(agePending||ageSeq[ai+1]||8000) : fmtFreq(f);
  document.getElementById("aHint").textContent = "Listen carefully — can you hear a tone?";
  document.getElementById("aProg").style.width=(ai/ageSeq.length*100)+"%";
  var pulse=document.getElementById("aPulse"); pulse.classList.add("playing");
  if(f>0) playTone(f,55,"both",1.6); else stopTone();
  setTimeout(function(){pulse.classList.remove("playing");},1650);
}
function ageAnswer(heard){
  var f=ageSeq[ai]; stopTone();
  if(f===0){
    if(heard) ageCheat=true;
    ageCatchDone=true;
    if(agePending!==null){ ageFinish(agePending); return; }
    ai++; if(ai>=ageSeq.length){ ageFinish(null); return; } agePresent(); return;
  }
  if(heard){
    if(!ageCatchDone){ /* run the silent check before accepting an early "heard" */
      agePending=f; ai=ageSeq.indexOf(0); agePresent(); return;
    }
    ageFinish(f); return;
  }
  ai++; if(ai>=ageSeq.length){ ageFinish(null); return; } agePresent();
}
function ageFinish(f){
  ageResult=f; ageShow(3);
  if(f===null){
    document.getElementById("ageBig").textContent="—";
    document.getElementById("ageLine").textContent="No tone was reported heard — not even the lowest tone in this sweep (8,000 Hz), so no hearing-age estimate can be made from this run.";
    document.getElementById("ageNote").textContent="Check your headphones, connections and volume, then retake it in a quiet room. If you still hear nothing, book a professional hearing evaluation. Screening only — not a diagnosis.";
    document.getElementById("aProg").style.width="100%";
    return;
  }
  var label="60+", disp="~60+";
  for(var i=0;i<AGE_MAP.length;i++){ if(f>=AGE_MAP[i][0]){ label=AGE_MAP[i][1]; break; } }
  disp = f>=18000?"under 20":("~"+label.replace("around ","").split("–")[0].replace("+","")+ (label.indexOf("–")>-1?"s":""));
  document.getElementById("ageBig").textContent = f>=18000 ? "< 20" : "~"+label.replace("around ","");
  document.getElementById("ageLine").textContent="Highest tone heard: "+fmtFreq(f)+" · Typical for people "+label+".";
  document.getElementById("ageNote").textContent = ageCheat
    ? "Note: you reported hearing a silent check tone, so treat this run as unreliable — retake it and answer only when you truly hear a tone. Screening only — not a diagnosis."
    : "Estimated from a single high-frequency tone on your own equipment. Screening only — not a diagnosis.";
  document.getElementById("aProg").style.width="100%";
}
document.getElementById("aHeard").onclick=function(){ageAnswer(true);};
document.getElementById("aNot").onclick=function(){ageAnswer(false);};
document.getElementById("aReplay").onclick=function(){agePresent();};
document.getElementById("ageRetake").onclick=function(){ageShow(1);};
document.getElementById("ageShare").onclick=function(){
  shareText(ageResult===null
    ? "I took the free hearing age screening but reported hearing no tone in the sweep, so no estimate was made. (Screening only, not a diagnosis.)"
    : "My hearing age is "+document.getElementById("ageBig").textContent+" — highest tone I could hear: "+fmtFreq(ageResult)+". (Fun screening only, not a diagnosis.) Take the free hearing age test online.");
};
document.getElementById("ageDownload").onclick=function(){
  var cv=document.createElement("canvas"); cv.width=1080; cv.height=1080; var g=cv.getContext("2d");
  g.fillStyle="#0e7490"; g.fillRect(0,0,1080,1080);
  g.fillStyle="rgba(255,255,255,.85)"; g.font="700 40px sans-serif"; g.textAlign="center";
  g.fillText("M Y   H E A R I N G   A G E",540,300);
  g.fillStyle="#ffffff"; g.font="800 190px Archivo, sans-serif";
  g.fillText(document.getElementById("ageBig").textContent,540,540);
  g.font="44px sans-serif"; g.fillStyle="rgba(255,255,255,.92)";
  g.fillText(ageResult===null ? "No tone heard in this run" : "Highest tone heard: "+fmtFreq(ageResult),540,660);
  g.font="34px sans-serif"; g.fillStyle="rgba(255,255,255,.75)";
  g.fillText("Screening only — not a diagnosis.",540,880);
  g.fillText("Free hearing screening · Hearing Test",540,940);
  var a=document.createElement("a"); a.href=cv.toDataURL("image/png"); a.download="my-hearing-age.png"; a.click();
  toast("Result card downloaded.");
};

/* ---------- Contact ---------- */
document.getElementById("contactForm").addEventListener("submit",function(e){
  e.preventDefault();
  var name=document.getElementById("cName").value, email=document.getElementById("cEmail").value, msg=document.getElementById("cMsg").value;
  var body=encodeURIComponent("From: "+name+" <"+email+">\n\n"+msg);
  var a=document.createElement("a");
  a.href="mailto:hello@hearingtest.biz?subject="+encodeURIComponent("Hearing Test — website message")+"&body="+body;
  document.body.appendChild(a); a.click(); a.remove();
  toast("Opening your email app…");
});
})();