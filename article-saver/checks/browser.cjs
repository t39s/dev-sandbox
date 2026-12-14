const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL}=require('node:url');
(async()=>{
 const browser=await chromium.launch({headless:true});
 try {
 const page=await browser.newPage({acceptDownloads:true});
 await page.goto(pathToFileURL(path.resolve(__dirname,'../index.html')).href);
 const code=await page.locator('#code').inputValue();
 assert.ok(code.startsWith('javascript:'));
 const source=decodeURIComponent(code.slice(11));
 for(const format of ['html','md']){
 await page.goto(pathToFileURL(path.resolve(__dirname,'fixture.html')).href);
 const answers=['article',true,format];
 const handler=async d=>{const a=answers.shift();if(d.type()==='confirm')await d.accept();else await d.accept(a)};
 page.on('dialog',handler);
 const promise=page.waitForEvent('download');
 await page.evaluate(source);
 const download=await promise;
 const data=fs.readFileSync(await download.path(),'utf8');
 for(const s of ['Пример','First paragraph','Hidden native text','Nested text','Nested item','Footnote','Last paragraph','Captured:','<details open','<table'])assert.ok(data.includes(s),s);
 for(const s of ['javascript:void','onclick=','Outside article'])assert.ok(!data.includes(s),s);
 assert.ok(data.indexOf('First paragraph')<data.indexOf('Last paragraph'));
 assert.ok(download.suggestedFilename().endsWith('.'+format));
 page.off('dialog',handler);
 }
 console.log('PASS: HTML and Markdown browser download, structure, Unicode, basic sanitization');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
