(() => {
  const script = document.currentScript
  const api = script.dataset.api || new URL(script.src).origin
  const host = document.createElement('div')
  document.body.append(host)
  const root = host.attachShadow({mode:'open'})
  root.innerHTML = `<style>
    :host{all:initial;position:fixed;bottom:20px;right:20px;z-index:2147483000;font:15px/1.5 system-ui;color:#143d38}
    *{box-sizing:border-box}button,input{font:inherit;border:none;border-radius:14px;padding:10px 13px}
    button{background:#12584f;color:white;cursor:pointer}button:disabled{opacity:.55}
    #launch{border-radius:40px;padding:15px 23px;box-shadow:0 6px 25px #163c3730}
    @media(max-width:760px){#launch{font-size:14px;padding:11px 16px}}
    section{background:#f7f9f6;border-radius:24px;width:min(360px,calc(100vw - 40px));height:min(535px,calc(100dvh - 40px));box-shadow:0 16px 60px #143d3838;border:1px solid #143d3815;overflow:hidden}
    section:not([hidden]){display:flex;flex-direction:column}
    header{display:flex;align-items:center;gap:12px;background:#12584f;color:white;padding:17px}
    header b{font-size:17px}header span{background:#dcf4ae;color:#12584f;border-radius:50%;width:43px;text-align:center;font-size:28px}
    header button{margin-left:auto;font-size:22px;padding:4px}
    article{overflow:auto;flex:1;padding:16px;overflow-wrap:anywhere}
    p{margin:0 0 12px;background:white;padding:12px 14px;border-radius:4px 17px 17px;max-width:94%}
    .user{background:#dff4c1;margin-left:auto;width:fit-content;border-radius:17px 4px 17px 17px}
    a{display:block;color:#126459;margin-top:7px;font-weight:600}
    article>button{font-size:13px;border-radius:25px;margin:0 4px 6px 0;background:none;color:#12584f;border:1px solid #aacbc3}
    input{min-width:0;width:100%;background:white;color:#123f39}form{display:flex;gap:6px;padding:9px;background:white;border-radius:16px;margin:10px}
    article form{flex-direction:column;margin:0 0 10px;background:#e8efe9}
    footer{font-size:11px;text-align:center;padding:0 6px 10px}
    </style>
    <button id="launch">✳ &nbsp; Ask Pearl</button>
    <section hidden aria-label="Pearl Dental chat"><header><span>✳</span><div><b>Pearl</b><br><small>Clinic assistant · English / हिन्दी</small></div><button aria-label="Close chat">×</button></header>
    <article aria-live="polite"></article>
    <form id="ask"><input aria-label="Question" maxlength="400" placeholder="Ask a question…" required><button aria-label="Send">➜</button></form>
    <footer>Demo · Chats are saved. Please omit medical details.</footer></section>`
  const $ = selector => root.querySelector(selector)
  const log = $('article'), ask = $('#ask')
  let conversation, pending = false, saved = false
  const inline = document.querySelector('[data-chat]')
  let inlineVisible = false
  if(inline) new IntersectionObserver(([entry])=>{
    inlineVisible = entry.isIntersecting
    $('#launch').hidden = inlineVisible || !$('section').hidden
  }).observe(inline)
  function show(open) {
    $('section').hidden = !open
    $('#launch').hidden = open || inlineVisible
  }
  window.openPearl = question => {
    show(true)
    if(question) send(question)
    else ask.elements[0].focus()
  }
  $('#launch').onclick = () => window.openPearl()
  $('header button').onclick = () => show(false)
  if(script.dataset.open === 'true' && innerWidth >= 1150) show(true)
  function bubble(text, user=false) {
    const p = document.createElement('p')
    p.textContent = text
    if(user) p.className = 'user'
    log.append(p)
    log.scrollTop = log.scrollHeight
    return p
  }
  async function post(path, data) {
    const r = await fetch(api+path, {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
    const result = await r.json()
    if(!r.ok) throw Error(typeof result.detail==='string'?result.detail:'Please check the fields.')
    return result
  }
  function callback(hindi) {
    if(saved || $('article form')) return
    const f = document.createElement('form')
    f.innerHTML = `<input required maxlength="80" aria-label="Name" placeholder="${hindi?'नाम':'Your name'}">
      <input required type="tel" maxlength="25" aria-label="Phone" placeholder="${hindi?'फ़ोन नंबर':'Phone number'}">
      <small>${hindi?'केवल डेमो के लिए काल्पनिक विवरण दें।':'Demo only. Use fictional details. No call will be made.'}</small>
      <button>${hindi?'अनुरोध भेजें':'Request callback'}</button>`
    log.append(f)
    f.onsubmit = async e => {
      e.preventDefault()
      f.elements[2].disabled = true
      try {
        await post('/lead',{conversation,name:f.elements[0].value,phone:f.elements[1].value})
        saved = true
        f.remove()
        bubble(hindi?'अनुरोध दर्ज किया गया।':'Thank you. Your callback request has been saved.')
      } catch(err) { bubble(err.message); f.elements[2].disabled = false }
    }
  }
  async function send(question) {
    if(pending || !question.trim()) return
    pending = true
    ask.reset()
    ask.elements[1].disabled = true
    log.querySelectorAll(':scope > button').forEach(b=>b.remove())
    bubble(question,true)
    const p = bubble('Thinking…')
    try {
      const r = await post('/chat',{question,conversation})
      conversation = r.conversation
      p.textContent = r.answer
      for(const url of r.sources){
        const a = document.createElement('a')
        a.href = url
        a.target = '_blank'
        a.rel = 'noopener'
        a.textContent = 'View source · '+(a.pathname.split('/')[1] || 'home')+a.hash.replace('#section-', ' §')+' ↗'
        p.append(a)
      }
      if(r.callback) callback(/[ऀ-ॿ]/.test(question))
    } catch(err) { p.textContent = err.message }
    pending = false
    ask.elements[1].disabled = false
    log.scrollTop = log.scrollHeight
  }
  ask.onsubmit = e => { e.preventDefault(); send(ask.elements[0].value) }
  bubble("Hi! I’m Pearl. I can help you plan a visit, check fees or find the right clinic page.")
  for(const q of ['Saturday hours?', 'How much is a cleaning?', 'Do you accept insurance?']){
    const b = document.createElement('button')
    b.textContent = q
    b.onclick = () => send(q)
    log.append(b)
  }
})()
