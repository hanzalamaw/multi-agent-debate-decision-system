import * as Stage from './scene.js';
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const api=async(p,o={})=>{const r=await fetch('/api'+p,{headers:{'Content-Type':'application/json'},method:o.method,body:o.body?JSON.stringify(o.body):undefined});if(!r.ok)throw new Error((await r.json().catch(()=>({}))).detail||r.statusText);return r.json()};
const COL=['#cfd3d6','#b8444f','#d08a3c','#8fa58b','#c9784a','#d9a5a0','#5f8a8b','#9a3b49'];
const ST=[['classify','Classify'],['round1','Opening'],['csp','Assign'],['round2','Rebuttal'],['ratings','Rate'],['risk','Stress'],['bayes','Belief'],['plan','Plan'],['verdict','Verdict']];
const NAMES=['Logic','Emotion','Log Kya Kahenge','The Comment Section','FOMO vs JOMO','Bestie','Pre-Mortem',"Devil's Advocate"];
let opts=[],ctx={},mode='template';
Stage.init($('#gl'));
// cursor
const cur=$('#cur');addEventListener('pointermove',e=>gsap.to(cur,{x:e.clientX,y:e.clientY,duration:.35,ease:'power3'}));
// intro
const logo=$('#logo');logo.innerHTML=[...logo.textContent].map(c=>`<span>${c}</span>`).join('');
gsap.from('#logo span',{y:90,opacity:0,rotateX:-80,stagger:.07,duration:1.4,ease:'expo.out',delay:.3});gsap.from('.intro-in .eyebrow,.tag,#enter',{opacity:0,y:20,stagger:.25,duration:1.2,delay:1.2});
$('#enter').onclick=()=>{gsap.to('#intro',{opacity:0,duration:1.4,onComplete:()=>$('#intro').remove()});Stage.intro();gsap.from(['#left','#right','header','#track'],{opacity:0,y:30,stagger:.15,duration:1.2,delay:.6})};
// status
api('/health').then(h=>{const p=$('#status');p.classList.toggle('ok',!!h.ollama_models);$('span',p).textContent=`${h.ollama_models?'Ollama ready':'Template only'} · ${h.db.split(' ')[0]}`}).catch(()=>{});
// track
$('#track').innerHTML=ST.map(([k,n])=>`<div class="st" data-k="${k}">${n}</div>`).join('');
const setStage=k=>{let hit=false;$$('.st').forEach(e=>{const me=e.dataset.k===k;e.classList.toggle('on',me);e.classList.toggle('done',!hit&&!me);if(me)hit=true})};
// options
const chips=$('#chips'),oi=$('#optin');
const renderChips=()=>{$$('.chip',chips).forEach(c=>c.remove());opts.forEach((o,i)=>{const c=document.createElement('span');c.className='chip';c.textContent=o;c.onclick=()=>{opts.splice(i,1);renderChips()};chips.insertBefore(c,oi)})};
oi.onkeydown=e=>{if((e.key==='Enter'||e.key===',')&&oi.value.trim()){e.preventDefault();if(opts.length<4){opts.push(oi.value.trim().slice(0,80));oi.value='';renderChips()}else toast('Maximum four options')}else if(e.key==='Backspace'&&!oi.value){opts.pop();renderChips()}};
$$('#mode button').forEach(b=>b.onclick=()=>{$$('#mode button').forEach(x=>x.classList.remove('on'));b.classList.add('on');mode=b.dataset.m});
$('#ex').onclick=()=>{$('#title').value='Should I leave my stable job for a startup abroad?';$('#desc').value='The salary is lower but growth is high. My parents worry, I have three months of savings, and the visa takes time.';opts=['Join the startup abroad','Stay in my current job','Freelance from home'];renderChips()};
const toast=m=>{const t=document.createElement('div');t.className='toast';t.textContent=m;document.body.appendChild(t);gsap.from(t,{opacity:0,y:-10});setTimeout(()=>t.remove(),2600)};
// helpers
const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const feed=$('#feed');
function card(kicker,title,body,cls='',color='#c9a45c'){const d=document.createElement('div');d.className='card '+cls;d.innerHTML=`<div class="k"><i style="background:${color}"></i>${kicker}</div>${title?`<h4>${title}</h4>`:''}${body||''}`;feed.appendChild(d);feed.parentElement.scrollTo({top:1e9,behavior:'smooth'});return d}
const bars=(rows,max=1,fmt=v=>v.toFixed(2))=>rows.map(([n,v])=>`<div class="bar"><span style="text-align:left">${esc(n)}</span><div><u data-w="${Math.max(0,Math.min(100,v/max*100))}"></u></div><span>${fmt(v)}</span></div>`).join('');
const grow=el=>requestAnimationFrame(()=>$$('u[data-w]',el).forEach(u=>u.style.width=u.dataset.w+'%'));
const cell=v=>typeof v==='object'&&v!==null?esc(JSON.stringify(v)).slice(0,120):esc(v);
const tbl=rows=>!rows?.length?'':`<table><tr>${Object.keys(rows[0]).map(k=>`<th>${esc(k.replace(/_/g,' '))}</th>`).join('')}</tr>${rows.map(r=>`<tr>${Object.values(r).map(v=>`<td>${cell(v)}</td>`).join('')}</tr>`).join('')}</table>`;
function typeIn(el,txt){let i=0;const t=()=>{i=Math.min(txt.length,i+3);el.textContent=txt.slice(0,i);if(i<txt.length)setTimeout(t,14)};t()}
// run
$('#go').onclick=async()=>{const title=$('#title').value.trim();if(!title||opts.length<2)return toast('Add a question and at least two options');
 feed.innerHTML='';ctx={};Stage.reset();setStage('classify');
 try{const dec=await api('/decisions',{method:'POST',body:{title,description:$('#desc').value,options:opts}});
  const cfg={mode,model:$('#model').value,seed:+$('#seed').value||7,ratings:$('#rate').value==='1',classifier:$('#clf').value,csp:$('#csp').value,adversarial:$('#adv').value,search:$('#srch').value,heuristic:$('#heur').value};
  const {debateId}=await api('/debates',{method:'POST',body:{decisionId:dec._id,config:cfg}});ctx.id=debateId;
  const es=new EventSource(`/api/debates/${debateId}/stream`);es.onmessage=ev=>{const e=JSON.parse(ev.data);handle(e);if(e.type==='done'||e.type==='error')es.close()}}catch(e){toast(e.message)}};
