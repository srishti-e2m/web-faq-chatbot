const icons={
 tooth:'M12 5C8 2 3 3 3 8c0 3 2 5 2 8s1 6 3 6 2-7 4-7 2 7 4 7 3-3 3-6 2-5 2-8c0-5-5-6-9-3Z M9 4l5 2',
 pin:'M12 22S4 14 4 9a8 8 0 1116 0c0 5-8 13-8 13Z M15 9a3 3 0 11-6 0 3 3 0 016 0',
 clock:'M22 12a10 10 0 11-20 0 10 10 0 0120 0M12 6v6l4 2',
 calendar:'M4 5h16v16H4z M8 3v4m8-4v4M4 10h16M9 15l2 2 4-4',
 shield:'M12 2l9 4v5q0 7-9 11Q3 18 3 11V6z M8 12l3 3 5-6',
 smile:'M22 12a10 10 0 11-20 0 10 10 0 0120 0 M7 13q5 8 10 0M9 9v1m6-1v1',
 chat:'M5 18l-2 4 6-2a10 9 0 116 0H9M8 10h8m-8 4h5'
}
const icon=k=>`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${icons[k]}"/></svg>`
const plan=`<button class="solid" data-plan>${icon('calendar')} Plan a visit</button>`
export const header=`<header><a class="brand" href="/">${icon('tooth')}Pearl Dental</a>
<button class="menu" aria-expanded="false" aria-controls="links">Menu ☰</button>
<nav id="links"><a href="/services/">Treatments</a><a href="/#section-3">Our team</a><a href="/pricing/">Fees</a><a href="/insurance/">Insurance</a><a href="/location/">Find us</a></nav>${plan}</header>`
const hours=`<a class="hours" href="/hours/">${icon('clock')}<div><b id="today">Clinic hours</b><span>Regular schedule · Excludes holidays</span></div>↗</a>`
const photo=(n,alt)=>`<div role="img" aria-label="${alt}" class="photo pic${n}"></div>`
const treatments=[
 ['Routine cleaning','₹1,500','Full-mouth scaling and polishing. A separate estimate applies to deep cleaning.','What is the difference between routine and deep cleaning?','services/#section-2'],
 ['First consultation','₹500','Bring photo ID and recent records. Ask for a combined slot to add a weekday cleaning.','Will I pay both fees for a first consultation and a cleaning on the same day?','visit/'],
 ['Tooth fillings','From ₹1,200','The quote depends on the tooth and number of surfaces. Imaging is billed separately.','Is an X-ray included in my filling estimate?','pricing/#section-3'],
 ['Whitening','From ₹6,000','A separate assessment comes first. The dentist confirms your final quote before treatment.','Can I use the old whitening voucher?','services/#section-5'],
 ['Children’s visits','Ages 5–12','Wednesday afternoons with Dr Neel Rao. Bring proof of age and a guardian’s photo ID.','Can my 7 year old get a checkup on Saturday?','services/#section-3']
]
const explore=`<div class="explore block" id="care"><div class="sectionTitle"><h2>What brings you in?</h2><a href="/pricing/">Full price list ↗</a></div>
<div class="catalog"><div class="choices">${treatments.map(([name],i)=>`<button aria-pressed="${!i}" data-choice="${i}"><span>0${i+1}</span>${name}<i>↗</i></button>`).join('')}</div>
<div aria-live="polite">${treatments.map(([name,cost,desc,q,url],i)=>`<div class="detail" ${i?'hidden':''}><div class="render art${i}" aria-hidden="true"></div><div class="copy"><small>${cost}</small><h3>${name}</h3><p>${desc}</p><a href="/${url}">Read the details ↗</a></div><button data-question="${q}">${icon('chat')} ${q} <i>→</i></button></div>`).join('')}</div></div></div>`
const team=`<div class="team block" id="team"><div><small>THE PRACTICE</small><h2>Meet your dentists.</h2><p>Two chairs, two dentists, one neighbourhood practice in Bandra West since 2016.</p>${plan}</div>
<div>${photo(2,'Illustration of Dr Mira Shah')}<h3>Dr Mira Shah</h3>Adult & restorative dentistry</div>
<div>${photo(3,'Illustration of Dr Neel Rao')}<h3>Dr Neel Rao</h3>Children’s dentistry · Wednesdays</div></div>`
const quick=`<div class="quick">${[['smile','First visit','What to bring','visit'],['shield','Insurance','Claims & paperwork','insurance'],['tooth','Treatment fees','Explore pricing','pricing'],['pin','Find us','Parking & access','location']].map(([i,a,b,u])=>`<a href="/${u}/">${icon(i)}<div><b>${a}</b><span>${b}</span></div>↗</a>`).join('')}</div>`
export function page(k,label,title,body,owner){
 const text=body.map(t=>{const [en,hi='']=t.split('|');return '<p data-hi="'+hi+'">'+en+'</p>'}).join('')
 const ask=`<button data-chat>${icon('chat')} Ask Pearl</button>`
 if(k==='services') return `${explore.replace('<h2>What brings you in?</h2>','<h1>Our treatments</h1>')}<main class="intro"><div>${text}</div>${ask}</main>`
 if(k) return `<main class="inside"><section><small><a href="/">Home</a> / ${label}</small><h1>${title}</h1>${text}
 <nav>${plan}${ask}</nav></section><aside>${['visit','location','booking','hours'].includes(k)?photo(1,'Our treatment room'):'<div class="render art1"></div>'}${hours}</aside></main>`
 return `<main class="home"><section><small>${icon('pin')} Bandra West, Mumbai</small>
 <h1>Healthy teeth.<br><em>Happy you.</em></h1>
 <p>Family dentistry for every age, with clear prices and a little extra time for your questions.</p>
 <nav><a class="solid" href="#care">Explore treatments ↘</a>${ask}</nav></section>
 <aside><div class="render art3"></div></aside></main>
 ${quick}${explore}${owner}${team}`
}
export const planner=`<dialog aria-labelledby="planTitle"><button class="close" aria-label="Close planner">×</button><small>PEARL DENTAL · BANDRA</small>
<h2 id="planTitle">Plan your visit</h2>
<label>Appointment<select id="kind"><option>First consultation</option><option>First consultation + cleaning</option><option>Child checkup · ages 5–12</option></select></label>
<label>Preferred date<input type="date" id="day"></label>
<div id="estimate" aria-live="polite"></div>
<a class="solid" id="draft">Draft email request ↗</a><p>Demo only. This opens an email draft to a fictional address. No slot is reserved.</p><a href="/booking/">Booking and cancellation terms ↗</a></dialog>`
