import fs from 'node:fs'
const dir='evals/rag-live/'
const rows=JSON.parse(fs.readFileSync(dir+'traces.json'))
const out=[]
for(const n of [4,5,33,34,35,1,2,9,18,23]){
 const question=rows[n-1].question
 const r=await fetch('http://127.0.0.1:8000/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question})})
 const {answer,sources,callback}=await r.json()
 out.push({n,question,answer,sources,callback})
 console.log(n,answer,callback)
 fs.writeFileSync(dir+'reviewed.json',JSON.stringify(out,null,2))
 await new Promise(r=>setTimeout(r,9000))
}