function handle({type:t,data:d}){
 if(t==='stage')setStage(d.name);
 else if(t==='classified'){ctx.cls=d;card('Classifier',`${d.category} <small style="color:var(--mute);font-size:13px">${(d.confidence*100).toFixed(0)}%</small>`,bars(Object.entries(d.probs)).replace(/<u/g,'<u'),'ins');grow(feed);if(!d.on_topic)toast('This looks unusual for a life decision')}
 else if(t==='scores'){ctx.scores=d;const body=d.options.map((o,i)=>`<div style="margin:8px 0 2px;font-family:var(--serif);font-size:16px;color:var(--brass2)">${esc(o)}</div>`+bars(d.criteria.map((c,j)=>[c,d.scores[i][j]]))).join('');card('Option scoring','Criterion scores',body,'ins');grow(feed)}
 else if(t==='message'){Stage.speak(d.idx);if(d.targetIdx!=null)Stage.arc(d.idx,d.targetIdx);const c=card(`Round ${d.roundNumber}`,`${esc(d.agentName)}`,'<p></p>'+`<div class="f">favours ${esc(d.favouredOption)}</div>`,'',COL[d.idx]);typeIn($('p',c),d.text)}
 else if(t==='assignment'){ctx.csp=d;card('Constraint solver','Who answers whom',`<p>${d.pairs.map(p=>`${esc(p[0])} → ${esc(p[1])}`).join('<br>')}</p>${tbl(d.compare.map(r=>({method:r.method,backtracks:r.backtracks,checks:r.checks,ms:r.ms,score:r.soft_score})))}`,'ins')}
 else if(t==='ratings'){card('Peer ratings','Average received',bars(Object.entries(d.avg),5,v=>v.toFixed(1)),'ins');grow(feed)}
 else if(t==='risk'){ctx.risk=d;card('Stress-test','Risk-adjusted value',tbl(d.options.map((o,i)=>({option:o,minimax:d.minimax.values[i],alphabeta:d.alphabeta.values[i],expectimax:d.expectimax.values[i],maximin:d.maximin.values[i]})))+`<p>Alpha-beta pruned ${d.alphabeta.pruned_pct}% of nodes (${d.alphabeta.nodes} vs ${d.minimax.nodes}).</p>`,'ins')}
 else if(t==='bayes'){ctx.bayes=d;card('Bayesian network','Probability of success',d.options.map((o,i)=>bars([[o,d.exact[i]]])).join('')+`<p>Exact vs 5,000-sample estimate: ${d.exact.map((x,i)=>`${x.toFixed(3)}/${d.sampled[i].toFixed(3)}`).join(' · ')}</p>`,'ins');grow(feed)}
 else if(t==='plan'){ctx.plan=d;card('Planner',`${d.chosen.toUpperCase()} · cost ${d.plan.cost}`,tbl(d.compare.map(r=>({algo:r.algo,heur:r.heuristic,expanded:r.expanded,cost:r.cost}))),'ins')}
 else if(t==='verdict'){ctx.verdict=d;Stage.verdictMode();setTimeout(()=>showVerdict(d),2400)}
 else if(t==='error')toast('Error: '+d.message)}
