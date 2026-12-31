const find = selector => document.querySelector(selector)
function revealCitation(){
  const article=document.getElementById(location.hash.slice(1))
  const details=article?.querySelector('details')
  if(details){
    details.open=true
    article.scrollIntoView({block:'center'})
  }
}
window.addEventListener('hashchange',revealCitation)
revealCitation()
find('#links a[href="'+location.pathname+'"]')?.setAttribute('aria-current','page')
const menu = find('.menu')
menu.onclick = () => {
  const open = menu.getAttribute('aria-expanded') !== 'true'
  menu.setAttribute('aria-expanded',open)
  find('#links').classList.toggle('visible',open)
}
find('#links').onclick=()=>{if(menu.getAttribute('aria-expanded')==='true') menu.click()}
const zone = 'Asia/Kolkata'
function indiaDate(){
  return new Intl.DateTimeFormat('sv-SE',{timeZone:zone}).format(new Date())
}
const weekday=date=>new Date(date+'T12:00:00Z').getUTCDay()
function schedule(){
  const d=weekday(indiaDate())
  if(find('#today')) find('#today').textContent=d===0?'Closed on Sundays':d===6?'Today · 10 am – 4 pm':'Today · 9 am – 7 pm'
  find('#day').min=indiaDate()
}
schedule()
setInterval(schedule,60000)
document.querySelectorAll('[data-choice]').forEach(b=>b.onclick=()=>{
  document.querySelectorAll('[data-choice]').forEach(item=>item.setAttribute('aria-pressed',item===b))
  document.querySelectorAll('.detail').forEach((panel,i)=>panel.hidden=i!==Number(b.dataset.choice))
})
document.querySelectorAll('[data-chat],[data-question]').forEach(b=>b.onclick=()=>window.openPearl(b.dataset.question))
const dialog=find('dialog'), kind=find('#kind'), date=find('#day')
function estimate(){
  const n=kind.selectedIndex, d=weekday(date.value)
  const problem=!date.value?'Choose a date to check the regular schedule.':
    date.value<indiaDate()?'Choose today or a future date.':
    !d?'Closed on Sundays. Choose another day.':
    n===2 && d!==3?'Children’s appointments run on Wednesdays only.':
    n===1 && d===6?'Saturday first visits are consultation only. Choose a weekday for both services.':''
  const terms=['₹500 consultation · No advance required.','₹1,500 total after the ₹500 consultation credit. Pay ₹300 in advance and ₹1,200 at checkout if both services are completed together.','2–6 pm with Dr Neel Rao. A parent or guardian must attend. Confirm the fee with reception.']
  const draft=find('#draft')
  draft.hidden=Boolean(problem)
  find('#estimate').textContent=problem || terms[n]+' Reception confirms availability and holiday closures.'
  draft.href='mailto:visits@pearl.example?subject=Appointment%20request&body='+encodeURIComponent('Hello Pearl, could you confirm availability for '+kind.value+' on '+date.value+'?')
}
date.oninput=kind.onchange=estimate
document.querySelectorAll('[data-plan]').forEach(b=>b.onclick=()=>{estimate();dialog.showModal()})
find('.close').onclick=()=>dialog.close()
dialog.onclick=e=>{if(e.target===dialog){
 const r=dialog.getBoundingClientRect()
 if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close()
}}
if(!matchMedia('(prefers-reduced-motion: reduce)').matches){
 const observer=new IntersectionObserver(entries=>entries.forEach(e=>{
   if(e.isIntersecting){e.target.classList.add('seen');observer.unobserve(e.target)}
 }))
 document.querySelectorAll('.block,.guide article').forEach(el=>observer.observe(el))
}
