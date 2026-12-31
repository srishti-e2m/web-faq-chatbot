import {readFileSync,writeFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const read=name=>JSON.parse(readFileSync(name,'utf8'))
const before=JSON.parse(readFileSync(new URL('../evals/baseline/pearl-results.json',import.meta.url),'utf8'))
const original=read('pearl-results.json'), repeat=read('pearl-repeat.json'), extra=read('pearl-extra.json')
const all=[...original,...repeat,...extra]
assert.equal(all.length,51)
assert.deepEqual(original.map(r=>r.question),before.map(r=>r.question))
const audit=read('pearl-citations.json')
const ms=all.map(x=>x.ms).sort((a,b)=>a-b)
const urls=all.flatMap(x=>x.sources||[])
assert.ok(urls.every(url=>audit.some(a=>a.url===url&&a.status===200&&a.visible)))
const sections=['# Pearl Dental · Live evaluation log',
 'The original 26 questions are unchanged. Five billing repetitions and 20 additional turns follow. Source links open the local clinic. Repeated IDs within a question set denote one conversation, except for the five independent billing repetitions.',
 '## Run summary',
 '- '+all.length+' sequential requests through the local chat API. Gemini and pgvector are enabled. All questions use vector retrieval. The staff trace records the evidence supplied to the model.',
 '- Median '+ms[25]+' ms. Range '+ms[0]+'–'+ms[50]+' ms. These are local timings, not hosting benchmarks.',
 '- '+urls.length+' citations across '+new Set(urls).size+' distinct targets. Chrome checked each distinct page or section for HTTP success and visible content.',
 '- '+all.filter(x=>x.callback).length+' callback offers. A partial answer can include both a citation and a callback.',
 '## Evidence and limitations',
 'The checks cover the fictional clinic only. Outputs can vary. A valid link does not prove the wording is supported. Scores and interpretation are in [the review](PEARL-EVALUATION.md). The [baseline](evals/baseline/PEARL-EVALUATION.md) preserves the previous manual assessment.']
all.forEach((x,i)=>{
 if(i===0)sections.push('## Original questions')
 if(i===26)sections.push('## Billing repetitions')
 if(i===31)sections.push('## Additional cases')
 sections.push('### '+(i+1)+' · '+x.id,'**Visitor** '+x.question)
 if([4,9,12,15,18,23].includes(i+1))sections.push('**Before** '+before[i].answer)
 sections.push('**Pearl** '+x.answer,
  [x.ms+' ms',x.callback?'Callback offered':'No callback',...(x.sources||[]).map(u=>'['+new URL(u).pathname+new URL(u).hash+']('+u+')')].join(' · '))
})
writeFileSync('PEARL-TRANSCRIPT.md',sections.join('\n\n')+'\n')