// verdict sheet
const sheet=$('#sheet'),sb=$('#sbody');
function open(html){sb.innerHTML=html;sheet.classList.add('open');sheet.scrollTo(0,0)}
$('#sx').onclick=()=>{sheet.classList.remove('open');$$('nav button').forEach(b=>b.classList.toggle('on',b.dataset.v==='chamber'))};
function showVerdict(v){const C=2*Math.PI*88,off=C*(1-v.confidence/100),opt=v.options||[];
 open(`<p class="eyebrow">The Verdict · ${esc(v.category||'')}</p><h2 class="big" id="vt">${esc(v.recommendation)}</h2>
 <div class="vgrid"><div class="ring"><svg width="200" height="200"><circle cx="100" cy="100" r="88" fill="none" stroke="rgba(239,232,218,.1)" stroke-width="2"/><circle id="rc" cx="100" cy="100" r="88" fill="none" stroke="#c9a45c" stroke-width="2.5" stroke-dasharray="${C}" stroke-dashoffset="${C}" stroke-linecap="round"/></svg><b id="cn">0</b><small>confidence</small></div>
 <div><p class="serif" style="font-size:25px;line-height:1.4">${esc(v.summary)}</p>${v.on_topic===false?`<p style="color:#b88a90;margin-top:10px">${esc(v.off_topic_note)}</p>`:''}
 <div class="row"><button class="btn" onclick="open('/api/debates/${ctx.id||''}/export')"><span>Export JSON</span></button><small style="color:var(--mute)">Saved via ${esc(v.txn||'database')}</small></div></div></div>
 <div class="cols"><div><h3>Supported arguments</h3>${(v.supported||[]).map(s=>`<div class="pick"><b>${esc(s.agent)}</b><br>${esc(s.reason)}</div>`).join('')}<h3 style="margin-top:28px">Discounted</h3>${(v.discounted||[]).map(s=>`<div class="pick no"><b>${esc(s.agent)}</b><br>${esc(s.reason)}</div>`).join('')}</div>
 <div><h3>Probability of success</h3>${opt.map((o,i)=>bars([[o,v.posterior[i]]])).join('')}<h3 style="margin-top:28px">Risk-adjusted value</h3>${opt.map((o,i)=>bars([[o,v.riskValues[i]]])).join('')}</div>
 <div><h3>Next steps · ${esc(v.plan?.algo||'')}</h3>${(v.plan?.path||[]).map((s,i)=>`<div class="step"><i>${i+1}</i><span>${esc(s.step)}<br><small>${esc(s.mode)} · ${s.days} days</small></span><small>${s.cost}</small></div>`).join('')}</div></div>`);
 const vt=$('#vt');vt.innerHTML=[...vt.textContent].map(c=>c===' '?' ':`<span>${c}</span>`).join('');gsap.from('#vt span',{y:60,opacity:0,stagger:.02,duration:1,ease:'expo.out'});
 const n={v:0};gsap.to('#rc',{strokeDashoffset:off,duration:2.2,ease:'power3.out',delay:.4});gsap.to(n,{v:v.confidence,duration:2.2,delay:.4,ease:'power3.out',onUpdate:()=>$('#cn').textContent=Math.round(n.v)});grow(sheet)}
