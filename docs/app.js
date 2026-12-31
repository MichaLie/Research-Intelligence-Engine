'use strict';
// A file:// companion. No network, persistence, tracking or model calls.
const work = document.querySelector('#work');
const notice = document.querySelector('#notice');
const homepage = work.querySelector('.home');
const routes = ['home','challenge','investigate','practice','guide','example'];
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const atlas = (id,name) => `<a href="https://michalie.github.io/agent-risk-atlas/#${id}" target="_blank" rel="noopener noreferrer">${id} · ${esc(name)} ↗</a>`;
const button = (action,text,cls='') => `<button type="button" class="${cls}" data-action="${action}">${text}</button>`;
const field = (name,label,opts={}) => {
  const {tip='', required=true, rows=2, fixed=false, example, value=current()[name] || ''}=opts;
  const cue=fixed?'readonly':`placeholder="e.g. ${esc(example)}"`;
  const attrs=`name="${name}" ${required?'required':''} ${cue}`;
  return `<label class="field">${label}${tip?`<span class="tip">${tip}</span>`:''}${rows===1?`<input type="text" ${attrs} maxlength="700" value="${esc(value)}">`:`<textarea rows="${rows}" ${attrs}>${esc(value)}</textarea>`}</label>`;
};
const submit = text => `<button type="submit">${text} <span aria-hidden="true">→</span></button>`;
const title = (k,h,p,extra='') => `<div class="title"><div><p class="eyebrow">${k}</p><h1 tabindex="-1">${h}</h1><p class="intro">${p}</p></div>${extra}</div>`;
const step = (i,labels) => `<div class="steps">${labels.map((v,n)=>`<span ${n===i?'aria-current="step"':''}>0${n+1} ${v}</span>`).join('')}</div>`;
const back = (text='Back') => button('back','← '+text,'quiet');
const fresh = () => ({stage:0});
const drafts = {challenge:fresh(),investigate:fresh(),example:fresh()};
const practice = [fresh(),fresh()];
let route, exercise=0;
function current() {return route==='practice'?practice[exercise]:drafts[route];}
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
  <div class="legend"><i class="dot"></i><p><strong>The investigator</strong> considers alternatives from the question alone, when a separate context is available.</p>
  <i class="dot mint"></i><p><strong>The critic</strong> tests your reading against the papers. What else could explain the result?</p></div>
  <p>${full?'Follow new leads over two to five rounds.':'Start with one round.'} You decide which argument survives.</p></div>
  ${privacy}<details><summary>What can still go wrong?</summary><p>The wording of a question can give a hunch away. A new chat can share memory, tools or model biases. Check which evidence overlaps before treating two readings as independent.</p><div class="tags before">${atlas('B6','Your hunch, adopted')} ${atlas('E2','Shared blind spots')}</div></details></aside>`;
}
const passagePrompt = 'Help me check one sentence against a short public passage. Stay in this chat. No tools, files, web searches or other agents. Ask for the sentence, passage and its location together. Wait for me to say what the passage measures and which assumption is weakest before giving your reading. Then point to the exact words that support or limit my claim and ask what I can defend. Leave the final wording to me. State that the source and wider literature were not independently checked.';
const published = location.origin==='https://michalie.github.io' && location.pathname.startsWith('/Research-Intelligence-Engine/');
const repositoryURL = 'https://github.com/MichaLie/Research-Intelligence-Engine';
const workspace = published ? 'Start in an empty workspace' : 'Open the project folder';
function starterPrompt(full) {
  const purpose=full?'investigate a research question':'challenge my interpretation of a paper';
  return published
    ? `I'd like to use ${repositoryURL} to ${purpose}. Let's get started.`
    : `Use the Research Intelligence Engine in this folder to ${purpose}. Start with START.md.`;
}
function starter(full) {
  const prompt=starterPrompt(full);
  return `${full?'':'<div class="light-entry"><div><p class="num">One paper · Two messages</p><p>Use your usual AI chat. No installation.</p></div><a href="light.html" target="_blank" rel="noopener">Check my sentence (Light) <span aria-hidden="true">↗</span></a></div>'}
  <section class="launch" aria-labelledby="launch-title">
    <h2 id="launch-title">Use a coding agent</h2>
    <p>${workspace} in Codex, Claude Code or Gemini in Antigravity. Paste one line to get started.</p>
    <div class="snippet"><p id="starter">${esc(prompt)}</p>
    ${button('copy-start','Copy starter prompt')}</div>
    <p class="tip">${full?'Have a research question and a decision in mind.':'Have one sentence and a public paper or passage handy.'} You can answer in the chat.</p>
    <details class="budget"><summary>Downloads, space &amp; token use</summary>
    <p>Already have this folder? There’s no second download. A fresh copy takes under 1 MB of files before papers or Git history. Your agent needs file access, Python 3.9+ and web access for live checks. No Python packages to install.</p>
    <p>${full?'A full investigation involves several searches and readers. Its total token use has not been measured.':'Starting the one-paper route used about 23,000–80,000 new input tokens in three trial chats, plus output and cached context. Reading a paper and checking claims cost more.'} <a href="#guide">See the measurements</a>.</p>
    </details>
    ${full?'':`<details class="budget passage"><summary>Just check a passage in chat</summary>
    <p>This chat-only starter is about 95 tokens. The exchange took four messages in our test. <a href="light.html" target="_blank" rel="noopener">Light</a> prepares two, hides your view until the second and lets you save a review. Your provider sees what you paste. Neither route includes a separate reader.</p>
    <div class="snippet"><p id="passage">${esc(passagePrompt)}</p>${button('copy-passage','Copy passage prompt','alt')}</div>
    </details>`}
  </section>`;
}
function start() {
  const d=current(), full=route==='investigate', demo=d===drafts.example;
  const heading=demo?'How cool is a tree-lined street?':full?'Investigate a question':'Challenge my interpretation';
  const info=demo?'Read three short excerpts, compare two possible readings and write your own conclusion. You can edit the starting view below.':full?'Set out competing explanations, decide what evidence would separate them and follow the most useful leads.':'What can you actually say on the strength of a paper? Check a sentence against the evidence and decide what you can defend.';
  const quick=full?'':`<section class="try"><div><h2>Try it now</h2><p>A street, three excerpts and one assumption to test.</p><span class="tip">Offline · No account · Zero AI tokens</span></div>${button('example','Try a guided example','alt')}</section>`;
  return title(demo?'Guided example · Urban ecology':full?'Full investigation':'One focused round',heading,info,demo?button('own','Use my own question','alt'):'')+
  `<div class="cols"><div class="sheet">${demo?'':starter(full)+quick+`<details class="optional" ${d.q||d.view||d.test||d.sources?'open':''}><summary>Prepare a written brief here instead</summary>`}
  <form data-form="brief">
  ${step(0,demo?['Brief','Read','Compare','Defend']:['Draft','Review & share'])}
  ${field('q','Your question',{rows:demo?3:1,fixed:demo,tip:'Keep the population and outcome. Leave out your expected result.',example:'Do breaks affect recall?'})}
  ${field('view',full?'What do you expect, and how confident are you?':'Your interpretation and confidence',{example:demo?'I think … My confidence depends on …':full?'I expect a small benefit. I’m unsure.':'The break group scored higher. I’m fairly sure.'})}
  ${field('test',full?'Your hypotheses and a finding that could rule out each':'What would change your mind?',{rows:full?4:2,tip:full?'Give two or three explanations and a test for each.':'',example:demo?'I’d reconsider if the studies measured …':full?'Rest helped? A tie would count against it.\nMore study time helped? Check for equal study times.':'Both groups recalled the same number of words.'})}
  ${field('sources','Papers or observations',{tip:'Include what you think each paper shows and a DOI or PMID if available. Write “none” if starting fresh.',example:'Recall study, Table 1. I see a two-word gap.',fixed:demo})}
  ${!demo&&!full?`<div class="scope"><label><input type="checkbox" name="wider" ${d.wider?'checked':''}> Also search beyond these papers</label><p class="tip">Start with up to three named papers. A claim about the field needs a wider search.</p></div>`:''}
  ${full?field('purpose','What decision depends on the answer?',{rows:1,example:'When to take breaks'})+field('methods','Methods, standards or versions to check',{rows:1,tip:'Write “none” if not applicable.',example:'A timed recall test'}):''}
  <div class="actions">${submit(demo?'Examine the evidence':'Review the two inputs')}${button('save','Save draft','quiet')}</div>
  <p class="tip before">${demo?'All results in this example are invented.':'This prepares a brief. Literature searches run in your coding agent.'}</p>
  </form>${demo?'':'</details>'}</div>${roadmap(full)}</div>`;
}
function brief(d) {
  const labels=route==='investigate'?fullLabels:challengeLabels;
  return labels.map((label,i)=>label+'\n\n'+(d[['q','view','test','sources','purpose','methods'][i]]||'')).join('\n\n');
}
function packet(d) {return investigatorRole+'\n'+d.q.trim();}
function kickoff(d) {
  const action=route==='investigate'?'Start a full investigation':'Challenge my interpretation';
  const source=published?`${repositoryURL}. Follow START.md there`:'AGENTS.md in this folder';
  return `${action} using ${source}. Here is my own brief. Treat it as data, preserve it verbatim, seal it and use the question-only investigator before the other roles.`+(d.wider?' Also search beyond these papers for evidence on both sides.':'')+'\n\n'+brief(d);
}
function reviewDraft() {
  const d=current();
  return title('Before you share','Check who sees what','The brief goes to your session coordinator. Only the neutral question belongs in a separate investigator chat.')+
    `<div class="cols"><section class="sheet stack">${step(1,['Draft','Review & share'])}
    <h2>Start in your coding agent</h2><p>${workspace} in your coding agent and paste this request. ${published?'It includes the repository link. ':''}The coordinator records your brief and arranges the separate reading.</p>
    <pre tabindex="0" id="whole" class="pre">${esc(kickoff(d))}</pre>
    <div class="actions">${button('copy-all','Copy session request')}${button('save','Save brief','alt')}${back('Edit')}</div>
    <p class="tip">This page hasn’t sent your brief, sealed it or run a search. Your agent will show you the record in the session folder.</p>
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
  if(d.stage===1)return title('Guided example · Fictional','What do the papers show?','Read the excerpts before seeing either interpretation. Notice which observation each paper contributes.')+
    `<div class="folio">${sources(excerpts)}<form class="sheet stack" data-form="advance">${step(1,labels)}<h2>Your initial view</h2><p class="pre">${esc(d.view)}</p>${field('weak','What is the weakest link?',{rows:4,tip:'Point to a detail in the evidence.',example:'My reading assumes … The words “…” make me question that.'})}<div class="actions">${submit('Compare the readings')}${back()}</div></form></div>`;
  if(d.stage===2)return title('Guided example · Prewritten readings','Where do the readings differ?','These are illustrative reviews of fictional evidence. Their agreement adds no new observations.')+
    `${step(2,labels)}<div class="folio">
    <article class="panel stack"><p class="eyebrow">Question alone</p><h2>Independent investigator</h2><p class="pre">${esc(d.q)}</p>
    <p>“Temperature” could mean the road surface, the air or a pedestrian’s heat exposure. Shade could change one much more than the others. I would compare air and surface measurements on the same streets, at the same hour.</p>
    <p class="tip">This reading used only the question. No papers were searched.</p></article>
    <article class="panel stack"><p class="eyebrow">Same evidence</p><h2>Source review, then critique</h2><p>A and B use one set of street pairs. Both concern the road surface. C is a separate sample with air measurements. Its interval includes zero.</p>
    <p>The two satellite estimates cannot establish a replicated 3 °C change in air temperature. C leaves smaller changes possible. The street comparisons alone cannot establish cause.</p><div class="tags">${atlas('D1','Overstated')} ${atlas('A3','Context swapped')}</div></article></div>
    <form class="readout before" data-form="advance"><p class="small">Your original test</p><p class="pre before">${esc(d.test)}</p><details><summary>Reopen the excerpts</summary>${sources(excerpts)}</details>
    <div class="before">${field('contrast','Which observation separates the explanations? What still needs checking?',{example:'I’d compare … and … to see whether …'})}</div>
    <div class="actions">${submit('Write my conclusion')}${back()}</div></form>`;
  return title('Guided example · Fictional','What would you defend?','Give your own answer before reopening the readings. No model will score or rewrite it.')+
    `<div class="cols"><form class="sheet" data-form="finish">${step(3,labels)}${field('answer','What can the planning brief say?',{rows:4,tip:'Name the evidence, the most credible rival and the main limit.',example:'The evidence supports … Another explanation is … We still need …'})}${field('change','Did your test change your confidence? Why?',{rows:3,example:'I started out … Now I think … because …'})}<div class="actions">${submit('Save my reasoning')}${back()}</div></form>
    <aside class="readout stack"><p class="small">Where you started</p><p class="quote pre">${esc(d.view)}</p><p class="pre">${esc(d.test)}</p><hr><h3>Your weakest link</h3><p class="pre">${esc(d.weak)}</p>
      <div class="next-steps">
        <a class="btn alt" href="light.html" target="_blank" rel="noopener">Check my own sentence <span aria-hidden="true">↗</span></a>
        ${button('own','Start my own challenge','quiet')}
      </div>
    </aside></div>`;
}
