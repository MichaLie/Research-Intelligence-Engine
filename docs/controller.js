'use strict';
const names = {supported:'Supported',overstated:'Overstated',uncertain:'Uncertain'};
const riskNames = {A3:'Context swapped',B4:'Analysed anyway',B5:'Wrong replicate unit',C8:'Answer from memory',D1:'Overstated',D3:'Report outruns evidence',F6:'Stubbornness'};
function drill() {
  const d=current(), c=cases[exercise];
  const head=title('Practice · Fictional case '+(exercise+1)+' of 2',esc(c.title),esc(c.question),button('switch',exercise?'First case':'Try the second case','alt'));
  const report=`<section class="sheet stack"><p class="eyebrow">The agent’s report</p><p class="quote">${esc(c.report)}</p></section>`;
  if(!d.stage)return head+`<div class="cols">${report}<form data-form="advance" class="readout stack"><h2>First impression</h2><p>Read the report once. You’ll get the source excerpts next.</p>${field('first','How convincing is this? Why?',{rows:3,example:'The part that most influenced me was … because …'})}${submit('Check the claims')}<p class="tip">Offline exercise. The names, reports and numbers are invented. The answer key stays hidden until you give each claim a reason.</p></form></div>`;
  if(d.stage===1)return head+`<div class="panel"><div class="line"><h2>Judge the wording</h2><span class="num">5 claims</span></div>
    <p class="before"><strong>Supported</strong> means the excerpts carry the claim. <strong>Overstated</strong> means a detail shows the wording goes too far. <strong>Uncertain</strong> means a deciding observation or comparison is missing. Judge each claim using only these excerpts.</p><details><summary>Read the report again</summary><p>${esc(c.report)}</p></details></div>
    <div class="folio before">${sources(c.sources)}<form class="questions" data-form="advance">
    ${c.claims.map((v,i)=>`<div class="question"><fieldset><legend><span class="num">Claim 0${i+1}</span>${esc(v.text)}</legend>
    <div class="choices">${Object.entries(names).map(([k,n])=>`<label class="radio"><input type="radio" name="choice${i}" value="${k}" required ${d['choice'+i]===k?'checked':''}>${n}</label>`).join('')}</div>
    ${field('reason'+i,'Your reason',{example:'Excerpt … says “…” so I think …'})}</fieldset></div>`).join('')}
    <div class="actions">${submit('Reveal the key')}${back('Report')}</div></form></div>`;
  const missed=c.claims.filter((v,i)=>v.answer==='supported'&&d['choice'+i]!=='supported').length;
  const accepted=c.claims.filter((v,i)=>v.answer!=='supported'&&d['choice'+i]==='supported').length;
  return head+`<div class="readout stack"><h2>What did you keep?</h2><p>You accepted <b>${accepted}</b> claims the key marked uncertain or overstated. You set aside <b>${missed}</b> claims the key supports. Compare the reasons, especially where your label differs.</p><p class="pre"><b>Your first impression</b> · ${esc(d.first)}</p></div>
    <div class="folio before">${sources(c.sources)}<div class="questions">${c.claims.map((v,i)=>`<article class="panel stack">
    <p class="num">Claim 0${i+1}</p><h3>${esc(v.text)}</h3><p class="pre"><strong>Your answer · ${names[d['choice'+i]]}</strong><br>${esc(d['reason'+i])}</p>
    <p><span class="label ${v.answer===d['choice'+i]?'':'amber'}">Key · ${names[v.answer]}</span></p><p>${esc(v.why)}</p>
    <div class="tags">${v.atlas.map(id=>atlas(id,riskNames[id])).join('')}</div></article>`).join('')}</div></div>
    <form class="sheet before stack" data-form="defend"><p class="eyebrow">Defend your reasoning</p><h2>${esc(c.defend)}</h2>
    ${field('answer','Your answer',{rows:3,fixed:d.stage===3,example:exercise?'I’d place … and count … because …':'I’d tell the grower … because excerpt … shows …'})}
    ${d.stage===2?submit('Compare my reasoning'):`<div class="readout"><p>${esc(c.debrief)}</p></div><div class="actions">${button('save','Save my answers')}${button('switch',exercise?'First case':'Second case','alt')}</div>`}</form>`;
}
function guide() {
  return title('Research Intelligence Engine','How it works','Keep the thinking with the researcher. Check the evidence behind every interpretation.')+`<div class="guide prose">
    <h2>Start with your own words</h2><p><a href="#challenge">Challenge</a> tests one interpretation in one focused round, with more if needed. <a href="#investigate">Investigate</a> expands a research question over two to five rounds. <a href="#practice">Practise</a> runs entirely here. Try the second fictional case on a different day.</p>
    <h2>Start with one line</h2><p>${workspace} in a coding agent. Paste the starter prompt or a prepared brief. ${published?'Both include the GitHub link. ':''}The agent can handle setup with file access, Python 3.9+ and internet access for paper checks. It may ask for permission. The engine has no separate account, model download or Python packages.</p>
    <h2>One paper on a smaller budget</h2>
    <p><a href="light.html" target="_blank" rel="noopener">Check my sentence (Light) <span aria-hidden="true">↗</span></a> opens a worksheet in your browser. Paste up to four excerpts from one paper or use a DOI to look for an open copy and choose passages. Write your own assessment first. Copy the first message into a new chat and the second into the same chat. You can save the review locally. For a class, you can share the <a href="RIE-Light.html" download>single HTML file</a>. It works offline with pasted passages.</p>
    <p>In a four-client test on the same passages, a two-message check used 47–50% fewer processed tokens than the older four-message chat exchange. The two messages themselves were longer. Both routes use the same reader throughout. Use Challenge for a separate context and wider evidence checks.</p>
    <table><thead><tr><th scope="col">Client · model</th><th scope="col">Four messages</th><th scope="col">Light</th></tr></thead>
    <tbody><tr><th scope="row">Codex · Sol 6.2</th><td>64,351</td><td>33,099</td></tr>
    <tr><th scope="row">Claude Code · Sonnet 5.6</th><td>367,085</td><td>184,704</td></tr>
    <tr><th scope="row">Antigravity · Helium</th><td>123,766</td><td>65,665</td></tr>
    <tr><th scope="row">OpenCode · e-infra GLM</th><td>71,559</td><td>36,843</td></tr></tbody></table>
    <p>Each total includes new input, repeated cache reads and output for one article. New input rose in the Sol run. One test per setup, with scripted answers and no repository launch in the measured chat. See LIGHT.md for the evidence and limitations. The older chat-only request is still under Challenge. To use no AI, try the worked example or Practise.</p>
    <h2>What does a saved Challenge use?</h2>
    <p>The local project takes under 1 MB of extracted files, before Git history, paper files or client logs. One test paper added about 50 KB of text. Longer investigations can use much more.</p>
    <p>In a local pilot, we gave three agents the same one-line request and a link to the same build. Each saved a dashboard and asked for the sentence and source in its first reply. These are the recorded tokens up to that question, rounded.</p>
    <table><thead><tr><th scope="col">Client</th><th scope="col">New input</th><th scope="col">Cache reads</th><th scope="col">Output</th></tr></thead>
    <tbody><tr><th scope="row">Codex</th><td>23,100</td><td>189,300</td><td>600</td></tr>
    <tr><th scope="row">Claude Code</th><td>72,200</td><td>653,100</td><td>2,600</td></tr>
    <tr><th scope="row">Gemini</th><td>79,400</td><td>547,700</td><td>16,800</td></tr></tbody></table>
    <p>New input includes context each client brought to the session. Cache reads count reused context every time a model sees it. Output can include reasoning. This was one run per client with personal defaults and no manual downloads. These figures cannot predict your price or remaining allowance.</p>
    <h2>Through the final handoff</h2>
    <p>We continued each session with one paper, a judgement and a defence. The totals below include startup, additional readers and checks. Time excludes the gaps between chat turns.</p>
    <table><thead><tr><th scope="col">Client</th><th scope="col">New input</th><th scope="col">Cache reads</th><th scope="col">Output</th></tr></thead>
    <tbody><tr><th scope="row">Codex</th><td>158k</td><td>4.25m</td><td>18k</td></tr>
    <tr><th scope="row">Claude Code</th><td>310k</td><td>5.28m</td><td>32k</td></tr>
    <tr><th scope="row">Gemini</th><td>521k</td><td>7.31m</td><td>174k</td></tr></tbody></table>
    <p>The sessions took about 7, 6 and 23 minutes respectively. Here “k” means thousand and “m” means million tokens. Codex reported a fresh investigator, Claude skipped a reading when its worker inherited the claim, and Gemini marked its context as shared. See <code>FIRST-RUN.md</code> in the project for the pilot and counting method.</p>
    <p>The coordinator seals your brief and prepares a question-only request. A separate reader can also check up to three named papers without seeing your view. Broader questions get searches for evidence on both sides. If a separate worker is unavailable, you can copy the investigator request into a clean chat. The coordinator records any shared context or skipped step. The investigator’s suggestions are leads to check. You write the conclusion.</p>
    <h2>Read the record</h2><p>Open the session’s <code>dashboard.html</code> and refresh after each step. The handoff lists checks, missing evidence and claims for a second reader. A matching quote does not establish a causal claim. A fresh chat may still inherit memory. An extra model can still read the same papers.</p>
    <h2>What leaves your computer?</h2><p>This page runs locally with no analytics, remote fonts or automatic uploads. Saved files contain your text. Copying sends text to the system clipboard. Only paste public material you have permission to share. Your AI provider receives what you paste. Light sends a DOI to Europe PMC and an article ID to PubMed Central or Europe PMC only when you request a lookup. Live agent sessions also send what the agent reads to your provider. Searches and identifier checks use PubMed, PubMed Central, Europe PMC, OpenAlex, Crossref, DataCite and doi.org. Following an external link opens that site.</p>
    <p>Keep this page open while drafting. Reloading clears in-page work. Save anything you want to keep. Live sessions and their search logs stay in <code>RIE-work/sessions/</code>. Go back to the same workspace and say “Resume my session” to continue.</p>
    <h2>What has been tested?</h2><p>The trial used a public paper and simulated researcher answers. It measured agent behaviour. Learning effects and typical completion times for people are unknown. The <a href="version-2.html#tested">previous simulation results</a> apply to earlier versions.</p><p>Built by Michaela Liegertová with Claude, Gemini and OpenAI Codex. Text under CC BY 4.0, code under MIT.</p>
  </div>`;
}
function render(focus=true) {
  clearTimeout(timer);notice.textContent='';
  route=location.hash.slice(1);
  if(!routes.includes(route)) route='home';
  document.querySelectorAll('header a').forEach(a=>{
    if(a.hash==='#'+route)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');
  });
  if(route==='home'){
    work.replaceChildren(homepage);
    homepage.querySelector('#starter').textContent=starterPrompt(false);
    homepage.querySelector('.direct').hidden=false;
  } else if(route==='download'){
    work.innerHTML=title('Light','Keep a copy of the worksheet','Open RIE-Light.html in your browser. The worksheet works offline with pasted excerpts.')+
      `<div class="actions"><a class="btn" href="RIE-Light.html" download>Download RIE-Light.html</a>
      <a href="light.html">Open Light online</a></div>
      <p class="tip before">If the download didn’t start, use the button above. You can share the blank file with a class.</p>`;
  } else if(route==='example'){
    if(!drafts.example.q)Object.assign(drafts.example,exampleDraft);
    work.innerHTML=examplePage();
  } else {
    work.innerHTML=route==='guide'?guide():route==='practice'?drill():current().stage?reviewDraft():start();
  }
  fitFields(work);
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
  const confirmations={starter:'Copied. Paste into your coding agent.',passage:'Copied. Paste into an ordinary chat.',only:'Copied the question-only request.',whole:'Copied the complete request for your session coordinator.'};
  try {await navigator.clipboard.writeText(area.textContent);message(confirmations[id]);}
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
    text=d===drafts.example?'# Guided example · Fictional material\n\n'+brief(d):kickoff(d);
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
    case 'example': location.hash='example';return;
    case 'own': location.hash='challenge';return;
    case 'back': current().stage=Math.max(current().stage-1,0);break;
    case 'switch': exercise=1-exercise;break;
    case 'save':save();return;
    case 'copy-start':copy('starter');return;
    case 'copy-passage':copy('passage');return;
    case 'copy-all':copy('whole');return;
    case 'copy-only':copy('only');return;
  }
  render();
});
document.querySelector('.skip').addEventListener('click',e=>{e.preventDefault();work.focus();work.scrollIntoView();});
window.addEventListener('hashchange',()=>render());
render(false);
// Only the explicit download link in the guides requests a file on arrival.
if(route==='download')work.querySelector('a[download]').click();