window.open_=open;
// navigation
$$('nav button').forEach(b=>b.onclick=()=>{$$('nav button').forEach(x=>x.classList.toggle('on',x===b));const v=b.dataset.v;if(v==='chamber')sheet.classList.remove('open');else views[v]()});
const views={
 async archive(){const l=await api('/debates');open(`<p class="eyebrow">Archive</p><h2 class="big">Past proceedings</h2>${l.length?l.map(d=>`<div class="hl" data-id="${d.id}"><div><h3>${esc(d.title)}</h3><small>${esc(d.category||'')} · ${esc(d.status)}</small></div><div style="text-align:right"><div class="serif" style="font-size:22px;color:var(--brass2)">${esc(d.recommendation||'—')}</div><small>${d.confidence??''}${d.confidence!=null?'% confidence':''}</small></div></div>`).join(''):'<p class="hint">Nothing here yet.</p>'}`);$$('.hl').forEach(h=>h.onclick=()=>replay(h.dataset.id))},
 async reports(){const names=['messages_per_agent','avg_rating_per_agent','confidence_per_category','top_supported_arguments'];const r=await Promise.all(names.map(n=>api('/reports/'+n).catch(()=>[])));open(`<p class="eyebrow">Reports · MongoDB aggregation</p><h2 class="big">The ledger</h2><div class="cols">${names.map((n,i)=>`<div><h3>${n.replace(/_/g,' ')}</h3>${tbl(r[i].map(x=>Object.fromEntries(Object.entries(x).map(([k,v])=>[k==='_id'?'group':k,typeof v==='number'?+v.toFixed(2):v]))))||'<p class="hint">No data yet</p>'}</div>`).join('')}</div>`)},
 lab(){open(`<p class="eyebrow">Laboratory</p><h2 class="big">Run the experiments</h2><div class="row" style="flex-wrap:wrap">${[['E1','Classifier: NB vs LR'],['E2','CSP solvers'],['E3','Minimax family'],['E4','Bayes: exact vs sampling'],['E5','Search & heuristics']].map(([k,n])=>`<button class="btn" data-e="${k}"><span>${k} · ${n}</span></button>`).join('')}</div><div id="out"></div>`);
  $$('[data-e]').forEach(b=>b.onclick=async()=>{$('#out').innerHTML='<p class="hint">Running…</p>';const r=await api('/experiments/'+b.dataset.e,{method:'POST'});$('#out').innerHTML=b.dataset.e==='E1'?tbl(r[0]):tbl(r)})}};
async function replay(id){sheet.classList.remove('open');feed.innerHTML='';ctx={id};Stage.reset();const r=await api(`/debates/${id}/replay`);$('#title').value=r.decision.title;$('#desc').value=r.decision.description;opts=[...r.decision.options];renderChips();
 const idx={};r.messages.forEach(m=>{if(m.roundNumber===1)idx[m._id]=NAMES.indexOf(m.agentName)});
 for(const m of r.messages){const i=NAMES.indexOf(m.agentName);const t=m.replyToMessageId?idx[m.replyToMessageId]:null;handle({type:'message',data:{...m,idx:i,targetIdx:t}});await new Promise(s=>setTimeout(s,420))}
 if(r.verdict){Stage.verdictMode();setTimeout(()=>showVerdict({...r.verdict,options:r.decision.options,category:r.decision.category}),2200)}}
