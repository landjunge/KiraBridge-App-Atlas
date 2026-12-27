// Offline Chromium check, no real marketplace or browser profile.
import {createRequire} from 'node:module';
import {spawn} from 'node:child_process';
import {once} from 'node:events';
import assert from 'node:assert/strict';
const {chromium}=createRequire(import.meta.url)('playwright');
const child=spawn(process.env.PYTHON || 'python3',['-m','appatlas.marketradar',process.env.APPLE?'--apple':'--demo'],{stdio:['ignore','pipe','inherit']});
let browser;
try {
  const url=String((await once(child.stdout,'data'))[0]).trim();
  assert.match(url,/^http:\/\/127\.0\.0\.1:\d+$/);
  browser=await chromium.launch();
  const p=await browser.newPage({viewport:{width:1360,height:940}});
  const errors=[];
  p.on('pageerror',e=>errors.push(String(e)));
  p.setDefaultTimeout(7500);
  await p.route('**/*',r=>new URL(r.request().url()).origin===url?r.continue():r.abort());
  await p.goto(url);
  await p.locator('#watch').waitFor();
  if(process.env.APPLE){
    await p.locator('#compare summary').click();
    assert.match(await p.innerText('#compare'),/930.5/);
    await p.fill('[name=q]','iPhone 16');
    await p.getByText('Treffer 1–5').waitFor();
    await p.click('[data-page=devices]');
    await p.getByText(/425 Modelle/).waitFor();
    await p.fill('#deviceq','A3287');
    await p.locator('#devices').getByText(/661-44796/).waitFor();
    assert.match(await p.innerText('#devices'),/3561 mAh/);
    if(process.env.SHOT)await p.screenshot({path:process.env.SHOT,fullPage:true});
    await p.setViewportSize({width:390,height:844});
    await p.fill('#deviceq','A2337');
    await p.locator('#devices').getByText(/661-16086/).waitFor();
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    console.log('PASS • Apple catalog, comparisons, model search, parts, mobile');
  }else{
  await p.check('[name=defects]');
  await p.locator('#calc').waitFor();
  if(process.env.SHOT)await p.screenshot({path:process.env.SHOT});
  for(const [key,value] of Object.entries({limit:'500',risk:'20',discount:'50'}))
    await p.fill('#calc [name='+key+']',value);
  await p.click('#calc button');
  await p.locator('#confirm').waitFor();
  assert.equal(await p.inputValue('#confirm [name=approved]'),'259.5');
  await p.click('#confirm button');
  await p.locator('#draft pre').waitFor();
  assert.match(await p.innerText('#draft'),/ebay.uebung/);
  await p.selectOption('#confirm select','Erinnerung');
  await p.click('#confirm button');
  await p.getByText(/ebay.gebot_planen/).waitFor();
  await p.click('#ask');
  await p.locator('#question pre').waitFor();
  assert.match(await p.innerText('#question'),/ebay.text/);
  await p.fill('#watch input','390');
  await p.click('#watch .action');
  await p.getByText('Ziel erreicht').waitFor();
  await p.click('[data-page=sources]');
  await p.getByText(/refurbed · Suche öffnen/).waitFor();
  await p.click('[data-page=search]');
  await p.setViewportSize({width:375,height:790});
  await p.fill('[name=q]','A2337 M1 512');
  await p.selectOption('[name=source]','amazon');
  await p.getByText('Treffer 1–6').waitFor();
  assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await p.fill('[name=q]','Unbekannt');
  await p.getByText('Keine Treffer').waitFor();

  console.log('PASS • Chromium desktop, mobile, filters, repair, ceiling, two eBay drafts, question, watch and sources');
  }
  assert.deepEqual(errors,[]);
} finally {
  child.kill('SIGINT');
  if(browser) await browser.close();
}
