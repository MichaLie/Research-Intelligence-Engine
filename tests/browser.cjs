// Optional, offline browser regression. npm install --no-save playwright, then node tests/browser.cjs
// Pass firefox or webkit to change engine. RIE_SCREENS is an optional screenshot directory.
const fs=require('node:fs/promises');
const path=require('node:path');
const os=require('node:os');
const {execFileSync}=require('node:child_process');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const driver=process.argv[2]||'chromium';
const engine=require('playwright')[driver];
const url=pathToFileURL(path.resolve(__dirname,'../docs/index.html')).href;
const output=process.env.RIE_SCREENS;
// Exercise the hosted link variant by fulfilling every request from local files.
async function publishedLink(browser){
  const ctx=await browser.newContext({serviceWorkers:'block'});
  const origin='https://michalie.github.io/Research-Intelligence-Engine/';
  const allowed=['index.html','style.css','home.css','forms.js','app.js','controller.js','inputs.js','cases.js'];
  const unexpected=[];
  await ctx.route('**/*',async r=>{
    const u=r.request().url();
    const file=u.slice(origin.length);
    if(!u.startsWith(origin)||!allowed.includes(file)){unexpected.push(u);return r.abort();}
    return r.fulfill({path:path.resolve(__dirname,'../docs',file)});
  });
  const p=await ctx.newPage();
  await p.goto(origin+'index.html');
  const prompt=await p.locator('#starter').textContent();
  assert.equal(prompt,"I'd like to use https://github.com/MichaLie/Research-Intelligence-Engine to challenge my interpretation of a paper. Let's get started.");
  await p.getByRole('link',{name:'Start an investigation',exact:true}).click();
  await p.getByRole('heading',{name:'Investigate a question'}).waitFor();
  assert((await p.locator('#starter').textContent()).includes('Engine to investigate a research question.'));
  await p.goto(origin+'index.html#example');
  await p.getByRole('heading',{name:'How cool is a tree-lined street?'}).waitFor();
  await p.getByRole('link',{name:'Research Intelligence Engine home'}).click();
  await p.locator('.opening').waitFor();
  assert.equal(await p.locator('#starter').textContent(),prompt);
  for(const [route,action] of [['challenge','Challenge my interpretation'],['investigate','Start a full investigation']]){
    await p.goto(origin+'index.html#'+route);
    await p.getByRole('heading',{name:route==='challenge'?action:'Investigate a question',exact:true}).waitFor();
    await p.locator('details.optional summary').click();
    const fields={q:'Do breaks affect recall?',view:'My private expectation',test:'Equal scores',sources:'Paper A'};
    if(route==='investigate')Object.assign(fields,{purpose:'Plan study breaks',methods:'Timed recall'});
    for(const [name,value] of Object.entries(fields))await p.locator('[name='+name+']').fill(value);
    await p.getByRole('button',{name:'Review the two inputs'}).click();
    const whole=await p.locator('#whole').textContent(),only=await p.locator('#only').textContent();
    assert(whole.startsWith(action+' using https://github.com/MichaLie/Research-Intelligence-Engine. Follow START.md'));
    assert(!whole.includes('in this folder'));
    assert((await p.locator('#work').innerText()).includes('empty workspace'));
    assert(only.endsWith(fields.q));
    for(const [name,value] of Object.entries(fields)){
      assert(whole.includes(value));
      if(name!=='q')assert(!only.includes(value));
    }
  }
  // Browser-managed downloads bypass request interception. Capture the activation
  // before the browser can leave the offline fixture and reach the public site.
  const landing=await ctx.newPage();
  await landing.addInitScript(()=>{
    window.downloads=[];
    document.addEventListener('click',e=>{
      const link=e.target.closest('a[download]');
      if(link){e.preventDefault();window.downloads.push(link.href);}
    });
  });
  await landing.goto(origin+'index.html');
  assert.deepEqual(await landing.evaluate(()=>window.downloads),[]);
  await landing.goto('about:blank');
  await landing.goto(origin+'index.html#download');
  assert.deepEqual(await landing.evaluate(()=>window.downloads),[origin+'RIE-Light.html']);
  await landing.locator('a[download]').click();
  assert.deepEqual(await landing.evaluate(()=>window.downloads),[origin+'RIE-Light.html',origin+'RIE-Light.html']);
  assert.deepEqual(unexpected,[]);
  await ctx.close();
}
async function test(browser, width, dashboard){
  const ctx=await browser.newContext({viewport:{width,height:width<600?844:920},acceptDownloads:true});
  const p=await ctx.newPage(),errors=[];
  p.setDefaultTimeout(5000);
  p.on('pageerror',err=>errors.push(err.message));
  p.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
  p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('Unexpected request '+req.url());});
  await p.goto(url);
  const control=(name,role='button')=>p.getByRole(role,{name,exact:true});
  const click=async (name,role)=>control(name,role).click();
  const fill=async (key,text)=>{
    const field=p.locator('[name="'+key+'"]');
    assert.match(await field.getAttribute('placeholder'),/^e\.g\. \S/,key);
    await field.fill(text);
  };
  const heading=async name=>p.getByRole('heading',{name,level:1}).waitFor();
  async function check(name, fullPage=true){
    assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth+1),false,name+' overflows at '+width);
    if(output&&driver==='chromium'&&width!==320){
      await fs.mkdir(output,{recursive:true});
      await p.screenshot({path:path.join(output,width+'-'+name+'.png'),fullPage});
    }
  }
  async function download(name,contains){
    const ready=p.waitForEvent('download');await click(name);
    const file=await ready;const data=await fs.readFile(await file.path(),'utf8');
    assert(data.includes(contains),file.suggestedFilename());
  }
  await heading('Your judgement first. Then the agents.');
  await check('home');
  assert.match(await p.locator('#principle').evaluate(n=>getComputedStyle(n).fontFamily),/Georgia/);
  assert.equal(await p.locator('.home em').first().evaluate(n=>getComputedStyle(n).fontStyle),'normal');
  assert.equal(await p.locator('.defences .risk').count(),4);
  for(const [id,dest] of [['B6','#challenge'],['F1','light.html'],['A4','#investigate'],['D3','#practice']]){
    const row=p.locator('.defences li').filter({hasText:id});
    assert.equal(await row.locator('.risk').getAttribute('href'),'https://michalie.github.io/agent-risk-atlas/#'+id);
    assert.equal(await row.locator('a').last().getAttribute('href'),dest);
  }
  const lightLink=()=>control('Check my sentence (Light)','link');
  assert.equal(await lightLink().getAttribute('href'),'light.html');
  assert.match(await p.locator('#light-tip').innerText(),/your usual AI chat\. No installation\./);
  assert.equal(await p.locator('#agent-title').innerText(),'Use a coding agent');
  await click('Try a guided example','link');
  await heading('How cool is a tree-lined street?');
  assert.equal(new URL(p.url()).hash,'#example');
  const draftFields=p.locator('form[data-form=brief] textarea');
  assert.equal(await draftFields.count(),4);
  assert.deepEqual(await draftFields.evaluateAll(nodes=>
    nodes.filter(n=>n.scrollHeight>n.clientHeight+1||n.scrollWidth>n.clientWidth+1).map(n=>n.name)),[]);
  assert(await p.locator('h1').evaluate(n=>getComputedStyle(n).fontFamily===getComputedStyle(document.body).fontFamily));
  for(const name of ['view','test'])assert.match(await p.locator('[name="'+name+'"]').getAttribute('placeholder'),/^e\.g\. \S/);
  await click('Research Intelligence Engine home','link');
  await heading('Your judgement first. Then the agents.');
  const prompt = p.locator('#starter');
  assert((await prompt.textContent()).includes('challenge my interpretation'));
  assert(!(await prompt.textContent()).includes('Users/'));
  assert.equal(await p.locator('form:visible').count(),0);
  await p.evaluate(()=>Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>{window.copied=t}},configurable:true}));
  await click('Copy starter prompt');
  assert.equal(await p.evaluate(()=>window.copied),await prompt.textContent());
  const copied=await prompt.textContent();
  await click('Challenge my interpretation','link');
  await heading('Challenge my interpretation');
  assert.equal(await lightLink().getAttribute('href'),'light.html');
  await check('challenge');
  assert.equal(await prompt.textContent(),copied);
  await click('Copy starter prompt');
  assert.equal(await p.evaluate(()=>window.copied),copied);
  await p.locator('details.budget summary').first().click();
  await check('budget');
  await p.locator('details.passage summary').click();
  await click('Copy passage prompt');
  const chat=await p.evaluate(()=>window.copied);
  assert(chat.includes('No tools, files, web searches or other agents.'));
  assert(!chat.includes('Users/')&&!chat.includes('Private cue'));
  await p.evaluate(()=>Object.defineProperty(navigator,'clipboard',{value:{writeText:async()=>{throw new Error('test denied clipboard')}},configurable:true}));
  await click('Copy passage prompt');
  assert.equal(await p.evaluate(()=>getSelection().toString()),chat);
  await p.evaluate(()=>Object.defineProperty(navigator,'clipboard',{value:{writeText:async t=>{window.copied=t}},configurable:true}));
  await p.locator('details.optional summary').click();
  await check('brief');
  assert.equal(await p.locator('form [name=q]').inputValue(),'');
  await click('Review the two inputs');
  assert.equal(await p.locator('input:invalid').count(),1);
  await fill('q','I think the answer is no');
  await fill('view','Private cue 91% <h1>injected</h1>');
  await fill('test','More data');
  await fill('sources','Private notes');
  await click('Review the two inputs');
  assert.equal(await p.locator('input:invalid').count(),1);
  const question='Do urban temperatures vary with tree cover?';
  await fill('q',question);
  await p.getByRole('checkbox').check();
  await click('Review the two inputs');
  await heading('Check who sees what');
  assert.equal(await p.locator('h1').count(),1);
  assert((await p.locator('#whole').textContent()).includes('Private cue'));
  assert((await p.locator('#whole').textContent()).startsWith('Challenge my interpretation using AGENTS.md in this folder.'));
  const blind=await p.locator('#only').textContent();
  assert(blind.endsWith(question));
  assert(!blind.includes('Do breaks affect recall?'));
  assert((await p.locator('#whole').textContent()).includes('Also search beyond'));
  assert(!blind.includes('Also search beyond'));
  assert(!/Private|91%|More data/.test(blind));
  await p.locator('summary').first().click();
  await check('ready');
  await download('Save brief','Private notes');
  await click('← Edit');
  await click('Try a guided example');
  await click('Examine the evidence');
  await fill('weak','Measurement unit');
  await click('Compare the readings');
  await check('readings');
  await fill('contrast','The ground surface is not the air');
  await click('Write my conclusion');
  await fill('answer','One independent street dataset.');
  await fill('change','Weaker now.');
  await check('conclusion');
  await download('Save my reasoning','Weaker now.');
  const [light]=await Promise.all([p.waitForEvent('popup'),click('Check my own sentence','link')]);
  await light.getByRole('heading',{name:'What can you defend?'}).waitFor({timeout:5000});
  assert.equal(light.url(),new URL('light.html',url).href);
  assert.equal(await light.locator('[name=claim]').inputValue(),'');
  assert.equal(await light.locator('[name=test]').inputValue(),'');
  assert.equal(await light.evaluate(()=>window.opener===null),true);
  await light.close();
  assert.equal(await p.locator('[name=answer]').inputValue(),'One independent street dataset.');
  await click('Start my own challenge');
  await heading('Challenge my interpretation');
  assert.equal(await p.locator('[name=view]').inputValue(),'Private cue 91% <h1>injected</h1>');
  await click('Investigate','link');
  await heading('Investigate a question');
  await click('Copy starter prompt');
  assert((await p.evaluate(()=>window.copied)).includes('investigate a research question'));
  await p.locator('details.optional summary').click();
  await p.locator('.skip').focus();await p.keyboard.press('Enter');
  assert.equal(await p.evaluate(()=>document.activeElement.id),'work');
  assert.equal(new URL(p.url()).hash,'#investigate');
  for(const name of ['q','view','test','sources','purpose','methods'])await fill(name,'A full investigation '+name);
  await click('Review the two inputs');
  await heading('Check who sees what');
  assert((await p.locator('#whole').textContent()).includes('A full investigation methods'));
  assert((await p.locator('#whole').textContent()).startsWith('Start a full investigation using AGENTS.md in this folder.'));
  assert(!(await p.locator('#only').textContent()).includes('A full investigation methods'));
  await click('Practise','link');
  await heading('Flower strips');
  for(const [i,title] of ['Flower strips','Nesting rafts'].entries()){
    await heading(title);
    await fill('first','Not certain.');
    await click('Check the claims');
    assert.equal(await p.locator('.label').count(),0);
    await click('Reveal the key');
    assert.equal(await p.locator('.label').count(),0);
    await check('practice'+i,false);
    for(let n=0;n<5;n++){
      await p.locator('input[name=choice'+n+']').nth(n%3).check();
      await fill('reason'+n,'Read excerpt '+n);
    }
    await click('Reveal the key');
    assert.equal(await p.locator('.label').count(),5);
    assert(!/undefined/.test(await p.locator('main').textContent()));
    await fill('answer','I would ask for a control.');
    await click('Compare my reasoning');
    await download('Save my answers','Read excerpt 4');
    if(i===0)await click('Second case');
  }
  await click('How it works','link');
  await heading('How it works');
  await check('guide');
  await p.goto(dashboard);
  assert.equal(await p.locator('.record:visible').count(),0);
  assert((await p.locator('.action').textContent()).includes('What sentence'));
  assert((await p.locator('.welcome').textContent()).includes('Resume my session'));
  await check('dashboard');
  assert.deepEqual(errors,[]);
  console.log(driver+' · '+width+'px · intake, isolated packet, demonstration, two exercises, exports and offline checks passed');
  await ctx.close();
}
(async()=>{
  const tmp=await fs.mkdtemp(path.join(os.tmpdir(),'rie-launch-'));
  try {
    execFileSync(process.env.PYTHON || 'python3',['-B',path.resolve(__dirname,'../start.py'),'challenge'],{cwd:tmp});
    const sessions=path.join(tmp,'RIE-work','sessions');
    const name=(await fs.readFile(path.join(sessions,'ACTIVE'),'utf8')).trim();
    const dashboard=pathToFileURL(path.join(sessions,name,'dashboard.html')).href;
    const browser=await engine.launch({headless:true,timeout:20000});
    try {
      for(const w of [1366,390,320])await test(browser,w,dashboard);
      await publishedLink(browser);
      console.log(driver+' · hosted launch links passed on local fixtures');
    }
    finally{await browser.close();}
  } finally {await fs.rm(tmp,{recursive:true,force:true});}
})().catch(err=>{console.error(err);process.exitCode=1;});
