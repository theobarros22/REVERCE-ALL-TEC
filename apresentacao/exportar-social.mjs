// Copyright (c) 2026 THEO BARROS. MIT: ../LICENSE.
// Exporta os layouts próprios usando o Chrome já instalado.
// Uso: node exportar-social.mjs <caminho do puppeteer-core instalado>
import {createRequire} from 'node:module';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {resolve,dirname} from 'node:path';
import {writeFile} from 'node:fs/promises';
const require=createRequire(import.meta.url);
const puppeteer=require(process.argv[2] || 'puppeteer-core');
const root=dirname(fileURLToPath(import.meta.url));
const temp=process.env.TEMP || 'L:/temp/reverce-cinema';
const browser=await puppeteer.launch({headless:true,executablePath:process.env.HYPERFRAMES_BROWSER_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe',userDataDir:resolve(temp,'chrome-social'),args:['--disable-gpu']});
try {
 const page=await browser.newPage();
 await page.setRequestInterception(true);
 page.on('request',r=>/^(file:|data:)/.test(r.url())?r.continue():r.abort());
 const outputs=[];
 for(const [input,width,height,name] of [['capa.html',1600,900,'capa.png'],['social/infografico.svg',1600,2050,'infografico.png'],['social/simbolo.svg',512,512,'simbolo.png']]) {
  await page.setViewport({width,height,deviceScaleFactor:1});
  await page.goto(pathToFileURL(resolve(root,input)).href,{waitUntil:'load'});
  await page.evaluate(async()=>{await document.fonts.ready; await Promise.all([...document.images].map(im=>im.decode().catch(()=>{})));});
  const target=resolve(root,'social',name);
  await page.screenshot({path:target});
  outputs.push({name,width,height});
 }
 await writeFile(resolve(root,'social','exportacao.json'),JSON.stringify(outputs,null,2)+'\n');
 console.log(JSON.stringify(outputs));
} finally {await browser.close();}
