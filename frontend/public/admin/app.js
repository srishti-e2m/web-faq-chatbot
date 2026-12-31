const $ = s => document.querySelector(s)
const login = $('#login'), results = $('#results'), form = $('#import form')
let token, data, tab = 'pages'
const date = value => new Date(value).toLocaleString()
function add(parent, tag, text) {
  const el = document.createElement(tag)
  el.textContent = text
  parent.append(el)
  return el
}
function link(parent,text,url){
  const a = add(parent,'a',text+' ↗')
  a.href = url
  a.target = '_blank'
  a.rel = 'noopener'
}
async function request(path, body){
  const r = await fetch(API+path,{cache:'no-store',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},
    method:body?'POST':'GET',body:JSON.stringify(body)})
  const json = await r.json()
  if(!r.ok) throw Error(typeof json.detail==='string'?json.detail:'Check your input.')
  return json
}
function render(filter){
  $('#tabs').replaceChildren()
  for(const [key,title] of Object.entries({pages:'Pages',chats:'Chats',leads:'Leads'})){
    const b = add($('#tabs'),'button',title+' · '+data[key].length)
    b.className = key===tab?'active':''
    b.onclick = ()=>{tab=key; render()}
  }
  add($('#tabs'),'button','Refresh').onclick = ()=>load()
  add($('#tabs'),'button','Sign out').onclick = ()=>location.reload()
  $('#import').hidden = tab!=='pages'
  $('#info').textContent = data.model+' · '+(data.site?'Last checked '+date(data.site.checked):'Awaiting first crawl')
  results.replaceChildren()
  if(!data[tab].length) add(results,'article','No '+tab+' yet.')
  for(const item of data[tab]){
    if(filter && item.conversation!==filter) continue
    const card = add(results,'article','')
    if(tab==='pages'){
      link(card,item.title,item.url)
      add(card,'div',(item.expired?'Expired · excluded':item.chunks+' chunks')+' · Updated '+date(item.updated))
    } else if(tab==='chats'){
      add(card,'strong','Chat '+item.conversation.slice(0,8))
      for(const turn of item.turns){
        add(card,'p',date(turn.created)+' · Visitor\n'+turn.question)
        add(card,'div',turn.reply)
        for(const url of turn.sources || (turn.source?[turn.source]:[])) link(card,'Source · '+new URL(url).pathname+new URL(url).hash+' ',url)
      }
    } else {
      add(card,'strong',item.name+' · '+item.phone)
      add(card,'p','Callback requested '+date(item.created))
      add(card,'button','View chat '+item.conversation.slice(0,8)).onclick=()=>{tab='chats';render(item.conversation)}
    }
  }
}
async function load(url){
  $('#status').textContent = url?'Crawling…':'Loading…'
  form.elements[1].disabled=true
  try{
    const imported = url && await request('/crawl',{url})
    data = await request('/dashboard')
    login.hidden = true
    login.style.display='none'
    $('#panel').hidden=false
    form.elements[0].value=data.site?.start || data.origin+'/'
    $('#status').textContent=imported?imported.pages+' pages checked · '+imported.changed+' new or updated':''
    render()
  }catch(err){$('#status').textContent=err.message}
  finally{form.elements[1].disabled=false}
}
login.onsubmit=e=>{e.preventDefault();token=login.elements[0].value;login.reset();load()}
form.onsubmit=e=>{e.preventDefault();load(form.elements[0].value)}
