import {chromium} from 'playwright';
import fs from 'node:fs/promises';
import assert from 'node:assert/strict';
import ExcelJS from 'exceljs';
const browser=await chromium.launch({channel:'chrome',headless:true});
try{
const page=await browser.newPage({viewport:{width:1440,height:960}});
page.setDefaultTimeout(12000);
const errors=[];page.on('pageerror',e=>errors.push(String(e)));
const base=process.env.TEST_URL||'http://127.0.0.1:5173';
for(const [hash,heading] of [['company','Company trends'],['data-sources','Data & sources'],['findings','Research findings'],['compare','Company comparison']]){
 await page.goto('about:blank');
 const response=await page.goto(base+'/#'+hash);
 assert.equal(response.status(),200);
 await page.getByRole('heading',{level:1,name:heading}).waitFor();
 await page.reload();
 await page.getByRole('heading',{level:1,name:heading}).waitFor();
}
await page.getByRole('heading',{name:'Company comparison'}).waitFor();
await fs.mkdir('test-results',{recursive:true});await page.screenshot({path:'test-results/compare-desktop.png'});
await page.getByLabel('Fiscal year').selectOption('2024');
const chartMetric=page.getByLabel('Chart metric',{exact:true});
await chartMetric.selectOption('revenue');
for(const unit of ['RMB','USD'])assert.equal(await page.getByRole('img',{name:'Revenue in '+unit+' billion'}).count(),2);
assert.equal(await page.locator('table').first().locator('thead th').count(),10);
await page.locator('table').first().getByRole('button',{name:'Revenue',exact:true}).click();
assert.deepEqual(await page.locator('table').first().locator('tbody th').allTextContents(),['XPEV','NIO','LI','TSLA']);
await chartMetric.selectOption('net_margin');
await page.locator('.charts h2').first().getByText('Net margin',{exact:true}).waitFor();
await page.screenshot({path:'test-results/compare-negative.png'});
// Pixel positions of the signed bars: NIO's negative bar ends at the same
// zero baseline where Tesla's positive bar starts (FY2024).
const bars=await page.locator('.charts canvas').first().evaluate(canvas=>{
 const {width,height}=canvas, pixels=canvas.getContext('2d').getImageData(0,0,width,height).data;
 function extent(rgb){let min=width,max=-1;for(let i=0;i<pixels.length;i+=4){
 if(pixels[i]===rgb[0]&&pixels[i+1]===rgb[1]&&pixels[i+2]===rgb[2]&&pixels[i+3]===255){
 const x=(i/4)%width;min=Math.min(min,x);max=Math.max(max,x);}
 }return {min,max}}
 return {negative:extent([82,121,152]),positive:extent([112,94,124])};
});
assert.ok(bars.negative.min<bars.negative.max && bars.positive.min<bars.positive.max);
assert.ok(Math.abs(bars.negative.max-bars.positive.min)<=4);
await page.getByLabel('Table metrics',{exact:true}).selectOption('net_margin');
await chartMetric.selectOption('gross_margin');
for(const name of ['Li Auto','XPeng','Tesla'])await page.getByLabel(name,{exact:true}).uncheck();
const d=JSON.parse(await fs.readFile('web/public/snapshot.json','utf8'));
const r=d.annual.find(r=>r.ticker==='NIO'&&r.year===2024);
for(const button of ['CSV','Excel']){
 console.log('Downloading',button);const download=page.waitForEvent('download');await page.getByRole('button',{name:button,exact:true}).click();
 const path=await (await download).path();
 if(button==='Excel'){const b=new ExcelJS.Workbook();await b.xlsx.readFile(path);assert.equal(b.worksheets[0].rowCount,2);assert.equal(b.worksheets[0].getCell('F2').value,r.net_margin)}
 else assert.ok((await fs.readFile(path,'utf8')).includes(String(r.net_margin)));
}
await page.getByLabel('NIO',{exact:true}).uncheck();await page.getByText('No companies match this selection.').first().waitFor();
assert.equal(await page.locator('canvas').count(),0);
for(const button of ['CSV','Excel'])assert.ok(await page.getByRole('button',{name:button,exact:true}).isDisabled());
assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
await page.setViewportSize({width:390,height:844});
for(const name of ['Company','Data & Sources','Findings','Compare']){
 await page.getByRole('navigation').getByRole('link',{name,exact:true}).click();
 await page.getByRole('heading',{level:1,name:{Company:'Company trends','Data & Sources':'Data & sources',Findings:'Research findings',Compare:'Company comparison'}[name]}).waitFor();
 if(name==='Company'){await page.getByLabel('Company',{exact:true}).selectOption('TSLA');await page.getByLabel('Metric',{exact:true}).selectOption('ocf_ratio')}
 if(name==='Data & Sources'){await page.getByLabel('Company',{exact:true}).selectOption('LI');await page.getByLabel('Fiscal year').selectOption('2025');await page.waitForFunction(()=>document.querySelectorAll('tbody tr').length===7)}
 if(name==='Findings'){
  for(const f of d.findings){await page.getByText(f.answer,{exact:true}).waitFor();for(const source of f.sources)assert.equal(await page.getByRole('link',{name:source.label,exact:true}).getAttribute('href'),source.url);}
 }
 if(name==='Data & Sources'){
   assert.match(await page.locator('time').innerText(),/UTC/);
   const fact=d.facts.find(f=>f.ticker==='LI'&&f.year===2025&&f.metric==='research_and_development');
   const cells=await page.getByRole('row').filter({hasText:'research and development'}).locator('td').allTextContents();
   assert.equal(cells[3].replaceAll(',',''),fact.raw_value);assert.ok(cells[3].includes(','));
   assert.equal(cells[6].replaceAll(',',''),String(fact.amount_m));assert.ok(cells[6].includes(','));
 }
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),name+' overflow');
}
await page.screenshot({path:'test-results/compare-mobile.png',fullPage:true});
assert.deepEqual(errors,[]);console.log('Four routes, filtered downloads, source filters, mobile width, console and screenshots checked.');
}finally{await browser.close()}
