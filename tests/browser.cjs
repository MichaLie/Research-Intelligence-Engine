// Optional, offline browser regression. npm install --no-save playwright, then node tests/browser.cjs
// Pass firefox or webkit to change engine. RIE_SCREENS is an optional screenshot directory.
const fs=require('node:fs/promises');
const path=require('node:path');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const driver=process.argv[2]||'chromium';
const engine=require('playwright')[driver];
const url=pathToFileURL(path.resolve(__dirname,'../docs/index.html')).href;
const output=process.env.RIE_SCREENS;
async function test(browser, width){
  const ctx=await browser.newContext({viewport:{width,height:width<600?844:920},acceptDownloads:true});
  const p=await ctx.newPage(),errors=[];
  p.setDefaultTimeout(5000);
  p.on('pageerror',err=>errors.push(err.message));
  p.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
  p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('Unexpected request '+req.url());});
  await p.goto(url);
  const control=(name,role='button')=>p.getByRole(role,{name,exact:true});
  const click=async (name,role)=>control(name,role).click();
  const fill=async (key,text)=>p.locator('[name="'+key+'"]').fill(text);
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
  await heading('Challenge my interpretation');
  await check('home');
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
  const blind=await p.locator('#only').textContent();
  assert(blind.endsWith(question));
  assert((await p.locator('#whole').textContent()).includes('Also search beyond'));
  assert(!blind.includes('Also search beyond'));
  assert(!/Private|91%|More data/.test(blind));
  await p.locator('summary').first().click();
  await check('ready');
  await download('Save brief','Private notes');
  await click('← Edit');
  await click('Try a worked example');
  await click('Examine the evidence');
  await fill('weak','Measurement unit');
  await click('Compare the readings');
  await check('readings');
  await fill('contrast','The ground surface is not the air');
  await click('Write my conclusion');
  await fill('answer','One independent street dataset.');
  await fill('change','Weaker now.');
  await download('Save my reasoning','Weaker now.');
  await click('Start my own challenge');
  assert.equal(await p.locator('[name=view]').inputValue(),'Private cue 91% <h1>injected</h1>');
  await click('Investigate','link');
  await heading('Investigate a question');
  await p.locator('.skip').focus();await p.keyboard.press('Enter');
  assert.equal(await p.evaluate(()=>document.activeElement.id),'work');
  assert.equal(new URL(p.url()).hash,'#investigate');
  for(const name of ['q','view','test','sources','purpose','methods'])await fill(name,'A full investigation '+name);
  await click('Review the two inputs');
  await heading('Check who sees what');
  assert((await p.locator('#whole').textContent()).includes('A full investigation methods'));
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
  assert.deepEqual(errors,[]);
  console.log(driver+' · '+width+'px · intake, isolated packet, demonstration, two exercises, exports and offline checks passed');
  await ctx.close();
}
(async()=>{
  const browser=await engine.launch({headless:true,timeout:20000});
  try {for(const w of [1366,390,320])await test(browser,w);}
  finally{await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
