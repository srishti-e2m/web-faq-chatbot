// Replay the same inputs against the configured demo and inspect actual pgvector traces.
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs'
import assert from 'node:assert/strict'
const api='http://127.0.0.1:8000'
const authorization='Bearer '+(process.env.ADMIN_TOKEN||'local-demo-only')
const dir='evals/intent-replay'
mkdirSync(dir,{recursive:true})
async function get(path){
 const res=await fetch(api+path,{headers:{authorization}})
 assert.ok(res.ok,'Staff API '+res.status)
 return res.json()
}
const traces=[]
const files=['pearl-results.json','pearl-repeat.json','pearl-extra.json']
for(const file of files){
 const cases=JSON.parse(readFileSync('evals/before-guard/'+file))
 const out=[],ids={}
 for(const {id,question} of cases){
  const started=Date.now()
  const res=await fetch(api+'/chat',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({question,conversation:file==='pearl-repeat.json'?undefined:ids[id]})})
  const {conversation,answer,sources,callback}=await res.json()
  assert.ok(res.ok)
  ids[id]=conversation
  const ms=Date.now()-started
  const turns=(await get('/dashboard')).chats.find(c=>c.conversation===conversation).turns
  const trace=await get('/retrieval/'+turns.at(-1).id)
  assert.ok(trace.generator)
  if(trace.state==='direct'){
    assert.ok(!trace.passages && !sources.length)
    assert.equal(callback,trace.intent==='contact')
  }else if(trace.state!=='service error'){
    assert.equal(trace.dimensions,512)
    assert.equal(trace.sent_ids.length,trace.top_k)
    assert.ok(trace.passages.every((p,i,a)=>!i||a[i-1].score>=p.score))
    assert.deepEqual([...new Set(trace.cited.map(i=>trace.passages[i].url))],sources)
  }
  traces.push({id,question,...trace})
  out.push({id,question,answer,sources,callback,intent:trace.intent,status:res.status,ms})
  writeFileSync(dir+'/'+file,JSON.stringify(out,null,2))
  writeFileSync(dir+'/traces.json',JSON.stringify(traces,null,2))
  console.log(traces.length,id,trace.state,ms)
  if(traces.slice(-3).length===3&&traces.slice(-3).every(t=>t.state==='service error'))throw Error('Provider unavailable')
  await new Promise(r=>setTimeout(r,Math.max(1000,16000-(Date.now()-started))))
 }
}
