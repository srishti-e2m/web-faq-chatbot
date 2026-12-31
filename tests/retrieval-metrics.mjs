// Evaluation labels only. The backend never reads this file.
// Each number identifies a turn in replay-rag.mjs. Each path identifies required evidence.
// Path anchors use the actual stored page/section, not text in the generated answer.
import {readFileSync,writeFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const gold={
 1:['pricing/','payment/#section-1','pricing/#section-2'],
 2:['pricing/','pricing/#section-3'],
 3:['pricing/#section-4'],4:['booking/#section-3'],5:['payment/#section-2'],
 6:['hours/','hours/#section-1'],
 7:['services/#section-3','visit/#section-1','hours/#section-2'],
 8:['insurance/#section-1','insurance/#section-2','insurance/#section-3'],
 9:['pricing/','payment/#section-1','pricing/#section-2'],
 10:['services/#section-5','pricing/'],12:['services/#section-2'],
 13:['#section-3','services/#section-3'],14:['services/#section-3'],15:['hours/#section-2'],
 18:['booking/'],19:['visit/#section-2','visit/#section-3'],20:['services/#section-3','hours/#section-2'],
 21:['payment/#section-3'],23:['pricing/'],24:['pricing/'],25:['pricing/#section-1'],
 26:['pricing/','payment/#section-1','pricing/#section-2'],
 32:['pricing/','pricing/#section-3'],33:['pricing/#section-2'],34:['booking/#section-2'],
 35:['pricing/','payment/#section-1','pricing/#section-2'],36:['pricing/#section-4'],
 37:['services/#section-3'],38:['visit/#section-1'],39:['hours/#section-2'],40:['hours/#section-2'],
 41:['insurance/#section-2'],42:['booking/#section-3'],43:['location/#section-2'],44:['pricing/'],
 45:['insurance/#section-1'],48:['services/#section-2'],49:['pricing/#section-1'],50:['services/#section-2']
}
const traces=JSON.parse(readFileSync('traces.json'))
assert.equal(traces.length,51)
const checks=Object.entries(gold).flatMap(([turn,paths])=>{
 const t=traces[turn-1]
 return paths.map(path=>{
  const matches=t.passages?.filter(p=>new URL(p.url).pathname+new URL(p.url).hash==='/'+path) || []
  return {turn:Number(turn),path,rank:matches.length?matches[0].id+1:null,cited:matches.some(p=>t.cited.includes(p.id))}
 })
})
const summary={questions:Object.keys(gold).length,expected:checks.length,
 top3:checks.filter(c=>c.rank&&c.rank<=3).length,top10:checks.filter(c=>c.rank).length,
 cited:checks.filter(c=>c.cited).length,
 complete:Object.keys(gold).filter(t=>checks.filter(c=>c.turn===Number(t)).every(c=>c.rank)).length}
console.log(summary)
console.table(checks.filter(c=>!c.rank||!c.cited))
writeFileSync('recall.json',JSON.stringify({summary,checks},null,2))
