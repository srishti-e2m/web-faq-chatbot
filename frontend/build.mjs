import {header,page,planner} from './experience.mjs'
import {cpSync,mkdirSync,writeFileSync} from 'node:fs'
import {guide} from './guide.mjs'
const pages = {
  '':['Home','A little more room to smile.','Pearl Dental is a family dental clinic in Bandra West, Mumbai. Explore treatments, plan a visit or ask Pearl a question.'],
  hours:['Hours','Opening hours','Monday to Friday we open at 9 am and close at 7 pm. Saturday hours are 10 am to 4 pm. We are closed on Sundays and public holidays.|सोमवार से शुक्रवार सुबह 9 से शाम 7 बजे तक और शनिवार सुबह 10 से शाम 4 बजे तक खुले हैं। रविवार और सार्वजनिक छुट्टियों पर बंद हैं।'],
  pricing:['Pricing','Treatment prices','A dental cleaning costs ₹1,500. A first consultation costs ₹500. A tooth filling starts at ₹1,200.|दाँतों की सफाई ₹1,500 की है। पहली जाँच ₹500 की है। फिलिंग ₹1,200 से शुरू होती है।','Teeth whitening starts at ₹6,000. We confirm the final price before treatment.|दाँतों की सफेदी ₹6,000 से शुरू होती है। इलाज से पहले कीमत बताई जाती है।'],
  insurance:['Insurance','Using insurance','We accept reimbursement claims for dental insurance. Pay at the clinic and request an itemised invoice for your insurer. Cashless billing is unavailable.|बीमा के लिए पहले क्लिनिक में भुगतान करें और बीमा कंपनी के लिए बिल लें। कैशलेस सुविधा उपलब्ध नहीं है।'],
  booking:['Book a visit','Book an appointment','To book, reschedule or cancel an appointment, email visits@pearl.example with your preferred date and time. Your booking is confirmed when reception replies.|अपॉइंटमेंट बुक करने या बदलने के लिए तारीख और समय visits@pearl.example पर भेजें। रिसेप्शन के जवाब से बुकिंग पक्की होगी।'],
  services:['Services','Care for every smile','Our services include routine exams, dental cleaning, tooth fillings and teeth whitening for adults. Children aged five and up can visit for checkups.|हम जाँच, सफाई, फिलिंग और दाँतों की सफेदी करते हैं। पाँच साल और उससे बड़े बच्चों की जाँच होती है।'],
  visit:['First visit','Your first visit','Bring photo ID, recent dental records and your insurance card to your first visit. Arrive 15 minutes early for registration.|पहली बार फोटो पहचान पत्र, पुराने रिकॉर्ड और बीमा कार्ड लाएँ। 15 मिनट पहले आएँ।'],
  location:['Location','Find the clinic','Our address is 12 Pearl Lane, Bandra West, Mumbai. Visitor parking is available behind the building. The entrance has a ramp and a lift.|पता 12 पर्ल लेन, बांद्रा वेस्ट, मुंबई है। पीछे पार्किंग है। प्रवेश पर रैंप और लिफ्ट हैं।'],
  payment:['Payments','Payment options','We accept UPI, cash, debit cards and credit cards. Payment is due at the end of your appointment.|हम यूपीआई, नकद, डेबिट और क्रेडिट कार्ड स्वीकार करते हैं। विज़िट के बाद भुगतान करें।'],
  offers:['Offers','Expired offers','Expired on 31 December 2023. Our old 50% whitening discount is no longer valid. See pricing for current fees.']
}
const api= new URL(process.env.API_URL || 'http://localhost:8000').origin
cpSync('public','dist',{recursive:true})
writeFileSync('dist/config.js','window.API='+JSON.stringify(api))
const link=k=>'<a href="/'+(k?k+'/':'')+'">'+pages[k][0]+'</a>'
for(const [k,[label,title,...body]] of Object.entries(pages)){
  const owner = k ? "" : `<article class="owner block" id="section-3"><img src="/owner.png" alt="Pearl Dental clinic owner" loading="lazy"><div><small>BEHIND PEARL DENTAL</small><h2>Meet the owner.</h2><p>${guide[k][2][1]}</p><a href="#team">Meet the dentists ↑</a></div></article>`
  mkdirSync('dist/'+k,{recursive:true})
  writeFileSync('dist/'+k+'/index.html',`<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>${label} · Pearl Dental</title>
  ${k==='offers'?'<meta name="faq-status" content="expired">':''}
  <link rel="stylesheet" href="/style.css">
  <link rel="stylesheet" href="/experience.css"><body class="page-${k||'home'}">${header}${page(k,label,title,body)}
  <div class="guide"><div><small>Patient guide</small><h2>Good to know</h2><p>Need help with a specific question?</p><button onclick="window.openPearl()">Ask Pearl ↗</button></div><div>${guide[k].slice(0,k?undefined:2).map(([heading,body,...related],i)=>`<article id="section-${i+1}"><details ${!i?'open':''}><summary>${heading}</summary><p>${body}</p><nav>${related.map(link).join('')}</nav></details></article>`).join('')}</div></div>
  ${owner}
  <footer><strong>Plan your visit</strong><nav>${Object.keys(pages).map(link).join('')}</nav>Fictional clinic · Patient, dentist and interior images generated with AI · Demo only · <a href="/admin/">Staff dashboard ↗</a></footer>
  <script src="/widget.js" data-api="${api}" ></script>${planner}<script src="/experience.js"></script></body></html>`)
}
writeFileSync('dist/sitemap.xml','<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+Object.keys(pages).map(k=>'<url><loc>'+new URL('/'+(k?k+'/':''),process.env.SITE_URL||'http://localhost:3000')+'</loc></url>').join('')+'</urlset>')
