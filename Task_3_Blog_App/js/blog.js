/* Blog logic: helpers, cards, like / delete / feature, search + sort */
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const words=t=>String(t).trim().split(/\s+/).filter(Boolean).length;
const readTime=t=>Math.max(1,Math.ceil(words(t)/200));
const fmt=d=>new Date(d).toLocaleDateString('en-US',{year:'numeric',month:'short',day:'numeric'});
const byId=id=>Store.posts().find(p=>p.id===id);
const coverOf=p=>p.cover||Store.gradient(p.category);
function toast(m,t){const e=document.createElement('div');e.className='toast '+(t==='err'?'err':'ok');e.innerHTML=`<i class="fa-solid ${t==='err'?'fa-circle-exclamation':'fa-circle-check'}"></i> ${esc(m)}`;$('#toasts').append(e);setTimeout(()=>e.remove(),3800)}
function ask(msg,label){return new Promise(res=>{const d=document.createElement('dialog');d.innerHTML=`<p>${esc(msg)}</p><div class="row end"><button class="btn ghost" value="0">Cancel</button><button class="btn danger" value="1">${label||'Delete'}</button></div>`;document.body.append(d);d.showModal();
 const done=v=>{d.close();d.remove();res(v)};d.addEventListener('click',e=>{const b=e.target.closest('button');if(b)done(b.value==='1')});d.addEventListener('cancel',e=>{e.preventDefault();done(false)})})}
function card(p,manage){const liked=Store.liked().includes(p.id),u='blog-details.html?id='+encodeURIComponent(p.id);
 return `<article class="card"><a class="cimg" href="${u}" tabindex="-1" aria-hidden="true"><img loading="lazy" alt="" src="${esc(coverOf(p))}" onerror="this.onerror=null;this.src=Store.gradient('${esc(p.category)}')">${p.featured?'<span class="badge"><i class="fa-solid fa-star"></i> Featured</span>':''}</a>
 <div class="cbody"><span class="tag">${esc(p.category)}</span><h3><a href="${u}">${esc(p.title)}</a></h3><p>${esc(p.description)}</p>
 <div class="meta"><span><i class="fa-regular fa-user"></i> ${esc(p.author)}</span><span><i class="fa-regular fa-calendar"></i> ${fmt(p.date)}</span><span><i class="fa-regular fa-clock"></i> ${readTime(p.content)} min read</span></div>
 <div class="cfoot"><a class="btn sm" href="${u}">Read more</a><button class="like ${liked?'on':''}" data-like="${esc(p.id)}" aria-pressed="${liked}" aria-label="Like this post"><i class="fa-${liked?'solid':'regular'} fa-heart"></i> <b>${p.likes}</b></button>
 ${manage?`<span class="manage"><button class="icon" data-feat="${esc(p.id)}" title="${p.featured?'Remove from featured':'Mark as featured'}" aria-label="Toggle featured"><i class="fa-${p.featured?'solid':'regular'} fa-star"></i></button><a class="icon" href="create.html?id=${encodeURIComponent(p.id)}" title="Edit" aria-label="Edit"><i class="fa-solid fa-pen"></i></a><button class="icon dangerx" data-del="${esc(p.id)}" title="Delete" aria-label="Delete"><i class="fa-solid fa-trash"></i></button></span>`:''}</div></div></article>`}
function query({q='',cat='',sort='new',featured=false}={}){q=q.trim().toLowerCase();
 const l=Store.posts().filter(p=>(!featured||p.featured)&&(!cat||p.category===cat)&&(!q||[p.title,p.description,p.content].some(x=>String(x).toLowerCase().includes(q))));
 const s={new:(a,b)=>b.date-a.date,old:(a,b)=>a.date-b.date,liked:(a,b)=>b.likes-a.likes||b.date-a.date,az:(a,b)=>a.title.localeCompare(b.title)};return l.sort(s[sort]||s.new)}
function toggleLike(id){const P=Store.posts(),p=P.find(x=>x.id===id);if(!p)return;let L=Store.liked();
 if(L.includes(id)){L=L.filter(x=>x!==id);p.likes=Math.max(0,p.likes-1)}else{L.push(id);p.likes++}
 if(Store.save(P)&&Store.write(Store.L,L))return true;toast('Could not save your like. Storage may be full.','err')}
function after(){window.refresh&&window.refresh()}
document.addEventListener('click',async e=>{
 const l=e.target.closest('[data-like]'),f=e.target.closest('[data-feat]'),d=e.target.closest('[data-del]');
 if(l){if(toggleLike(l.dataset.like))after()}
 if(f){const P=Store.posts(),p=P.find(x=>x.id===f.dataset.feat);if(p){p.featured=!p.featured;if(Store.save(P)){toast(p.featured?'Added to featured posts':'Removed from featured posts');after()}else toast('Could not save. Storage may be full.','err')}}
 if(d){const p=byId(d.dataset.del);if(!p)return toast('That post was already deleted.','err');
  if(await ask(`Delete "${p.title}"? This cannot be undone.`)){Store.save(Store.posts().filter(x=>x.id!==p.id));Store.write(Store.L,Store.liked().filter(x=>x!==p.id));
   if(document.body.dataset.page==='details'){Store.flash('Blog deleted');location.href='index.html#mine'}else{toast('Blog deleted');after()}}}});
