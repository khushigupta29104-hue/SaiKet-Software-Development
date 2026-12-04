/* App shell: navigation, theme, routing, page logic */
const PAGE=document.body.dataset.page,VIEWS=['home','explore','mine','featured','dashboard','about'];
const NAV=[['home','index.html#home','fa-house','Home'],['explore','index.html#explore','fa-compass','Explore'],['create','create.html','fa-pen-nib','Create'],['mine','index.html#mine','fa-folder-open','My Blogs'],['featured','index.html#featured','fa-star','Featured'],['dashboard','index.html#dashboard','fa-chart-simple','Dashboard'],['about','index.html#about','fa-circle-info','About']];
function currentView(){const h=(location.hash||'#home').slice(1);return VIEWS.includes(h)?h:'home'}
function buildNav(){const act=PAGE==='index'?currentView():PAGE==='create'?'create':'explore';
 $('#nav').innerHTML=`<div class="wrap navin"><a class="brand" href="index.html#home"><i class="fa-solid fa-feather-pointed"></i> Inkwell</a><button class="burger" id="burger" aria-label="Menu" aria-expanded="false"><i class="fa-solid fa-bars"></i></button>
 <nav id="menu" aria-label="Main">${NAV.map(n=>`<a href="${n[1]}" class="${n[0]===act?'on':''}"><i class="fa-solid ${n[2]}"></i> ${n[3]}</a>`).join('')}</nav>
 <button class="icon theme" id="theme" aria-label="Toggle dark mode"><i class="fa-solid"></i></button></div>`;
 const setT=t=>{document.documentElement.dataset.theme=t;$('#theme i').className='fa-solid '+(t==='dark'?'fa-sun':'fa-moon')};setT(document.documentElement.dataset.theme==='dark'?'dark':'light');
 $('#theme').onclick=()=>{const t=document.documentElement.dataset.theme==='dark'?'light':'dark';setT(t);Store.write(Store.T,t)};
 $('#burger').onclick=()=>{const o=$('#menu').classList.toggle('open');$('#burger').setAttribute('aria-expanded',o)};
 $('#menu').onclick=e=>{if(e.target.closest('a'))$('#menu').classList.remove('open')}}
buildNav();
try{const f=JSON.parse(sessionStorage.getItem('flash'));if(f){sessionStorage.removeItem('flash');toast(f[0],f[1])}}catch(e){}

/* ---------- Listings (Explore / My Blogs / Featured) ---------- */
const L={};
function mountList(key,opts){const root=$(`#s-${key} .list`);
 root.innerHTML=`<div class="toolbar"><label class="search"><i class="fa-solid fa-magnifying-glass"></i><input type="search" placeholder="Search title, description or content" aria-label="Search"></label>
 <select class="cat" aria-label="Filter by category"><option value="">All categories</option>${CATS.map(c=>`<option>${c}</option>`).join('')}</select>
 <select class="sort" aria-label="Sort"><option value="new">Latest first</option><option value="old">Oldest first</option><option value="liked">Most liked</option><option value="az">Alphabetical</option></select></div><p class="count" aria-live="polite"></p><div class="grid"></div>`;
 const st={q:'',cat:'',sort:'new'},qi=$('input',root),ci=$('.cat',root),si=$('.sort',root),grid=$('.grid',root);
 function render(){const items=query({...st,featured:!!opts.featured});$('.count',root).textContent=`${items.length} ${items.length===1?'post':'posts'}`;
  grid.innerHTML=items.length?items.map(p=>card(p,opts.manage)).join(''):(st.q||st.cat)?`<div class="empty"><i class="fa-regular fa-face-frown"></i><h3>No blogs found</h3><p>Nothing matches your search or category. Try different words.</p><button class="btn ghost" data-clear>Clear filters</button></div>`:`<div class="empty"><i class="fa-regular fa-note-sticky"></i><h3>${opts.empty}</h3><a class="btn" href="${opts.featured?'#mine':'create.html'}">${opts.featured?'Go to My Blogs':'Write a blog'}</a></div>`}
 qi.oninput=()=>{st.q=qi.value;render()};ci.onchange=()=>{st.cat=ci.value;render()};si.onchange=()=>{st.sort=si.value;render()};
 grid.onclick=e=>{if(e.target.closest('[data-clear]')){st.q=st.cat='';qi.value=ci.value='';render()}};
 L[key]={render,set(o){Object.assign(st,o);qi.value=st.q;ci.value=st.cat;si.value=st.sort}}}

