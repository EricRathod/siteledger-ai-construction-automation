const $=id=>document.getElementById(id)
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
let data,selected,timer
function tell(msg){
  $('toast').textContent=msg;$('toast').hidden=false
  clearTimeout(timer);timer=setTimeout(()=>$('toast').hidden=true,5000)
}
async function post(url,body){
  const json=body && !(body instanceof FormData)
  const r=await fetch('/api/'+url,{method:'POST',headers:{'X-Ledger':'review',...(json?{'Content-Type':'application/json'}:{})},body:json?JSON.stringify(body):body})
  const result=await r.json()
  if(!r.ok)throw Error(typeof result.detail==='string'?result.detail:'Check the form values.')
  return result
}
async function run(fn){
  try{
    document.querySelectorAll('button').forEach(b=>b.disabled=true)
    const d=await fn()
    if(d?.id){selected=d.id;$('filter').value='All';$('find').value=''}
    await load()
  }catch(e){tell(e.message)}
  finally{document.querySelectorAll('button').forEach(b=>b.disabled=false)}
}
const flagged=d=>d.status==='Pending'&&d.flags.length
async function load(){
  data=await (await fetch('/api/docs')).json()
  const docs=data.docs
  const stats=[['Documents',docs.length],['Missing or invalid',docs.filter(flagged).length],['Approved',docs.filter(d=>d.status==='Approved').length],['Avg. extraction',docs.length?(docs.reduce((a,d)=>a+d.milliseconds,0)/docs.length).toFixed(2)+' ms':'—']]
  $('stats').innerHTML=stats.map(([label,val])=>'<div class="metric">'+label+'<b>'+val+'</b></div>').join('')
  $('ai').innerHTML=data.ai?'<label><input type="checkbox" id="cloud"> Send full extracted text to Gemini for this upload</label>':'Local extraction • No external AI calls'
  render()
}
function render(){
  const filter=$('filter').value,q=$('find').value.toLowerCase()
  const docs=data.docs.filter(d=>(filter==='All'||filter===d.status||(filter==='Flagged'&&flagged(d)))&&[d.name,...Object.values(d.fields)].join(' ').toLowerCase().includes(q))
  const d=docs.find(x=>x.id===selected)||docs[0]
  selected=d?.id
  $('list').innerHTML=docs.map(x=>`<button class="item ${x===d?'active':''}" data-id="${x.id}"><div class="rowtop">${esc(x.fields.reference||x.name)}<span class="pill ${flagged(x)?'flag':x.status}">${flagged(x)?'Check fields':x.status}</span></div><p>${esc(x.fields.project||'Unnamed project')} · ${esc(x.fields.kind||'Unclassified')}</p></button>`).join('')||'<div class="empty">No matching documents</div>'
  if(!d){$('detail').innerHTML='<h2>'+ (data.docs.length?'Try another filter':'Start a review')+'</h2>'+(data.docs.length?'Clear the search or select All.':'Load the sample register or upload a synthetic construction document.');return}
  const pending=d.status==='Pending'
  const field=(k,label,v,invalid=false)=>`<label class="${['summary','note'].includes(k)?'wide':''}">${label}${invalid?' • Check':''}<${k==='summary'?'textarea rows="2"':'input value="'+esc(v)+'"'} class="${invalid?'invalid':''}" name="${k}" ${pending?'':'disabled'}>${k==='summary'?esc(v)+'</textarea>':''}</label>`
  const labels={project:'Project',reference:'Reference',kind:'Type',owner:'Assigned to',due:'Due date (YYYY-MM-DD)',summary:'Summary'}
  $('detail').innerHTML=`<div class="rowtop"><small>${d.method.toUpperCase()} EXTRACTION</small><span class="pill ${d.status}">${d.status}</span></div><h2>${esc(d.name)}</h2>
  <p class="muted">${pending?'Compare all six fields with the source before approval.':'Reviewed by '+esc(d.events[1].actor)}</p>
  <details open><summary>Source text</summary><pre>${esc(d.text)}</pre></details>
  <form id="review"><div class="fields">${Object.entries(labels).map(([k,l])=>field(k,l,d.fields[k],d.flags.includes(k))).join('')}
  ${pending?field('actor','Reviewer name',''):''}${field('note','Review note (required for rejection)',d.note||'')}</div>
  ${pending?'<p class="muted">Types: RFI, Submittal, Change order, Site report</p><div class="buttons"><button class="primary" value="Approved">Approve record</button><button value="Rejected">Reject</button></div>':''}</form>
  ${d.status==='Approved'?d.stage==='done'?'<p>Published to SharePoint</p>':data.graph?'<button id="publish">Publish to SharePoint'+(data.flow?' + notify flow':'')+'</button>':'<p class="muted">Approved locally • SharePoint disconnected</p>':''}
  <br><details><summary>Activity & original fields</summary>${d.events.map(e=>'<p>'+esc(e.time+' · '+e.actor+' · '+e.event)+'</p>').join('')}<pre>${esc(JSON.stringify(d.original,null,2))}</pre></details>`
  $('review').onsubmit=e=>{
    e.preventDefault()
    const {actor,note,...fields}=Object.fromEntries(new FormData(e.target))
    run(()=>post('docs/'+d.id+'/review',{actor,note,fields,version:d.version,decision:e.submitter.value}))
  }
  if($('publish'))$('publish').onclick=()=>{if(confirm('Send the original and approved metadata to the configured Microsoft destination?'))run(()=>post('docs/'+d.id+'/publish'))}
}
$('list').onclick=e=>{const b=e.target.closest('button');if(b){selected=+b.dataset.id;render()}}
$('filter').onchange=render;$('find').oninput=render
$('demo').onclick=()=>run(()=>post('demo'))
$('open').onclick=()=>$('modal').showModal()
$('cancel').onclick=()=>$('modal').close()
$('upload').onsubmit=e=>{
  e.preventDefault()
  const f=new FormData();f.append('file',$('file').files[0])
  $('modal').close()
  run(()=>post('docs?ai='+!!$('cloud')?.checked,f))
}
$('export').onclick=()=>{
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(data.docs,null,2)],{type:'application/json'}))
  a.download='siteledger-register.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
load().catch(()=>tell('Cannot load the register. Check the local server.'))
