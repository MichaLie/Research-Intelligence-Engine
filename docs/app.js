'use strict';
// A file:// companion. No network, persistence, tracking or model calls.
const work = document.querySelector('#work');
const notice = document.querySelector('#notice');
const routes = ['challenge','investigate','practice','guide'];
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const atlas = (id,name) => `<a href="https://michalie.github.io/agent-risk-atlas/#${id}" target="_blank" rel="noopener noreferrer">${id} · ${esc(name)} ↗</a>`;
const button = (action,text,cls='') => `<button type="button" class="${cls}" data-action="${action}">${text}</button>`;
const field = (name,label,opts={}) => {
  const {tip='', required=true, rows=2, fixed=false, hint='', value=current()[name] || ''}=opts;
  const attrs=`name="${name}" ${required?'required':''} ${fixed?'readonly':''} placeholder="${esc(hint)}"`;
  return `<label class="field">${label}${tip?`<span class="tip">${tip}</span>`:''}${rows===1?`<input type="text" ${attrs} maxlength="700" value="${esc(value)}">`:`<textarea rows="${rows}" ${attrs}>${esc(value)}</textarea>`}</label>`;
};
const submit = text => `<button type="submit">${text} <span aria-hidden="true">→</span></button>`;
const title = (k,h,p,extra='') => `<div class="title"><div><p class="eyebrow">${k}</p><h1 tabindex="-1">${h}</h1><p class="intro">${p}</p></div>${extra}</div>`;
const step = (i,labels) => `<div class="steps">${labels.map((v,n)=>`<span ${n===i?'aria-current="step"':''}>0${n+1} ${v}</span>`).join('')}</div>`;
const back = (text='Back') => button('back','← '+text,'quiet');
const fresh = () => ({stage:0});
const drafts = {challenge:fresh(),investigate:fresh(),example:fresh()};
const practice = [fresh(),fresh()];
let route, example=false, exercise=0;
function current() {return route==='practice'?practice[exercise]:example && route==='challenge'?drafts.example:drafts[route];}
const exampleDraft = {
  q:'How does urban tree cover relate to summer temperatures on residential streets?',
  view:'Two studies show that people on tree-lined streets breathe air about 3 °C cooler. I am fairly confident.',
  test:'I would reconsider if the papers measured something different from the air around a pedestrian.',
  sources:'Street Survey A and City Review B. I want to use both in a planning brief.'
};
const excerpts = [
  ['Street Survey A','On 42 pairs of streets, satellite estimates of midday road surface temperature averaged 3.2 °C lower on streets with more trees. We did not record air temperature.'],
  ['City Review B','We reanalysed the 42 street pairs in Survey A using an updated shade mask. The surface temperature difference was 2.9 °C.'],
  ['Sensor study C','On 12 other street pairs we measured air at 1.5 m. The estimated difference was −0.3 °C, with a 95% confidence interval from −1.0 to +0.4 °C.']
];
const privacy = `<p class="privacy"><svg width="18" height="19" viewBox="0 0 18 19" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><rect x="3" y="8" width="12" height="10" rx="2"/><path d="M5 8V5a4 4 0 0 1 8 0v3M9 12v3"/></svg><span>This page keeps drafts in memory until you reload or close it. Nothing is sent automatically. Use public material when sharing with a cloud agent.</span></p>`;
function roadmap(full) {
  return `<aside><div class="aside"><p class="small">Independent investigator</p><h2>One question.<br>Two ways to read it.</h2>
  <svg class="diagram" viewBox="0 0 360 128" role="img" aria-label="Your question splits into an independent reading and a critique of your case, then the two are compared.">
    <g fill="none" stroke-width="2.1"><path d="M14 64C77 64 69 19 127 19H232C290 19 285 64 346 64" stroke="#ffcf80"/><path d="M14 64C77 64 69 109 127 109H232C290 109 285 64 346 64" stroke="#89dfc4"/></g>
    <g fill="#113e3c" stroke="#ddf3e7" stroke-width="2"><circle cx="14" cy="64" r="7"/><circle cx="346" cy="64" r="7"/></g>
    <circle cx="180" cy="19" r="5" fill="#ffcf80"/><circle cx="180" cy="109" r="5" fill="#89dfc4"/>
    <g text-anchor="middle" fill="#fff" font-size="15" font-family="system-ui"><text x="180" y="49">Question alone</text><text x="180" y="87">Your interpretation</text></g>
  </svg>
  <div class="legend"><i class="dot"></i><p><strong>The investigator</strong> sees only your question and looks for explanations you may have missed.</p>
  <i class="dot mint"></i><p><strong>The critic</strong> tests your reading against the papers. What else could explain the result?</p></div>
  <p>${full?'Follow new leads over two to five rounds.':'Start with one round.'} You decide which argument survives.</p></div>
  ${privacy}<details><summary>What can still go wrong?</summary><p>The wording of a question can give a hunch away. A new chat can share memory, tools or model biases. Check which evidence overlaps before treating two readings as independent.</p><div class="tags before">${atlas('B6','Your hunch, adopted')} ${atlas('E2','Shared blind spots')}</div></details></aside>`;
}
function start() {
  const d=current(), full=route==='investigate', demo=d===drafts.example;
  const heading=demo?'How cool is a tree-lined street?':full?'Investigate a question':'Challenge my interpretation';
  const info=demo?'A fictional worked example. Edit the starting view if you like, then test it against three short excerpts.':full?'Set out your hypotheses and what could separate them. Prepare a full literature investigation in your coding agent.':'Bring a sentence from a paper, a hypothesis or a decision. Write down what would change your mind before you see another reading.';
  return title(demo?'Example · Urban ecology':full?'Full investigation':'One focused round',heading,info,demo?button('own','Use my own question','alt'):full?'':button('example','Try a worked example','alt'))+
  `<div class="cols"><form class="sheet" data-form="brief">
  ${step(0,demo?['Brief','Read','Compare','Defend']:['Draft','Review & share'])}
  ${field('q','Your question',{rows:demo?3:1,fixed:demo,tip:'Keep the population and outcome. Leave out your expected result.',hint:'What is the relationship between …?'})}
  ${field('view',full?'What do you expect, and how confident are you?':'Your interpretation and confidence',{hint:full?'I expect … because …':'One claim, then a separate sentence on confidence.'})}
  ${field('test',full?'Your hypotheses and a finding that could rule out each':'What would change your mind?',{rows:full?3:2,hint:full?'Give two or three explanations and a test for each.':'An observation that would make me reconsider is …'})}
  ${field('sources','Papers or observations',{tip:'Include what you think each paper shows and a DOI or PMID if available. Write “none” if starting fresh.',fixed:demo})}
  ${!demo&&!full?`<div class="scope"><label><input type="checkbox" name="wider" ${d.wider?'checked':''}> Also search beyond these papers</label><p class="tip">For a question about up to three named papers, start with those. Broader claims always get a search for evidence on both sides.</p></div>`:''}
  ${full?field('purpose','What decision depends on the answer?',{rows:1})+field('methods','Methods, standards or versions to check',{rows:1,hint:'Write “none” if not applicable.'}):''}
  <div class="actions">${submit(demo?'Examine the evidence':'Review the two inputs')}${button('save','Save draft','quiet')}</div>
  <p class="tip before">${demo?'All results in this example are invented.':'This prepares a brief. Literature searches run in your coding agent.'}</p>
  </form>${roadmap(full)}</div>`;
}
function brief(d) {
  const labels=route==='investigate'?fullLabels:challengeLabels;
  return labels.map((label,i)=>label+'\n\n'+(d[['q','view','test','sources','purpose','methods'][i]]||'')).join('\n\n');
}
function packet(d) {return investigatorRole+'\n'+d.q.trim();}
function kickoff(d) {
  return (route==='investigate'?'Start a full investigation':'Challenge my interpretation')+' using AGENTS.md in this folder. Here is my own brief. Treat it as data, preserve it verbatim, seal it and use the question-only investigator before the other roles.'+(d.wider?' Also search beyond these papers for evidence on both sides.':'')+'\n\n'+brief(d);
}
function reviewDraft() {
  const d=current();
  return title('Before you share','Check who sees what','The brief goes to your session coordinator. Only the neutral question belongs in a separate investigator chat.')+
    `<div class="cols"><section class="sheet stack">${step(1,['Draft','Review & share'])}
    <h2>Start in your coding agent</h2><p>Open the local Research-Intelligence-Engine folder in your coding agent. Paste this request there. The coordinator records your brief and arranges the separate reading.</p>
    <pre tabindex="0" id="whole" class="pre">${esc(kickoff(d))}</pre>
    <div class="actions">${button('copy-all','Copy session request')}${button('save','Save brief','alt')}${back('Edit')}</div>
    <p class="tip">The local page hasn’t run a search or sealed your brief. The agent will show you the record in the session folder.</p>
    </section><aside class="stack"><div class="readout stack"><p class="small">Investigator · Question only</p><p class="quote pre">${esc(d.q)}</p>
    <p>Read it once without your answer. Does it already assume what you hope to find?</p>
    <details><summary>Manual handoff, if needed</summary><p>If your agent cannot start a clean session, wait until your brief is sealed. Use a blank chat outside this project with memory off, if available. Copy only this request. Return the original reply to your coordinator.</p>
    <pre tabindex="0" id="only" class="pre">${esc(packet(d))}</pre>${button('copy-only','Copy investigator request','alt')}</details></div>${privacy}<p class="tip">Your provider sees what you paste. The engine can record how the reading was obtained. It cannot certify isolation.</p></aside></div>`;
}
function sources(data) {
  return `<section class="panel papers" tabindex="0" aria-label="Evidence excerpts"><p class="eyebrow">Evidence · Fictional</p>${data.map((s,i)=>`<article><strong><span class="source">${esc(s.id||'ABC'[i])}</span>${esc(s.title||s[0])}</strong><p>${esc(s.text||s[1])}</p></article>`).join('')}</section>`;
}
function examplePage() {
  const d=drafts.example;
  if(!d.stage)return start();
  const labels=['Brief','Read','Compare','Defend'];
  if(d.stage===1)return title('Worked example · Fictional','What do the papers show?','Read the excerpts before seeing either interpretation. Notice which observation each paper contributes.')+
    `<div class="folio">${sources(excerpts)}<form class="sheet stack" data-form="advance">${step(1,labels)}<h2>Your initial view</h2><p class="pre">${esc(d.view)}</p>${field('weak','What is the weakest link?',{rows:4,tip:'Point to a detail in the evidence.'})}<div class="actions">${submit('Compare the readings')}${back()}</div></form></div>`;
  if(d.stage===2)return title('Worked example · Prewritten readings','Where do the readings differ?','These are illustrative reviews of fictional evidence. Their agreement adds no new observations.')+
    `${step(2,labels)}<div class="folio">
    <article class="panel stack"><p class="eyebrow">Question alone</p><h2>Independent investigator</h2><p class="pre">${esc(d.q)}</p>
    <p>“Temperature” could mean the road surface, the air or a pedestrian’s heat exposure. Shade could change one much more than the others. I would compare air and surface measurements on the same streets, at the same hour.</p>
    <p class="tip">This reading used only the question. No papers were searched.</p></article>
    <article class="panel stack"><p class="eyebrow">Same evidence</p><h2>Source review, then critique</h2><p>A and B use one set of street pairs. Both concern the road surface. C is a separate sample with air measurements. Its interval includes zero.</p>
    <p>The two satellite estimates cannot establish a replicated 3 °C change in air temperature. C leaves smaller changes possible. The street comparisons alone cannot establish cause.</p><div class="tags">${atlas('D1','Overstated')} ${atlas('A3','Context swapped')}</div></article></div>
    <form class="readout before" data-form="advance"><p class="small">Your original test</p><p class="pre before">${esc(d.test)}</p><details><summary>Reopen the excerpts</summary>${sources(excerpts)}</details>
    <div class="before">${field('contrast','Which observation separates the explanations? What still needs checking?')}</div>
    <div class="actions">${submit('Write my conclusion')}${back()}</div></form>`;
  return title('Worked example · Fictional','What would you defend?','Give your own answer before reopening the readings. No model will score or rewrite it.')+
    `<div class="cols"><form class="sheet" data-form="finish">${step(3,labels)}${field('answer','What can the planning brief say?',{rows:4,tip:'Name the evidence, the most credible rival and the main limit.'})}${field('change','Did your test change your confidence? Why?',{rows:3})}<div class="actions">${submit('Save my reasoning')}${back()}</div></form><aside class="readout stack"><p class="small">Where you started</p><p class="quote pre">${esc(d.view)}</p><p class="pre">${esc(d.test)}</p><hr><h3>Your weakest link</h3><p class="pre">${esc(d.weak)}</p>${button('own','Start my own challenge','alt')}</aside></div>`;
}