if(PAGE==='index'){
 mountList('explore',{manage:false,empty:'No blogs yet'});mountList('mine',{manage:true,empty:'You have no blogs yet'});mountList('featured',{manage:true,featured:true,empty:'No featured posts yet. Star a post in My Blogs to feature it.'});
 $('#chips').innerHTML=CATS.map(c=>`<button class="chip" data-cat="${c}">${c}</button>`).join('');
 const go=(o)=>{L.explore.set({q:'',cat:'',...o});if(location.hash==='#explore')route();else location.hash='#explore'};
 $('#chips').onclick=e=>{const b=e.target.closest('[data-cat]');if(b)go({cat:b.dataset.cat})};
 $('#heroSearch').onsubmit=e=>{e.preventDefault();go({q:$('#heroQ').value})};
 const home=()=>{const f=query({featured:true,sort:'liked'}).slice(0,3),l=query({sort:'new'}).slice(0,6);
  $('#homeFeat').innerHTML=f.length?f.map(p=>card(p)).join(''):'<div class="empty"><i class="fa-regular fa-star"></i><h3>No featured posts yet</h3><a class="btn" href="#mine">Feature a post</a></div>';
  $('#homeLatest').innerHTML=l.length?l.map(p=>card(p)).join(''):'<div class="empty"><h3>No blogs yet</h3><a class="btn" href="create.html">Write a blog</a></div>'};
 window.refresh=()=>{const v=currentView();({home,explore:()=>L.explore.render(),mine:()=>L.mine.render(),featured:()=>L.featured.render(),dashboard:()=>renderDashboard($('#dash')),about(){}})[v]()};
 function route(){const v=currentView();VIEWS.forEach(x=>$('#s-'+x).hidden=x!==v);buildNav();window.scrollTo(0,0);window.refresh()}
 window.addEventListener('hashchange',route);route();
}

/* ---------- Blog details ---------- */
if(PAGE==='details'){
 window.refresh=()=>{const p=byId(new URLSearchParams(location.search).get('id')||''),el=$('#post');
  if(!p){el.innerHTML='<div class="empty"><i class="fa-regular fa-face-frown"></i><h3>This blog could not be found</h3><p>It may have been deleted.</p><a class="btn" href="index.html#explore">Back to Explore</a></div>';return}
  document.title=p.title+' – Inkwell';const liked=Store.liked().includes(p.id);
  const rel=Store.posts().filter(x=>x.category===p.category&&x.id!==p.id).slice(0,3);
  el.innerHTML=`<a class="link" href="index.html#explore"><i class="fa-solid fa-arrow-left"></i> All blogs</a><article class="full"><span class="tag">${esc(p.category)}</span><h1>${esc(p.title)}</h1><p class="lead">${esc(p.description)}</p>
  <div class="meta"><span><i class="fa-regular fa-user"></i> ${esc(p.author)}</span><span><i class="fa-regular fa-calendar"></i> ${fmt(p.date)}</span><span><i class="fa-regular fa-clock"></i> ${readTime(p.content)} min read</span></div>
  <img class="hero-img" alt="Cover for ${esc(p.title)}" src="${esc(coverOf(p))}" onerror="this.onerror=null;this.src=Store.gradient('${esc(p.category)}')">
  <div class="body">${esc(p.content).split(/\n{2,}/).map(x=>`<p>${x.replace(/\n/g,'<br>')}</p>`).join('')}</div>
  <div class="row actions"><button class="like ${liked?'on':''}" data-like="${esc(p.id)}" aria-pressed="${liked}"><i class="fa-${liked?'solid':'regular'} fa-heart"></i> <b>${p.likes}</b> likes</button>
  <button class="btn ghost sm" data-feat="${esc(p.id)}"><i class="fa-${p.featured?'solid':'regular'} fa-star"></i> ${p.featured?'Unfeature':'Feature'}</button><a class="btn ghost sm" href="create.html?id=${encodeURIComponent(p.id)}"><i class="fa-solid fa-pen"></i> Edit</a><button class="btn danger sm" data-del="${esc(p.id)}"><i class="fa-solid fa-trash"></i> Delete</button></div></article>
  ${rel.length?`<div class="sechead"><h2>More in ${esc(p.category)}</h2></div><div class="grid">${rel.map(x=>card(x)).join('')}</div>`:''}`};
 window.refresh();
}

