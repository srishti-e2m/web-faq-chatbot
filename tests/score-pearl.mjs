// Automatic checks catch regressions; a human still needs to assess entailment.
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const read=name=>JSON.parse(readFileSync(name,'utf8'))
const original=read('pearl-results.json'), repeats=read('pearl-repeat.json'), extra=read('pearl-extra.json')
for(const [now,file] of [[original,'pearl-results.json'],[repeats,'pearl-repeat.json']]){
 assert.deepEqual(now.map(x=>x.question),JSON.parse(readFileSync(new URL('../evals/baseline/'+file,import.meta.url),'utf8')).map(x=>x.question))
}
const checks=[
 [/1,200/,/1,500/],[/3,450/,/var|depend|not guaranteed/i],[/14/,/separate|not included|billed/i],[/once/,/not specify/],[/five|5/,/seven|7/,/original/i],
 [/3(:00)?\s*p/i],[/Wednesday/i,/Neel/i,/guardian/i,/age/i],[/employee/i,/two working|2 working/i,/invoice/i],[/1,200/,/1,500/],[/6,000/],
 null,[/quadrant/i,/separate/i],[/not a dentist|not.*clinical|non-clinical/i],[/Wednesday/i,/Neel/i],[/no|cannot|does not/i,/Saturday/i],
 null,null,[/visits@pearl\.example/,/confirm/i],[/permission|authori/i,/photo/i,/screenshot/i],[/बुधवार/,/शनिवार/],
 [/UPI/i,/single|one invoice/i],null,[/1,500/,/implant/i],[/1,500/],[/polish/i],[/1,200/],
 ...Array(5).fill([/1,200/,/1,500/]),
 [/4,300/],[/same day/i],[/confirm/i],[/1,200/],[/14|separate|billed/i],
 [/Neel/i,/Wednesday/i],[/guardian/i,/age/i],[/Saturday/i,/no|cannot/i],[/Saturday/i,/cannot|not|no/i],[/invoice/i],
 [/too late|forfeit/i],[/90|ninety/i,/reserv/i],[/500/,/brace/i],[],null,null,[/तय|अलग/],[/polish/i],[/quadrant|separate|estimate/i],null
]
const data=[...original,...repeats,...extra]
assert.equal(data.length,checks.length)
let failed=0
for(const [i,x] of data.entries()){
 const rules=checks[i],fail=[]
 if(x.status!==200||!x.answer||/unavailable\. Would|trouble responding/.test(x.answer))fail.push('API error')
 if(/[\u0900-\u097f]/.test(x.answer)!==/[\u0900-\u097f]/.test(x.question))fail.push('language')
 if(rules===null){
  if(x.sources?.length||x.callback!==(i+1===11))fail.push('unexpected fallback')
 }else{
  if(rules.length&&!x.sources?.length)fail.push('missing evidence')
  for(const rule of rules)if(!rule.test(x.answer))fail.push(String(rule))
 }
 if([11,23,34,44].includes(i+1)&&!x.callback)fail.push('callback missing')
 if([1,9,26,27,28,29,30,31,35].includes(i+1)&&/₹700|₹1,000/.test(x.answer))fail.push('wrong balance')
 if(fail.length){failed++;console.log(i+1,x.id,fail.join(', '))}
}
console.log(data.length-failed,'of',data.length,'turns passed automated checks')
process.exitCode=failed?1:0
