/* One local, in-memory check. Only an explicit DOI lookup makes network requests. */
'use strict';
(() => {
  const $=s=>document.querySelector(s),work=$('#work');
  const esc=x=>String(x??'').replace(/[<>"'&]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const empty=()=>({at:'',text:''}), emptyCounts=()=>Array(6).fill(''), blank=()=>({stage:0,counts:emptyCounts(),claim:'',confidence:'',test:'',source:'',doi:'',excerpts:[empty()],judgement:'',firstReply:'',defence:'',update:'',reply:'',reconsider:'',decision:'',demo:false,started:'',judged:''});
  const confidence=['Unsure.','Fairly confident.','Very confident.'],reasons=['','Yes','No','Unclear'];
  let d=blank(),paper=null,request=null,flash,selection=[],loaded=false;
  const time=()=>new Date().toISOString();
  const btn=(key,text,cls='alt')=>`<button type="button" class="${cls}" data-action="${key}">${text}</button>`;
  const field=(name,label,opts={})=>{
    const {hint='',example,rows=2,limit=800,optional=false,value=d[name],frozen=false}=opts;
    const cue=frozen?'readonly':`placeholder="e.g. ${esc(example)}"`;
    const attr=`name="${name}" maxlength="${limit}" ${cue} ${optional?'':'required'}`;
    return `<label class="field">${label}${hint?`<span class="tip">${hint}</span>`:''}${rows===0?`<input type="text" ${attr} value="${esc(value)}">`:`<textarea rows="${rows}" ${attr}>${esc(value)}</textarea>`}</label>`;
  };
  const nav=(next,prev)=>`<div class="actions"><button type="submit">${next} <span aria-hidden="true">→</span></button>${prev?btn('back','← '+prev,'quiet'):''}</div>`;
  const intro=(h,lead)=>`<div class="title"><div><p class="eyebrow">Light · One paper</p><h1 tabindex="-1">${h}</h1><p class="intro">${lead}</p></div>${d.stage===0?btn('sample','Try a sample'):''}</div>
    <div class="light-step" role="group" aria-label="Progress">${['Claim','Evidence','Compare','Decide'].map((t,i)=>`<span ${d.stage===i?'aria-current="step" class="active"':i<d.stage?'class="done"':''}><b>0${i+1}</b> ${t}</span>`).join('')}</div>
    ${d.demo?'<div class="sample-line"><span class="sample">Fictional practice case</span>'+btn('exit-sample','Use my own source','quiet')+'</div>':''}${loaded?'<p class="manual">Reopened local draft. Review all text before copying. Source matches must be checked again after reopening.</p>':''}`;
  const tell=text=>{clearTimeout(flash);$('#notice').textContent=text;flash=setTimeout(()=>{$('#notice').textContent='';},4400);};
  function start(){
    const lead=d.demo?'Start with the sample sentence or edit it. Three excerpts from a fictional study are ready for you to read.':'Bring one sentence and up to four short excerpts from a public paper. Light prepares two messages for you to paste into your usual AI chat.';
    return intro('What can you defend?',lead)+`
    <div class="cols"><form class="sheet intake" autocomplete="off">
      ${field('claim','What would you like to write?',{hint:'Write your sentence here first. The first message lets the AI read the evidence without it. The second shares your sentence and notes so the AI can challenge your reasoning.',example:d.demo?'By week eight, the devices on …':'Students who took a break recalled more words.',limit:650})}
      <fieldset><legend>How sure are you?</legend><div class="choices">${confidence.map(s=>`<label class="radio"><input type="radio" name="confidence" value="${s}" ${s===d.confidence?'checked':''} required>${s.slice(0,-1)}</label>`).join('')}</div></fieldset>
      ${field('test','What finding would change your mind?',{example:d.demo?'I’d reconsider if the report showed …':'Both groups recalled the same number of words.',limit:650})}
      ${nav(d.demo?'Read the sample excerpts':'Add excerpts')}
      <p class="caveat">This page sends nothing to your chat. Save a draft before reloading or leaving.</p>
    </form>
    <aside><div class="aside"><p class="small">Two messages · One chat</p><h2>Keep your first reading yours.</h2>
      <svg class="picture" viewBox="0 0 344 84" fill="none" role="img" aria-label="You and the AI read the same excerpts separately before comparing your conclusions.">
        <path d="M7 42H32C53 42 57 16 81 16H240C268 16 265 42 301 42H337" stroke="#ffcf80" stroke-width="2"/>
        <path d="M7 42H32C53 42 57 68 81 68H240C268 68 265 42 301 42H337" stroke="#89dfc4" stroke-width="2"/>
        <g fill="#113e3c" stroke-width="2"><circle cx="7" cy="42" r="5" stroke="#fff"/><circle cx="81" cy="16" r="5" stroke="#ffcf80"/><circle cx="81" cy="68" r="5" stroke="#89dfc4"/><circle cx="337" cy="42" r="5" stroke="#fff"/></g>
        <g font-family="system-ui" text-anchor="middle" font-size="14" fill="#fff"><text x="159" y="35">Your reading</text><text x="159" y="58">AI’s reading</text></g>
      </svg>
      <div class="light-row"><b>1</b><p>Read the excerpts and record your own view. Paste the first message into a new chat to get the AI’s reading.</p></div>
      <div class="light-row"><b>2</b><p>Write what you can defend. Paste the second message into the same chat to test your wording and ask for the strongest alternative.</p></div>
    </div>
    <details class="budget-light"><summary>How many tokens will I use?</summary>
      <p>In one test, the two messages together contained about <strong>584 tokens</strong> including four short excerpts and the writer’s notes. Longer inputs will use more.</p>
      <p>Coding clients add their own instructions, reread context and generate a reply. Including those, we recorded <strong>33,099</strong> tokens for Sol in Codex, <strong>36,843</strong> for e-infra GLM in OpenCode, <strong>65,665</strong> for Helium in Antigravity and <strong>184,704</strong> for Sonnet in Claude Code.</p>
      <p>One run each. Counts include cache reads and output. They cannot predict charges or quota use. We didn’t measure ordinary chat. Check your account before sending.</p>
      <p>Opening this worksheet directly uses no model tokens. Asking an agent to find it first took more tokens than the two messages in every client we tested.</p></details>
    <details class="budget-light"><summary>Optional setup for OpenCode or e-infra GLM</summary>
      <p>Start in an empty folder. Choose your institution’s configured GLM model and confirm the provider before you paste. The page has no access to your account.</p>
      <p><strong>Optional for OpenCode v2</strong> · For a text-only reader, save the settings below as <code>opencode.json</code> in a new, empty folder. Open that folder in OpenCode. Select <strong>rie-light</strong> and your model. Leave any existing settings files alone.</p>
      <p>In one article check this reader used 15,770 processed tokens on e-infra GLM. It took about three minutes. A harder example took almost nine. The profile denies tool use for this reader. It sets no model or credentials.</p>
      <details><summary>Inspect the settings</summary><pre tabindex="0">${esc(JSON.stringify(Light.reader,null,2))}</pre></details>
      ${btn('reader','Save OpenCode profile')}</details>
    <details><summary>Privacy, setup and limits</summary><p>Light works offline with pasted excerpts and needs no install or API key. The optional lookup sends the DOI to Europe PMC and an article ID to PubMed Central or Europe PMC. Your AI provider sees what you paste into chat. Use public text you can share.</p>
    <p class="before">A new chat can inherit memory. You select the excerpts and the same chat handles both messages. This gives no independent verification. For a separate reader or a wider search, use <a href="index.html#challenge">Challenge</a>.</p></details></aside></div>`;
  }
  function evidence(){
    const match=(e)=>LightPaper.exists(e,paper);
    const lookup=`<details class="lookup" ${paper||d.doi?'open':''}><summary>Find open text by DOI</summary>
      <p class="manual">When you request a lookup, the public DOI goes to Europe PMC. Its article ID goes to PubMed Central, with Europe PMC as a fallback. No claim or notes go with it. You can also paste excerpts offline.</p>
      <div class="inline">${field('doi','Public DOI or DOI link',{rows:0,optional:true,limit:240,example:'10.1038/s41598-021-89972-0'})}${btn('find','Find open text')}</div>
      <p id="fetch-state" class="tip" role="status"></p></details>`;
    return intro('Read before you ask',d.demo?'Read all three excerpts. Which details could weaken your interpretation?':'Paste up to four short excerpts from one paper, or use its DOI to look for an open copy and select passages. Include details that could weaken your interpretation.')+`
    <div class="cols"><form class="sheet intake" autocomplete="off">
    ${d.demo?'':lookup}
    ${field('source','Public source',{rows:0,example:'Word recall study',hint:'Use a short citation or DOI. This label goes into the first message. Keep your interpretation out of it.',limit:380,frozen:!!paper||d.demo})}
    <p class="tip">Look for the sample or assignment, method, outcome and result with uncertainty. If a detail is missing, mark the gap in your first reading. Check adjacent sentences for qualifications.</p>
    ${d.excerpts.map((e,i)=>`<div class="excerpt"><div class="line"><span class="num">E${i+1} · Excerpt</span>
      ${!d.demo&&d.excerpts.length>1?btn('remove-'+i,'Remove E'+(i+1),'quiet'):''}</div>
      ${field('at'+i,'Location',{value:e.at,rows:0,limit:240,example:'Results, page 4',frozen:d.demo})}
      ${field('text'+i,'Exact passage',{value:e.text,rows:3,limit:900,hint:d.demo?'':'Paste the exact words, including any qualifications. The example is fictional.',example:'“Mean recall was 8 words with a break and 6 without.”',frozen:d.demo})}
      <p class="tip" id="proof${i}">${d.demo?'Fictional material':match(e)?'Text and location matched the loaded copy.':'Manual excerpt · Check the wording in the source.'}</p>
      </div>`).join('')}
    ${!d.demo&&d.excerpts.length<4?btn('add','+ Add excerpt'):''}
    <div class="divider">${field('judgement','Your first reading',{rows:3,hint:'What was measured or estimated? What counts as one independent unit? Which assumption of yours is weakest?',example:d.demo?'The lab counted … I’m assuming that …':'I’d count each student once. I’m assuming equal study time.',limit:1000})}</div>
    ${nav('Prepare message 1','My claim')}
    </form><aside class="panel review" id="sidebar">${paper?picker():`<p class="num">Your starting point</p><h2>${esc(d.claim)}</h2><p class="pre">${esc(d.test)}</p>
      <p class="divider">An excerpt can support a narrow claim. To claim that something is absent from an entire paper, examine the full text and relevant supplements.</p>
      <p class="tip">The next step shares the source label, the locations and the excerpts. It leaves out your view, confidence, test and first judgement.</p>`}</aside></div>`;
  }
  function picker(){
    return `<p class="num">Open copy · ${esc(paper.provider)}</p><h2>${esc(paper.title)}</h2>
    <p class="smallprint">${esc(paper.authors)} ${esc(paper.year)} · <a target="_blank" rel="noopener noreferrer" href="https://doi.org/${esc(paper.doi)}">Original ↗</a> · <a target="_blank" rel="noopener noreferrer" href="${esc(paper.licence)}">Licence ↗</a></p>
    <p class="manual">Choose a sentence to add it. Check adjacent sentences for qualifications. Paragraph numbers refer to this extraction. Tables, illustrations, equations and supplements may be missing. Publication notices can be missed.</p>
    <label class="field">Find a sentence<input type="text" id="find-text" placeholder="e.g. sample size" maxlength="120"></label>
    <div class="paper-list" id="list" tabindex="0" role="region" aria-label="Selectable source sentences"></div>
    ${btn('close-paper','Close source picker','quiet')}`;
  }
  function list(query=''){
    selection=[];
    const words=Light.clean(query).toLowerCase();
    let result='',n=0;
    for(const p of paper.paras){
      if(n>=160)break;
      if(words&&!p.text.toLowerCase().includes(words)&&!p.at.toLowerCase().includes(words))continue;
      result+=`<h3>${esc(p.at)}</h3>`;
      for(const sentence of LightPaper.sentences(p.text)){
        if(n++>=160)break;
        if(sentence.includes('⟦omitted⟧')||sentence.length>900||p.at.length>240){
          result+='<span class="excluded">Formula or long passage · Read in the original.</span>';continue;
        }
        selection.push({at:p.at,text:sentence});
        result+=btn('pick-'+(selection.length-1),esc(sentence),'sent');
      }
    }
    $('#list').innerHTML=(result||'<p>No matching text in the available paragraphs. Check the original article.</p>')+
      (n>=160?'<p>Showing up to 160 sentences. Narrow the search above.</p>':'');
    $('#list').scrollTop=0;
  }
  function reference(){
    return `<aside class="panel review"><p class="num">Your evidence</p><h2>${esc(d.source)}</h2>
    ${d.excerpts.map((e,i)=>`<div class="slip"><span class="tip"><strong>E${i+1}</strong> · ${esc(e.at)}</span><p class="pre">${esc(e.text)}</p></div>`).join('')}
    <details class="before"><summary>Original claim and test</summary><p class="pre">${esc(d.claim)} ${esc(d.confidence)}</p><p class="pre">${esc(d.test)}</p></details>
    <details><summary>Your first reading</summary><p class="pre">${esc(d.judgement)}</p></details>
    ${d.stage===3?`<div class="divider"><h3>Your defended wording</h3>${d.defence.split('\n').filter(x=>x.trim()).map((line,i)=>`<p><b>C${i+1}</b> · ${esc(line)}</p>`).join('')}<p>${esc(d.update)}</p></div>`:''}
    <p class="tip divider">You chose these passages. Check whether a different selection would change the interpretation. Both replies come from the same chat.</p></aside>`;
  }
  function packet(i){
    const first=i===1;
    return `<section class="packet"><p class="num">Message ${i} of 2</p><h2>${first?'Start a new chat':'Return to the same chat'}</h2>
      <p>${first?'Paste this in a fresh chat away from other work. Your claim, confidence and judgement stay here for now. Look for details added from memory. Do the excerpts establish which observations are independent?':'This shares your original view, first judgement, confidence, test and defended wording. It asks the AI to check each claim separately.'}</p>
      ${btn('copy','Copy message '+i,'')}<p class="tip">Review before sharing. Only paste public material. Wait for the reply, then return here.</p>
      <details id="preview"><summary>See exactly what you’ll paste into your chat</summary><pre tabindex="0" id="packet">${esc(first?Light.first(d):Light.second(d))}</pre></details>
    </section>`;
  }
  function numbers(){
    const examples=['20','18','9','20','16','8'];
    return `<details class="counts" ${d.counts.some(Boolean)?'open':''}>
      <summary>Check two groups’ counts · Optional</summary>
      <p>Use a fixed group and one yes/no outcome for each original member. Enter public aggregate counts only. Do not use pooled counts of replacements, repeated tests or changing groups.</p>
      <p class="tip">For each group, how many started, how many have a known outcome, and how many of those had the event? These numbers stay out of both messages.</p>
      <div class="count-grid"><div></div><b>Started</b><b>Known</b><b>Events</b>
      ${['A','B'].map((name,g)=>`<b>${name}</b>${['started','known outcomes','events'].map((label,i)=>{
        const k=3*g+i;
        return `<input type="text" inputmode="numeric" maxlength="9" name="count${k}" autocomplete="off" placeholder="e.g. ${examples[k]}" value="${esc(d.counts[k])}" aria-label="Group ${name} ${label}">`;
      }).join('')}`).join('')}</div>
      <div id="count-result" role="status" aria-live="polite"></div>
      ${btn('reset-counts','Clear counts','quiet')}
      <p class="tip">The ranges put every missing outcome at either extreme. They describe the original groups only. They are neither confidence intervals nor a causal estimate. Check the unit and time window separately.</p>
    </details>`;
  }
  function countText(){
    const out=Light.bounds(d.counts);
    if(!out)return '';
    if(out.error)return out.error;
    const percent=x=>x===null?'undefined':String(Math.round(1000*x)/10);
    const rate=x=>x===null?'undefined':percent(x)+'%';
    const gap=x=>x===null?'undefined':percent(x)+' percentage points';
    const [a,b]=out.groups;
    const summary=out.groups.map((g,i)=>
      (i?'B':'A')+' · '+g.events+'/'+g.observed+' among known outcomes ('+rate(g.rate)+'). '+
      (g.missing?'At most '+g.events+' known events + '+g.missing+' missing = '+(g.events+g.missing)+' events. ':'')+
      'Full group '+g.events+'–'+(g.events+g.missing)+' of '+g.n+' ('+rate(g.low)+' to '+rate(g.high)+').');
    return [out.missing+' missing overall ('+a.missing+' + '+b.missing+').',...summary,
      'A minus B among known outcomes · '+gap(out.observedGap)+'.',
      'Possible full-group difference · '+percent(out.low)+' to '+gap(out.high)+'.',
      out.low<0&&out.high>0?'Either group could have the higher rate once all outcomes are known.':'',
      'Percentages rounded to one decimal where needed.'].filter(Boolean).join('\n');
  }
  function checkCounts(){
    const out=$('#count-result');
    if(out)out.textContent=countText();
  }
  function compare(){
    return intro('Compare the two readings','Where do you and the AI disagree? Check the source before deciding which words to keep.')+`
    <div class="cols"><form class="sheet intake" autocomplete="off">
    ${Light.clean(JSON.stringify(Light.source(d))).includes(Light.clean(d.claim))?'<p class="warning">Your starting sentence also appears in the source material. The first message may reveal your view.</p>':''}${packet(1)}
    ${omitted([d.claim,d.judgement].join('\n'),'Your opening notes')}
    ${numbers()}
    ${field('firstReply','Paste the first reply to check its quotes · Optional',{optional:true,limit:16000,example:d.demo?'[E1] describes “…” The report also says …':'[E1] reports “8 words with a break” on average.'})}
    <div id="matches" class="matches"></div>
    <div class="divider">${field('defence','What can you defend now?',{hint:'One or two statements, one per line. Include the relevant evidence IDs, such as [E1]. State the limit of your claim.',example:d.demo?'For the racks in this study, the results show … [E3].':'In this test, the break group recalled two more words on average [E1].',rows:4,limit:1400})}
    <div id="scope" class="matches"></div>
    ${field('update','How did your confidence change?',{hint:'Apply your original test. Give the strongest alternative explanation or remaining limitation.',example:d.demo?'My confidence depends on whether …':'I’m less sure. Study time might differ.',limit:950})}</div>
    ${nav('Prepare message 2','Evidence')}
    </form>${reference()}</div>`;
  }
  function decide(){
    return intro('Make the final call','Check the AI’s reply against the excerpts. Decide which words to keep. You can finish in chat or keep a local record here.')+`
    <div class="cols"><section class="sheet intake">${packet(2)}
    ${numbers()}
    ${field('reply','Paste the audit to check its coverage · Optional',{optional:true,limit:16000,rows:4,example:d.demo?'C1 · The passage in [E3] says “…”':'C1 · Supported for this test only. [E1] gives averages of 8 and 6 words.'})}
    <div id="matches" class="matches"></div>
    <div class="divider">
      <div class="slip"><p class="tip">Your original reason to reconsider</p><p class="pre" id="my-test">${esc(d.test)}</p></div>
      <label class="field revisit">Did you find that reason in the evidence?
        <span class="tip">Check the direction yourself. A model can say “test met” when it means the opposite.</span>
        <select name="reconsider" aria-describedby="my-test">${reasons.map(x=>`<option value="${x}" ${d.reconsider===x?'selected':''}>${x||'Leave open · Optional'}</option>`).join('')}</select>
      </label>
      ${field('decision','What will you keep, change or leave open?',{hint:'Write the version you would use and one remaining uncertainty. You can leave this open.',example:d.demo?'I’d report … I still need to check …':'I’ll report the two-word gap. I don’t know whether it lasted.',optional:true,rows:3,limit:1800})}</div>
    <div class="actions">${btn('export','Save my review','')}${btn('back','← My wording','quiet')}</div>
    <p class="caveat">This saves a plain-text record on your device. It covers excerpts from one source. A match can still mislead if the scope, units or quotation context changed.</p>
    <details class="before"><summary>When to go further</summary><p>Check the source again if the readers disagree, the conclusion depends on missing data, or the stakes are high. For additional papers, a separate reader or a documented source check, start <a href="index.html#challenge">Challenge</a>.</p></details>
    </section>${reference()}</div>`;
  }
  function omitted(txt,label){
    const gaps=Light.omissions(txt,d.excerpts);
    return gaps.map(({id,gap})=>`<p class="warning">${label} · Check the ellipsis. In ${id} the words between the quoted parts are “${esc(gap)}”. Does leaving them out change who or what the claim covers?</p>`).join('');
  }
  function wordCheck(txt,label){
    const words=Light.additions(txt,d.excerpts);
    if(!words.length)return '';
    return `<details class="vocab"><summary>${label}</summary><p class="tip">These words or numbers don’t appear verbatim in your excerpts. They can be sound inferences, paraphrases or details added from memory. Which need a source? This checks spelling only.</p>
      <p class="wordlist">${words.slice(0,48).map(w=>'<span>'+esc(w)+'</span>').join(' ')}${words.length>48?' …':''}</p></details>`;
  }
  function checkDefence(){
    const area=$('#scope');
    if(!area)return;
    const checks=d.defence.split('\n').filter(t=>t.trim()).map((line,i)=>{
      const ids=line.match(/\bE\d+\b/gi)||[];
      const unknown=ids.filter(id=>!d.excerpts[Number(id.slice(1))-1]);
      return !ids.length||unknown.length?`<p class="miss">C${i+1} · ${unknown.length?'Check the reference to '+esc(unknown.join(', '))+'.':'Which excerpt supports this? Consider adding its ID.'}</p>`:'';
    });
    area.innerHTML=checks.join('')+omitted(d.defence,'Your wording')+wordCheck(d.defence,'Check wording that goes beyond the excerpts');
  }
  function checkReply(){
    const txt=d.stage===2?d.firstReply:d.reply,out=$('#matches');
    if(!out)return;
    const quotes=Light.quotes(txt,d.excerpts),items=[omitted(txt,'AI reply')];
    if(d.stage===3){
      const ids=d.defence.split('\n').filter(x=>x.trim()).map((_,i)=>'C'+(i+1));
      const missing=ids.filter(id=>!new RegExp('\\b'+id+'[a-z]?\\b','i').test(txt));
      if(missing.length)items.push(`<p class="miss">Missing label${missing.length>1?'s':''} · ${missing.join(', ')}. Check those statements before relying on the reply.</p>`);
      else items.push('<p>All claim labels appear. Read each verdict to check what it covers.</p>');
    }
    const outside=[...new Set((txt.match(/\bE\d+\b/g)||[]).filter(v=>!d.excerpts[Number(v.slice(1))-1]))];
    if(outside.length)items.push(`<p class="miss">Unknown evidence · ${esc(outside.join(', '))}</p>`);
    items.push(`<p class="tip">${quotes.length?'Double-quoted text is compared with all excerpts, ignoring whitespace. Unmatched words may be yours. Also check the cited ID and surrounding sentences.':'No double-quoted phrases found. Check the evidence by hand.'}</p>`);
    if(quotes.length)items.push(`<ul>${quotes.map(q=>`<li class="${q.ids.length?'':'miss'}"><b>${q.ids.join(', ')||'No exact match'}</b> · “${esc(q.phrase)}”</li>`).join('')}</ul>`);
    if(d.stage===2)items.unshift(wordCheck(txt,'Which words did the AI add?'));
    out.innerHTML=txt.trim()?items.join(''):'';
  }
  function draw(focus=true){
    if(request){request.abort();request=null;}
    work.innerHTML=[start,evidence,compare,decide][d.stage]();
    if($('#list'))list();
    checkReply();checkDefence();checkCounts();
    if(focus){$('h1').focus({preventScroll:true});window.scrollTo(0,0);}
  }
  function addExcerpt(e){
    if(e&&d.excerpts.some(item=>item.at===e.at&&item.text===e.text)){tell('That sentence is already in your selection.');return;}
    let i=e?d.excerpts.findIndex(o=>!o.at.trim()&&!o.text.trim()):-1;
    if(i===-1){
      if(d.excerpts.length>=4){tell('Four excerpts selected. Remove one to add another.');return;}
      i=d.excerpts.length;d.excerpts.push(empty());
    }
    d.excerpts[i]=e||empty();d.judged='';
    const q=$('#find-text')?.value||'';
    draw(false);
    if(q){$('#find-text').value=q;list(q);}
    if(e){tell('Added E'+(i+1)+'. Review the surrounding paragraph.');$('#find-text').focus();}
    else $('[name=at'+i+']').focus();
  }
  function sample(){
    if(([d.claim,d.test,d.confidence,d.source,d.doi,d.judgement].some(Boolean)||d.excerpts.some(e=>e.at||e.text))&&!confirm('Replace this draft with a fictional example? Save your draft first if you need it.'))return;
    loaded=false;paper=null;
    d={...blank(),demo:true,
      claim:'More of the original devices on A survived all eight weeks in these racks than on B.',
      confidence:'Very confident.',test:'I would reconsider if the last count cannot identify how many original devices survived.',
      source:'Fictional reliability study, lab report',excerpts:[
        {at:'Design',text:'Twelve racks of 40 new devices each were randomly assigned to firmware A or B, six racks per arm. All devices started operating at week 0.'},
        {at:'Protocol',text:'Failures were permanent. At week 2, all failed devices were replaced with new devices, restoring each rack to 40 operating devices. There were no other replacements. No devices were moved or lost.'},
        {at:'Results',text:'Operating devices per rack at week 8 were 38, 39, 37, 38, 39, 37 for A and 31, 33, 30, 32, 34, 32 for B.'}
      ]};
    draw();tell('Fictional case loaded. You can change the starting claim.');
  }
  async function findPaper(){
    if(request){request.abort();request=null;draw(false);$('[name=doi]').focus();tell('Lookup cancelled.');return;}
    const field=$('[name=doi]');
    try {LightPaper.doiOf(field.value);}
    catch(e){
      const error=$('#fetch-state');
      error.className='warning';error.textContent=e.message;field.focus();return;
    }
    if((d.source||d.excerpts.some(x=>x.at||x.text))&&!confirm('Loading a new paper replaces the source and excerpts. Keep your draft by cancelling and saving first.'))return;
    const pending=new AbortController();request=pending;
    const status=$('#fetch-state'),button=$('[data-action=find]');
    status.className='tip';
    button.textContent='Cancel lookup';field.readOnly=true;
    const locked=[...work.querySelectorAll('input,textarea,button')].filter(el=>el!==button&&!el.disabled);
    locked.forEach(el=>{el.disabled=true;});
    try{
      const data=await LightPaper.find(d.doi,pending.signal,x=>status.textContent=x);
      if(request!==pending)return;
      paper=data;d.source=(data.doi+' · '+data.title).slice(0,380);
      d.excerpts=[empty()];d.counts=emptyCounts();d.judgement='';d.firstReply='';d.defence='';d.update='';d.reply='';d.reconsider='';d.decision='';d.judged='';
      request=null;draw(false);$('#find-text').focus();tell('Open article loaded. Pick up to four sentences.');
    }catch(e){
      if(request!==pending)return;
      request=null;locked.forEach(el=>{el.disabled=false;});field.readOnly=false;
      status.className='warning';status.textContent=e.name==='Error'?e.message:'Could not read the open article. Please paste your own passage.';
      button.textContent='Find open text';
    }
  }
  async function copyPacket(){
    const pre=$('#packet'),msg=pre.textContent;
    try{await navigator.clipboard.writeText(msg);tell(d.stage===2?'Copied. Paste into a fresh chat.':'Copied. Paste into the same chat.');}
    catch{
      if(!pre.isConnected)return;
      $('#preview').open=true;pre.focus();
      const range=document.createRange(),selection=getSelection();
      range.selectNodeContents(pre);selection.removeAllRanges();selection.addRange(range);
      tell('Message selected. Use your usual copy shortcut.');
    }
  }
  function download(name,text,kind,profile=false){
    const url=URL.createObjectURL(new Blob([text],{type:kind+';charset=utf-8'}));
    const a=document.createElement('a');a.href=url;a.download=profile?name:'RIE-Light-'+name;document.body.appendChild(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),2000);tell(profile?'Use opencode.json only in a fresh folder.':'Download requested. Keep the file private.');
  }
  function report(){
    const lines=['RIE Light · '+(d.demo?'Fictional case':'One source')+' · '+time(),
      'One researcher, one chat. No independent verification or broader search. Corrections and completeness require review.',
      'Starting point · '+d.started,d.claim,d.confidence,'Change test',d.test,'Source',d.source];
    if(paper)lines.push(paper.authors+' · '+paper.year+' · '+paper.pmcid,paper.licence,paper.provider+' · '+paper.fetched);
    d.excerpts.forEach((e,i)=>lines.push('E'+(i+1)+' · '+e.at+' · '+(d.demo?'fictional':LightPaper.exists(e,paper)?'matched extracted text':'manual or reloaded, check source'),e.text));
    const gaps=[['Opening notes',d.claim+'\n'+d.judgement],['First reply',d.firstReply],['My wording',d.defence]].flatMap(([label,txt])=>
      Light.omissions(txt,d.excerpts).map(q=>label+' · '+q.id+' · Check omitted words “'+q.gap+'”'));
    if(gaps.length)lines.push('Review shortened quotations',...gaps);
    if(d.counts.some(Boolean))lines.push('My two-group calculation · started, known, events',
      'A · '+d.counts.slice(0,3).join(' / '),'B · '+d.counts.slice(3).join(' / '),countText(),
      'One binary outcome per original member. Ranges allow either extreme for missing outcomes. No causal inference or uncertainty interval.');
    lines.push('My first reading · '+d.judged,d.judgement,'First AI response as pasted',d.firstReply||'Not recorded',
      'Statements I asked to check',...d.defence.split('\n').filter(s=>s.trim()).map((t,i)=>'C'+(i+1)+' · '+t),
      'My update',d.update,'Audit as pasted',d.reply||'Not recorded','Local checks',$('#matches').innerText||'No audit pasted',
      'Did I find my original reason to reconsider in the evidence?',d.reconsider||'Open',
      'My decision',d.decision.trim()?d.decision:'Open','Prompts prepared here. Sending them and context isolation are unverified.',Light.first(d),Light.second(d));
    return lines.join('\n\n')+'\n';
  }
  function restore(value){
    const x=JSON.parse(value),next=blank();
    if(x.format!=='RIE-Light-1'||!x.data)throw Error();
    const data=x.data;
    const max={claim:650,test:650,source:380,doi:240,judgement:1000,firstReply:16000,reply:16000,defence:1400,update:950,decision:1800,started:35,judged:35};
    for(const [k,n] of Object.entries(max)){
      if(typeof data[k]!=='string'||data[k].length>n)throw Error();
      next[k]=data[k];
    }
    if(!['',...confidence].includes(data.confidence)||typeof data.demo!=='boolean'||![0,1,2,3].includes(data.stage))throw Error();
    if(!Array.isArray(data.excerpts)||data.excerpts.length<1||data.excerpts.length>4)throw Error();
    next.excerpts=data.excerpts.map(e=>{
      if(typeof e.at!=='string'||typeof e.text!=='string'||e.at.length>240||e.text.length>900)throw Error();
      return {at:e.at,text:e.text};
    });
    if(data.counts!==undefined){
      if(!Array.isArray(data.counts)||data.counts.length!==6||
         data.counts.some(n=>typeof n!=='string'||n.length>9||/[\r\n]/.test(n)))throw Error();
      next.counts=data.counts.slice();
    }
    next.stage=data.stage;next.demo=data.demo;next.confidence=data.confidence;
    if(data.reconsider!==undefined){
      if(!reasons.includes(data.reconsider))throw Error();
      next.reconsider=data.reconsider;
    }
    if(next.stage<3&&(next.reply||next.reconsider||next.decision))throw Error();
    if(next.stage<2&&(next.firstReply||next.defence||next.update))throw Error();
    if(/[\r\n]/.test(next.source+next.doi)||next.excerpts.some(e=>/[\r\n]/.test(e.at)))throw Error();
    if(next.demo&&(!next.source.trim()||next.excerpts.some(e=>!e.at.trim()||!e.text.trim())))throw Error();
    if(next.stage>0&&(!next.claim.trim()||!next.test.trim()||!next.confidence))throw Error();
    if(next.stage>1&&(!next.source.trim()||!next.judgement.trim()||next.excerpts.some(e=>!e.at.trim()||!e.text.trim())))throw Error();
    if(next.stage>2&&(!next.defence.trim()||!next.update.trim()||next.defence.split('\n').filter(s=>s.trim()).length>2))throw Error();
    return next;
  }
  $('#save').onclick=()=>download('draft.json',JSON.stringify({format:'RIE-Light-1',data:d},null,2),'application/json');
  $('#resume').onclick=()=>$('#draft').click();
  $('#draft').onchange=async e=>{
    const file=e.target.files[0];e.target.value='';if(!file)return;
    try{
      if(file.size>300000)throw Error();
      const next=restore(await file.text());
      if((d.claim||d.test||d.confidence||d.source||d.doi||d.judgement||d.excerpts.some(e=>e.at||e.text))&&!confirm('Replace the current draft with this file?'))return;
      paper=null;loaded=true;d=next;draw();
    }catch{tell('Could not read this draft. Choose a Light JSON draft. Your current work is unchanged.');}
  };
  work.addEventListener('input',e=>{
    const el=e.target,k=el.name;
    if(el.id==='find-text'){list(el.value);return;}
    if(!k)return;
    if(/^count[0-5]$/.test(k)){
      d.counts[Number(k.slice(5))]=el.value;checkCounts();return;
    }
    el.setCustomValidity('');
    const match=k.match(/^(at|text)([0-3])$/);
    if(match){
      d.excerpts[+match[2]][match[1]]=el.value;
      $('#proof'+match[2]).textContent=LightPaper.exists(d.excerpts[+match[2]],paper)?'Text and location matched the loaded copy.':'Manual excerpt · Check the wording in the source.';
    }else if(Object.hasOwn(d,k))d[k]=el.value;
    if(k==='reply'||k==='firstReply')checkReply();
    if(k==='defence')checkDefence();
    if(k==='doi'){$('#fetch-state').textContent='';$('#fetch-state').className='tip';}
    if(d.stage===0)d.started='';
    if(d.stage<2&&k!=='doi')d.judged='';
  });
  work.addEventListener('keydown',e=>{
    if(e.key==='Enter'&&/^count[0-5]$/.test(e.target.name||'')){e.preventDefault();return;}
    if(e.key==='Enter'&&e.target.name==='doi'&&!e.isComposing){
      e.preventDefault();if(!request)findPaper();
    }
  });
  work.addEventListener('submit',e=>{
    e.preventDefault();
    if(request)return;
    const form=e.target;
    for(const el of form.elements)if(el.required&&!el.value.trim()){
      el.setCustomValidity('Give a brief answer.');el.reportValidity();return;
    }
    if(d.stage===0&&!d.started)d.started=time();
    if(d.stage===1){
      if(!d.judged)d.judged=time();
    }
    if(d.stage===2&&d.defence.split('\n').filter(s=>s.trim()).length>2){
      const el=form.elements.defence;
      el.setCustomValidity('Choose up to two statements for this check, one per line.');el.reportValidity();return;
    }
    d.stage++;draw();
  });
  work.addEventListener('click',e=>{
    const key=e.target.closest('button')?.dataset.action;
    if(!key)return;
    if(key==='reset-counts'){
      d.counts=emptyCounts();
      for(const field of work.querySelectorAll('.count-grid input'))field.value='';
      checkCounts();$('[name=count0]').focus();
    }
    if(key==='sample')sample();
    if(key==='reader')download('opencode.json',JSON.stringify(Light.reader,null,2)+'\n','application/json',true);
    if(key==='exit-sample'&&confirm('Leave the sample and start a blank check? Save first if you need your work.')){d=blank();paper=null;loaded=false;draw();}
    if(key==='copy')copyPacket();
    if(key==='export')download('review.txt',report(),'text/plain');
    if(key==='add')addExcerpt();
    if(key==='find')findPaper();
    if(key==='close-paper'){paper=null;draw(false);$('[name=source]').focus();tell('Source picker closed. Excerpts retained for manual review.');}
    if(key.startsWith('pick-'))addExcerpt({...selection[Number(key.slice(5))]});
    if(key.startsWith('remove-')){
      const i=Number(key.slice(7));
      if(d.excerpts[i].text&&!confirm('Remove this excerpt and renumber any later ones?'))return;
      d.excerpts.splice(i,1);d.judged='';draw(false);$('input[name=at0]').focus();
    }
    if(key==='back'){
      if(d.stage===2&&(d.counts.some(Boolean)||d.firstReply||d.defence||d.update||d.reply||d.reconsider||d.decision)){
        if(!confirm('Reopening evidence clears later responses, counts and defended wording. Save a draft first if you want to keep them.'))return;
        d.firstReply=d.defence=d.update=d.reply=d.reconsider=d.decision='';d.counts=emptyCounts();
      }
      if(d.stage===3&&(d.reply||d.reconsider||d.decision)){
        if(!confirm('Revising the statements clears the old audit and decision. Save a draft first to keep them.'))return;
        d.reply=d.reconsider=d.decision='';
      }
      d.stage--;draw();
    }
  });
  draw(false);
})();
