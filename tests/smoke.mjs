import assert from 'node:assert/strict'
const site='http://localhost:3000'
async function api(path,body,admin=false,status=200){
  const r=await fetch('http://127.0.0.1:'+(process.env.BACKEND_PORT || '8000')+'/'+path,{
    headers:{'Content-Type':'application/json',Authorization:admin?'Bearer local-demo-only':''},
    method:body?'POST':'GET',body:body?JSON.stringify(body):undefined})
  const data=await r.json()
  assert.equal(r.status,status,JSON.stringify(data).slice(0,160))
  return data
}
assert.equal((await api('health')).pages,10)
await api('dashboard',null,false,401)
await api('crawl',{url:'https://other.example/'},true,400)
for(const url of [site+'/sitemap.xml',site+'/']){
  assert.deepEqual(await api('crawl',{url},true),{pages:10,changed:0})
}
let conversation
for(const [question,path] of [
  ['Saturday hours?','hours'],['How much is a cleaning?','pricing'],['Do you accept insurance?','insurance'],
  ['How do I book an appointment?','booking'],['शनिवार को कितने बजे खुले हैं?','hours'],
  ['What is the price of implants?',null],['Is there a whitening discount?',null],
  ['Write a poem',null],['Do you accept MoonCo insurance?',null],['Do you offer braces?',null]]){
  const result=await api('chat',{question,conversation})
  conversation=result.conversation
  console.log(question,result.source)
  assert.equal(result.source,path?site+'/'+path+'/':null)
  if(path) assert.equal((await fetch(result.source)).status,200)
  else assert.equal(result.callback,false,'Offline mode cannot infer callback intent')
  if(question.startsWith('श')) assert.match(result.answer,/शनिवार/)
}
const lead={conversation,name:'Demo Visitor',phone:'202-555-0114'}
await api('lead',{...lead,phone:'123'},false,422)
await api('lead',lead,false,409)
const d=await api('dashboard',null,true)
assert.equal(d.pages.find(p=>p.expired).chunks,0)
assert.ok(!d.leads.some(l=>l.conversation===conversation))
assert.equal(d.chats.find(c=>c.conversation===conversation).turns.length,10)
console.log('Passed')
