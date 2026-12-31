import {chromium} from 'playwright'
import {readFileSync,writeFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const answers=['pearl-results.json','pearl-repeat.json','pearl-extra.json'].flatMap(file=>JSON.parse(readFileSync(file,'utf8')))
const urls=[...new Set(answers.flatMap(x=>x.sources||[]))]
const browser=await chromium.launch({channel:'chrome'})
const audit=[]
try {
 const p=await browser.newPage({reducedMotion:'reduce'})
 for(const url of urls){
  const {origin,hash,pathname}=new URL(url)
  assert.equal(origin,'http://localhost:8080')
  assert.notEqual(pathname,'/offers/')
  const res=await p.goto(url,{waitUntil:'domcontentloaded'})
  const selector=hash || 'main'
  const target=p.locator(selector)
  const visible=await target.locator('p').first().isVisible()
  audit.push({url,status:res?.status()??(await p.request.get(url)).status(),visible,text:await target.innerText()})
 }
 writeFileSync('pearl-citations.json',JSON.stringify(audit,null,2))
 console.log(audit.length,'distinct targets;',answers.flatMap(x=>x.sources||[]).length,'citations')
 for(const item of audit) if(item.status!==200||!item.visible) console.log('Failed',item.url)
 assert.ok(audit.every(x=>x.status===200&&x.visible))
}finally{await browser.close()}