/* ---------- Create / Edit ---------- */
if(PAGE==='create'){
 const id=new URLSearchParams(location.search).get('id'),edit=id?byId(id):null,g=x=>$('#'+x);let cover=edit?edit.cover:'';
 if(id&&!edit)toast('That blog no longer exists, so you are starting a new one.','err');
 CATS.forEach(c=>g('category').insertAdjacentHTML('beforeend',`<option>${c}</option>`));
 const showCover=()=>{g('cvprev').innerHTML=cover?`<img alt="Cover preview" src="${esc(cover)}">`:'<span>No cover yet. A colour cover will be used.</span>';g('rm').hidden=!cover};
 const setErr=(k,m)=>{const s=$(`.err[data-for="${k}"]`);if(s)s.textContent=m||'';const i=g(k);if(i)i.setAttribute('aria-invalid',!!m)};
 if(edit){g('formTitle').textContent='Edit blog';g('publish').innerHTML='<i class="fa-solid fa-floppy-disk"></i> Save changes';document.title='Edit blog – Inkwell';
  ['title','content','category','author'].forEach(k=>g(k).value=edit[k]);g('desc').value=edit.description;g('featured').checked=edit.featured;if(/^https?:/.test(cover))g('url').value=cover}
 const count=()=>g('count').textContent=words(g('content').value)+' words · about '+readTime(g('content').value)+' min read';g('content').oninput=count;count();showCover();
 g('file').onchange=async()=>{const f=g('file').files[0];if(!f)return;setErr('cover');
  try{cover=await Store.compress(f);g('url').value='';showCover();toast('Image added and compressed')}catch(e){setErr('cover',e.message);g('file').value=''}};
 g('url').onchange=async()=>{const u=g('url').value.trim();setErr('cover');if(!u)return;
  if(!/^https?:\/\/\S+$/i.test(u))return setErr('cover','Enter a full image link starting with http:// or https://');
  if(await Store.checkImg(u)){cover=u;g('file').value='';showCover()}else setErr('cover','That link did not load as an image. Check the address.')};
 g('rm').onclick=()=>{cover='';g('url').value='';g('file').value='';setErr('cover');showCover()};
 const data=()=>({title:g('title').value.trim(),description:g('desc').value.trim(),content:g('content').value.trim(),category:g('category').value,author:g('author').value.trim()});
 function validate(d){const e={};if(d.title.length<5)e.title='Enter a title of at least 5 characters.';
  else if(Store.posts().some(p=>p.id!==(edit&&edit.id)&&p.title.toLowerCase()===d.title.toLowerCase()))e.title='A blog with this title already exists. Choose another.';
  if(d.description.length<10)e.desc='Add a short description of at least 10 characters.';if(!d.category)e.category='Choose a category.';
  if(d.author.length<2)e.author='Enter the author name.';if(words(d.content)<20)e.content='Write at least 20 words of content.';
  ['title','desc','category','author','content'].forEach(k=>setErr(k,e[k]));const first=Object.keys(e)[0];if(first)g(first).focus();return !first}
 g('preview').onclick=()=>{const d=data();const dlg=document.createElement('dialog');dlg.className='wide';
  dlg.innerHTML=`<article class="full"><span class="tag">${esc(d.category||'Uncategorised')}</span><h1>${esc(d.title||'Untitled blog')}</h1><p class="lead">${esc(d.description)}</p><div class="meta"><span>${esc(d.author||'Author')}</span><span>${readTime(d.content)} min read</span></div><img class="hero-img" alt="" src="${esc(cover||Store.gradient(d.category))}"><div class="body">${esc(d.content||'Nothing written yet.').split(/\n{2,}/).map(x=>`<p>${x}</p>`).join('')}</div></article><div class="row end"><button class="btn">Close preview</button></div>`;
  document.body.append(dlg);dlg.showModal();dlg.onclick=e=>{if(e.target.closest('button')||e.target===dlg){dlg.close();dlg.remove()}}};
 g('form').onsubmit=async e=>{e.preventDefault();const d=data();if(!validate(d))return toast('Please fix the highlighted fields.','err');
  const u=g('url').value.trim();if(u&&u!==cover){await g('url').onchange();if(u!==cover)return toast('Fix the cover image link or remove it.','err')}
  const P=Store.posts();let post;
  if(edit){post=P.find(p=>p.id===edit.id);if(!post)return toast('This blog was deleted in another tab.','err');Object.assign(post,d,{cover,featured:g('featured').checked})}
  else{post={id:'p'+Date.now().toString(36)+Math.random().toString(36).slice(2,6),...d,cover,likes:0,featured:g('featured').checked,date:Date.now()};P.push(post)}
  if(!Store.save(P))return toast('Browser storage is full. Remove the cover image, use an image URL, or delete old posts.','err');
  Store.flash(edit?'Changes saved':'Published');location.href='blog-details.html?id='+encodeURIComponent(post.id)};
}
