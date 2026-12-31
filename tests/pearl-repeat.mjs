import {writeFileSync,readFileSync} from 'node:fs'
await new Promise(r=>setTimeout(r,60000))
const original=JSON.parse(readFileSync('pearl-results.json','utf8'))
const results=[]
for(const id of ['hindi','credit','hindi','credit','hindi']){
 const question=original.find(q=>q.id===id).question
 const start=Date.now()
 const r=await fetch('http://127.0.0.1:8000/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question})})
 const {answer,sources,callback}=await r.json()
 results.push({id,question,status:r.status,answer,sources,callback,ms:Date.now()-start})
 writeFileSync('pearl-repeat.json',JSON.stringify(results,null,2))
 console.log(answer)
 await new Promise(r=>setTimeout(r,7200))
}
