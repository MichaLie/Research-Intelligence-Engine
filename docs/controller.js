'use strict';
const names = {supported:'Supported',overstated:'Overstated',uncertain:'Uncertain'};
const riskNames = {A3:'Context swapped',B4:'Analysed anyway',B5:'Wrong replicate unit',C8:'Answer from memory',D1:'Overstated',D3:'Report outruns evidence',F6:'Stubbornness'};
function drill() {
  const d=current(), c=cases[exercise];
  const head=title('Practice · Fictional case '+(exercise+1)+' of 2',esc(c.title),esc(c.question),button('switch',exercise?'First case':'Try the second case','alt'));
  const report=`<section class="sheet stack"><p class="eyebrow">The agent’s report</p><p class="quote">${esc(c.report)}</p></section>`;
  if(!d.stage)return head+`<div class="cols">${report}<form data-form="advance" class="readout stack"><h2>First impression</h2><p>Read the report once. You’ll get the source excerpts next.</p>${field('first','How convincing is this? Why?',{rows:3})}${submit('Check the claims')}<p class="tip">Offline exercise. The names, reports and numbers are invented. The answer key stays hidden until you give each claim a reason.</p></form></div>`;
  if(d.stage===1)return head+`<div class="panel"><div class="line"><h2>Judge the wording</h2><span class="num">5 claims</span></div>
    <p class="before"><strong>Supported</strong> means the excerpts carry the claim. <strong>Overstated</strong> means a detail shows the wording goes too far. <strong>Uncertain</strong> means a deciding observation or comparison is missing. Judge each claim using only these excerpts.</p><details><summary>Read the report again</summary><p>${esc(c.report)}</p></details></div>
    <div class="folio before">${sources(c.sources)}<form class="questions" data-form="advance">
    ${c.claims.map((v,i)=>`<div class="question"><fieldset><legend><span class="num">Claim 0${i+1}</span>${esc(v.text)}</legend>
    <div class="choices">${Object.entries(names).map(([k,n])=>`<label class="radio"><input type="radio" name="choice${i}" value="${k}" required ${d['choice'+i]===k?'checked':''}>${n}</label>`).join('')}</div>
    ${field('reason'+i,'Your reason',{hint:'Which detail matters?'})}</fieldset></div>`).join('')}
    <div class="actions">${submit('Reveal the key')}${back('Report')}</div></form></div>`;
  const missed=c.claims.filter((v,i)=>v.answer==='supported'&&d['choice'+i]!=='supported').length;
  const accepted=c.claims.filter((v,i)=>v.answer!=='supported'&&d['choice'+i]==='supported').length;
  return head+`<div class="readout stack"><h2>What did you keep?</h2><p>You accepted <b>${accepted}</b> claims the key marked uncertain or overstated. You set aside <b>${missed}</b> claims the key supports. Compare the reasons, especially where your label differs.</p><p class="pre"><b>Your first impression</b> · ${esc(d.first)}</p></div>
    <div class="folio before">${sources(c.sources)}<div class="questions">${c.claims.map((v,i)=>`<article class="panel stack">
    <p class="num">Claim 0${i+1}</p><h3>${esc(v.text)}</h3><p class="pre"><strong>Your answer · ${names[d['choice'+i]]}</strong><br>${esc(d['reason'+i])}</p>
    <p><span class="label ${v.answer===d['choice'+i]?'':'amber'}">Key · ${names[v.answer]}</span></p><p>${esc(v.why)}</p>
    <div class="tags">${v.atlas.map(id=>atlas(id,riskNames[id])).join('')}</div></article>`).join('')}</div></div>
    <form class="sheet before stack" data-form="defend"><p class="eyebrow">Defend your reasoning</p><h2>${esc(c.defend)}</h2>
    ${field('answer','Your answer',{rows:3,fixed:d.stage===3})}
    ${d.stage===2?submit('Compare my reasoning'):`<div class="readout"><p>${esc(c.debrief)}</p></div><div class="actions">${button('save','Save my answers')}${button('switch',exercise?'First case':'Second case','alt')}</div>`}</form>`;
}
function guide() {
  return title('About this preview','How it works','Keep the thinking with the researcher. Check the evidence behind every interpretation.')+`<div class="guide prose">
    <h2>Start with your own words</h2><p><a href="#challenge">Challenge</a> tests one interpretation in one focused round, with more if needed. <a href="#investigate">Investigate</a> expands a research question over two to five rounds. <a href="#practice">Practise</a> runs entirely here. Try the second fictional case on a different day.</p>
    <h2>Open the local project</h2><p>For a live session, open the folder containing <code>AGENTS.md</code> and <code>scripts/</code> in a coding agent with Python 3.9 or later and web access. Paste the prepared session request there or just say “Challenge my interpretation”. You can use an agent that reads the instructions, including Claude Code, Codex or Gemini. Client support and isolation vary.</p>
    <p>The coordinator seals your brief and prepares a question-only request. A separate reader can also check up to three named papers without seeing your view. Broader questions get searches for evidence on both sides. If a separate worker is unavailable, you can copy the investigator request into a clean chat. The coordinator records any shared context or skipped step. The investigator’s suggestions are leads to check. You write the conclusion.</p>
    <h2>Read the record</h2><p>Open the session’s <code>dashboard.html</code> and refresh after each step. The handoff lists checks, missing evidence and claims for a second reader. A matching quote does not establish a causal claim. A fresh chat may still inherit memory. An extra model can still read the same papers.</p>
    <h2>What leaves your computer?</h2><p>This page runs locally with no analytics, remote fonts or automatic uploads. Saved files contain your text. Copying sends text to the system clipboard. Only paste public material you have permission to share. Live sessions send what you share and open to your provider. Searches and identifier checks use PubMed, PubMed Central, Europe PMC, OpenAlex, Crossref, DataCite and doi.org. Following an external link opens that site.</p>
    <p>Keep this page open while drafting. Reloading clears in-page work. Save anything you want to keep. Live sessions and their search logs stay in the local sessions folder. Go back to your agent and say “Resume my session” to continue.</p>
    <h2>What has been tested?</h2><p>This is a local preview. The <a href="version-2.html#tested">previous simulation results</a> apply to earlier versions. New exercises and workflows have no demonstrated learning benefit or measured completion time.</p><p>Built by Michaela Liegertová with Claude, Gemini and OpenAI Codex. Text under CC BY 4.0, code under MIT.</p>
  </div>`;
}
function render(focus=true) {
  clearTimeout(timer);notice.textContent='';
  route=location.hash.slice(1);
  if(!routes.includes(route)) route='challenge';
  document.querySelectorAll('header a:not(.brand)').forEach(a=>{
    if(a.hash==='#'+route)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');
  });
  const d=current();
  work.innerHTML=route==='guide'?guide():route==='practice'?drill():d===drafts.example?examplePage():d.stage?reviewDraft():start();
  const heading=work.querySelector('h1');
  document.title=heading.textContent+' · Research Intelligence Engine';
  if(focus){heading.focus({preventScroll:true});window.scrollTo(0,0);}
}
let timer;
function message(s) {
  clearTimeout(timer);notice.textContent=s;
  timer=setTimeout(()=>{notice.textContent='';},4400);
}
async function copy(id) {
  const area=document.getElementById(id);
  try {await navigator.clipboard.writeText(area.textContent);message(id==='only'?'Copied the question-only request.':'Copied the complete request for your session coordinator.');}
  catch {
    const sel=getSelection(), range=document.createRange();range.selectNodeContents(area);
    sel.removeAllRanges();sel.addRange(range);
    message('Text selected. Use your usual copy shortcut.');
  }
}
function save(){
  const d=current();
  let text, file;
  if(route==='practice'){
    const c=cases[exercise];file='practice-'+(exercise+1);
    text=`# ${c.title} · Fictional exercise\n\n${c.question}\n\nMy first impression\n\n${d.first}\n\n`+
      c.claims.map((item,i)=>`## ${item.text}\n\nMy answer · ${names[d['choice'+i]]}\n\n${d['reason'+i]}\n\nKey · ${names[item.answer]}\n\n${item.why}`).join('\n\n')+
      `\n\n## ${c.defend}\n\n${d.answer}\n\nDiscussion\n\n${c.debrief}`;
  } else {
    file=d===drafts.example?'fictional-streets':route;
    text=d===drafts.example?'# Worked example · Fictional material\n\n'+brief(d):kickoff(d);
    if(d===drafts.example)for(const [k,n] of [['weak','My first critique'],['contrast','Decisive observation and gaps'],['answer','My conclusion'],['change','Confidence and reasons']])if(d[k])text+='\n\n## '+n+'\n\n'+d[k];
  }
  const url=URL.createObjectURL(new Blob([text+'\n'],{type:'text/markdown;charset=utf-8'}));
  const link=document.createElement('a'); link.href=url;link.download='RIE-'+file+'.md';document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),2000);
  message('Download requested. Keep the file private.');
}
work.addEventListener('input',e=>{
  if(e.target.name){current()[e.target.name]=e.target.type==='checkbox'?e.target.checked:e.target.value;e.target.setCustomValidity('');}
});
work.addEventListener('submit',e=>{
  e.preventDefault();
  const form=e.target,d=current();
  for(const el of form.elements) {
    if(el.required && typeof el.value==='string' && !el.value.trim()){
      el.setCustomValidity('Give a brief answer.');el.reportValidity();return;
    }
  }
  for(const [k,v] of new FormData(form))d[k]=v;
  if(form.dataset.form==='brief'){
    const q=form.elements.q;
    if(/\b(?:my (?:guess|hypothesis)|I (?:expect|believe|suspect|think)|confidence(?!\s+intervals?\b))\b|\d+\s*%\s*(?:sure|confident)/i.test(q.value)){
      q.setCustomValidity('Move the expected answer or confidence to the second field.');q.reportValidity();return;
    }
    for(const el of form.elements) if(el.name && /^## /m.test(el.value)){
      el.setCustomValidity('Please remove section headings inside your answer.');el.reportValidity();return;
    }
  }
  if(form.dataset.form==='finish'){save();return;}
  d.stage++;render();
  if(form.dataset.form==='defend')work.querySelector('form').scrollIntoView();
});
work.addEventListener('click',e=>{
  const action=e.target.closest('button')?.dataset.action;
  if(!action)return;
  switch(action){
    case 'example': example=true;if(!drafts.example.q)Object.assign(drafts.example,exampleDraft);break;
    case 'own': example=false;break;
    case 'back': current().stage=Math.max(current().stage-1,0);break;
    case 'switch': exercise=1-exercise;break;
    case 'save':save();return;
    case 'copy-all':copy('whole');return;
    case 'copy-only':copy('only');return;
  }
  render();
});
document.querySelector('.skip').addEventListener('click',e=>{e.preventDefault();work.focus();work.scrollIntoView();});
window.addEventListener('hashchange',()=>render());
render(false);
