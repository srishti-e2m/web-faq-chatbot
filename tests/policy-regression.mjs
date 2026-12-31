// Verify the observable retrieval contract. Offline mode must be labelled explicitly.
import assert from 'node:assert/strict'
const api='http://127.0.0.1:'+(process.env.BACKEND_PORT||8000)
async function get(path,auth=true){
 const response=await fetch(api+path,{headers:{Authorization:auth?'Bearer local-demo-only':''}})
 if(!auth){assert.equal(response.status,401);return}
 assert.ok(response.ok)
 return response.json()
}
const response=await fetch(api+'/chat',{method:'POST',headers:{'Content-Type':'application/json'},
 body:JSON.stringify({question:'Saturday hours?'})})
const data=await response.json()
assert.ok(data.source)
assert.ok(!('retrieval' in data))
const dashboard=await get('/dashboard')
const msg=dashboard.chats.find(c=>c.conversation===data.conversation).turns[0]
assert.ok(msg.has_trace)
assert.ok(!('retrieval' in msg))
await get('/retrieval/'+msg.id,false)
const trace=await get('/retrieval/'+msg.id)
assert.equal(trace.metric,'cosine')
assert.equal(trace.dimensions,512)
assert.equal(trace.passages.length,10)
assert.ok(trace.passages.every((p,i,a)=>!i||a[i-1].score>=p.score))
assert.ok(trace.cited.every(i=>data.sources.includes(trace.passages[i].url)))
if(trace.generator)assert.deepEqual(trace.sent_ids,trace.passages.map(p=>p.id))
else assert.equal(trace.state,'offline extract')
console.log('Retrieval ordering, source mapping and staff trace passed')
