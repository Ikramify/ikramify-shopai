const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const api=async(u,o={})=>{const r=await fetch(u,{headers:{'Content-Type':'application/json'},...o});
 if(!r.ok)throw new Error((await r.json().catch(()=>({}))).detail||r.statusText);return r.json()};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt=n=>Number(n).toLocaleString('en-PK');
function toast(m){const t=document.createElement('div');t.className='toast';t.textContent=m;$('#toasts').append(t);setTimeout(()=>{t.style.opacity=0;setTimeout(()=>t.remove(),350)},3200)}
function animateCount(el,val){const t0=performance.now(),d=900;const step=t=>{const p=Math.min(1,(t-t0)/d);
 el.textContent=fmt(Math.round(val*(1-Math.pow(1-p,3))));if(p<1)requestAnimationFrame(step)};requestAnimationFrame(step)}

/* tabs with sliding pill */
function movePill(){const a=$('#tabs button.active'),p=$('#tabPill');if(!a)return;
 p.style.left=a.offsetLeft+'px';p.style.top=a.offsetTop+'px';p.style.width=a.offsetWidth+'px';p.style.height=a.offsetHeight+'px'}
$$('#tabs button').forEach(b=>b.onclick=()=>{$$('#tabs button').forEach(x=>x.classList.remove('active'));b.classList.add('active');
 $$('.view').forEach(v=>v.classList.remove('active'));$('#view-'+b.dataset.tab).classList.add('active');movePill();loaders[b.dataset.tab]?.()});
window.addEventListener('resize',movePill);

/* dashboard */
async function loadDashboard(){const s=await api('/api/stats');
 animateCount($('#stOrders'),s.today_orders);animateCount($('#stRevenue'),s.today_revenue);
 animateCount($('#stPending'),s.pending);animateCount($('#stCustomers'),s.customers);
 $('#pendingBadge').textContent=s.pending||'';
 const max=Math.max(...s.chart.map(c=>c.revenue),1);
 $('#chart').innerHTML=s.chart.map(c=>`<div class="bar-wrap"><b>${c.orders}</b>
  <div class="bar" data-h="${Math.max(6,c.revenue/max*130)}" title="${c.date}: Rs. ${fmt(c.revenue)}"></div><small>${c.label}</small></div>`).join('');
 requestAnimationFrame(()=>$$('.bar').forEach((b,i)=>setTimeout(()=>b.style.height=b.dataset.h+'px',i*70)));
 $('#recentOrders').innerHTML=s.recent_orders.map(orderRow).join('')||'<p class="muted">No orders yet.</p>'}
const itemsText=o=>o.items.map(i=>`${i.qty} × ${esc(i.name)}`).join(', ');
function orderRow(o){return `<div class="row between"><div><strong>#${o.id} ${esc(o.customer_name)}</strong>
 <div class="muted">${itemsText(o)}</div></div><div style="text-align:right">
 <span class="status st-${o.status}">${o.status}</span><div class="price">Rs. ${fmt(o.total)}</div></div></div>`}

/* orders */
let orderFilter='All';
$$('#orderFilters .chip').forEach(c=>c.onclick=()=>{$$('#orderFilters .chip').forEach(x=>x.classList.remove('active'));
 c.classList.add('active');orderFilter=c.dataset.f;loadOrders()});
async function loadOrders(){const os=await api('/api/orders?status='+orderFilter);
 $('#ordersList').innerHTML=os.map(o=>`<div class="order"><div class="row between">
  <div><strong>Order #${o.id} — ${esc(o.customer_name)}</strong> <span class="status st-${o.status}">${o.status}</span>
  <div class="muted">${itemsText(o)} · ${esc(o.created_at)} · via ${esc(o.source)}</div>
  <div class="muted">📍 ${esc(o.address)} ${o.phone?'· 📞 '+esc(o.phone):''}</div></div>
  <div style="text-align:right"><div class="price">Rs. ${fmt(o.total)}</div>
  <select onchange="setStatus(${o.id},this.value)" style="width:auto;margin-top:8px">
   ${['New','Preparing','Delivered','Cancelled'].map(s=>`<option ${s===o.status?'selected':''}>${s}</option>`).join('')}
  </select> <button class="btn ghost small" onclick="orderDetail(${o.id})">Details</button></div></div></div>`).join('')
  ||'<div class="card muted">No orders in this status.</div>'}
async function setStatus(id,status){await api(`/api/orders/${id}/status`,{method:'PATCH',body:JSON.stringify({status})});
 toast(`Order #${id} → ${status}`);loadOrders();loadDashboard()}
async function orderDetail(id){const o=await api('/api/orders/'+id);
 openModal(`<h3>Order #${o.id}</h3><p><strong>${esc(o.customer_name)}</strong> · ${esc(o.phone)}</p>
 <p class="muted">📍 ${esc(o.address)}<br>🕐 ${esc(o.created_at)} · ${esc(o.source)}</p>
 <div class="list" style="margin:14px 0">${o.items.map(i=>`<div class="row between"><span>${i.qty} × ${esc(i.name)}</span><b>Rs. ${fmt(i.qty*i.price)}</b></div>`).join('')}
 <div class="row between"><span>Delivery fee</span><b>Rs. ${fmt(o.delivery_fee)}</b></div>
 <div class="row between"><strong>Total</strong><span class="price">Rs. ${fmt(o.total)}</span></div></div>
 <button class="btn primary" onclick="closeModal()">Close</button>`)}

/* products */
async function loadProducts(){const ps=await api('/api/products');
 $('#productsGrid').innerHTML=ps.map(p=>`<div class="card rise"><div class="row between">
  <strong>${esc(p.name)}</strong><span class="price">Rs. ${fmt(p.price)}</span></div>
  <p class="muted">${esc(p.category)} · ${esc(p.description)}</p>
  <div class="row between" style="margin-top:14px"><label class="row" style="gap:8px">
   <span class="switch"><input type="checkbox" ${p.available?'checked':''} onchange="toggleProduct(${p.id},this.checked)"><span class="slider"></span></span>
   <small class="muted">${p.available?'Available':'Hidden'}</small></label>
  <span><button class="btn ghost small" onclick='openProduct(${JSON.stringify(p)})'>Edit</button>
  <button class="btn ghost small" onclick="deleteProduct(${p.id})">Delete</button></span></div></div>`).join('')}
async function toggleProduct(id,on){const ps=await api('/api/products');const p=ps.find(x=>x.id===id);
 await api('/api/products/'+id,{method:'PUT',body:JSON.stringify({...p,available:on})});toast(on?'Item available':'Item hidden');loadProducts()}
async function deleteProduct(id){if(!confirm('Delete this item?'))return;
 await api('/api/products/'+id,{method:'DELETE'});toast('Item deleted');loadProducts()}
function openProduct(p=null){openModal(`<h3>${p?'Edit':'Add'} Item</h3><form class="form" id="pForm">
 <label>Name<input name="name" required value="${p?esc(p.name):''}"></label>
 <label>Price (Rs.)<input name="price" type="number" min="1" required value="${p?p.price:''}"></label>
 <label>Category<input name="category" value="${p?esc(p.category):'General'}"></label>
 <label>Description<input name="description" value="${p?esc(p.description):''}"></label>
 <div class="row"><button class="btn primary">Save</button><button type="button" class="btn ghost" onclick="closeModal()">Cancel</button></div></form>`);
 $('#pForm').onsubmit=async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(e.target));
  d.price=+d.price;d.available=p?!!p.available:true;
  await api(p?'/api/products/'+p.id:'/api/products',{method:p?'PUT':'POST',body:JSON.stringify(d)});
  closeModal();toast('Menu updated');loadProducts()}}

/* chat */
let sessionId='cust-'+Math.random().toString(36).slice(2,9), greeted=false;
function addMsg(text,who){const d=document.createElement('div');d.className='msg '+who;
 d.innerHTML=esc(text).replace(/\*(.+?)\*/g,'<b>$1</b>');$('#chatBody').append(d);
 $('#chatBody').scrollTop=$('#chatBody').scrollHeight;return d}
async function sendChat(text){if(!text.trim())return;addMsg(text,'customer');
 const t=addMsg('','bot');t.innerHTML='<span class="typing"><i></i><i></i><i></i></span>';
 await new Promise(r=>setTimeout(r,650+Math.random()*500));
 try{const res=await api('/api/chat',{method:'POST',body:JSON.stringify({session_id:sessionId,message:text})});
  t.innerHTML=esc(res.reply).replace(/\*(.+?)\*/g,'<b>$1</b>');
  if(res.order_id){toast('🎉 New order #'+res.order_id+' received!');loadDashboard()}
 }catch(e){t.textContent='Sorry, something went wrong. Please try again.'}
 $('#chatBody').scrollTop=$('#chatBody').scrollHeight}
function quickSend(t){sendChat(t)}
function resetChat(){sessionId='cust-'+Math.random().toString(36).slice(2,9);$('#chatBody').innerHTML='';greet()}
async function greet(){if(greeted&&$('#chatBody').children.length)return;greeted=true;
 const s=await api('/api/settings');$('#chatShop').textContent=s.shop_name;$('#shopChip').textContent='● '+s.shop_name+' · Open';
 addMsg(s.welcome_message,'bot')}
$('#chatForm').onsubmit=e=>{e.preventDefault();const v=$('#chatText').value;$('#chatText').value='';sendChat(v)};

/* report */
let reportData=null;
async function loadReport(){reportData=await api('/api/report/today');const r=reportData;
 $('#reportStats').innerHTML=[["Orders",r.orders],["Revenue","Rs. "+fmt(r.revenue)],["Delivered",r.delivered],["Pending",r.pending]]
  .map(([k,v])=>`<div class="card stat rise"><small>${k}</small><h2>${v}</h2><p>today</p></div>`).join('');
 $('#topItems').innerHTML=r.top_items.map((t,i)=>`<div class="row between"><span>${i+1}. ${esc(t.name)}</span><b>×${t.qty}</b></div>`).join('')||'<p class="muted">No sales yet today.</p>';
 $('#reportText').textContent=r.text}
function copyReport(){navigator.clipboard.writeText(reportData.text);toast('Report copied — paste it on WhatsApp')}
function downloadReport(){const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob([reportData.text],{type:'text/plain'}));
 a.download='shopai-daily-report-'+reportData.date+'.txt';a.click();toast('Report exported')}

/* settings + faqs */
async function loadSettings(){const s=await api('/api/settings');const f=$('#settingsForm');
 Object.keys(s).forEach(k=>{if(f.elements[k])f.elements[k].value=s[k]});
 const faqs=await api('/api/faqs');
 $('#faqList').innerHTML=faqs.map(f=>`<div class="faq"><div class="row between"><strong>${esc(f.question)}</strong>
  <span><button class="btn ghost small" onclick='openFaq(${JSON.stringify(f)})'>Edit</button>
  <button class="btn ghost small" onclick="deleteFaq(${f.id})">Delete</button></span></div>
  <p class="muted">${esc(f.answer)}</p><small class="muted">Keywords: ${esc(f.keywords)}</small></div>`).join('')}
$('#settingsForm').onsubmit=async e=>{e.preventDefault();
 await api('/api/settings',{method:'PUT',body:JSON.stringify({values:Object.fromEntries(new FormData(e.target))})});
 toast('Settings saved — bot updated instantly');greet()};
function openFaq(f=null){openModal(`<h3>${f?'Edit':'Add'} FAQ</h3><form class="form" id="fForm">
 <label>Question<input name="question" required value="${f?esc(f.question):''}"></label>
 <label>Answer<textarea name="answer" rows="3" required>${f?esc(f.answer):''}</textarea></label>
 <label>Keywords (comma separated)<input name="keywords" value="${f?esc(f.keywords):''}" placeholder="delivery, ghar, charges"></label>
 <div class="row"><button class="btn primary">Save</button><button type="button" class="btn ghost" onclick="closeModal()">Cancel</button></div></form>`);
 $('#fForm').onsubmit=async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(e.target));
  await api(f?'/api/faqs/'+f.id:'/api/faqs',{method:f?'PUT':'POST',body:JSON.stringify(d)});
  closeModal();toast('FAQ saved');loadSettings()}}
async function deleteFaq(id){if(!confirm('Delete this FAQ?'))return;
 await api('/api/faqs/'+id,{method:'DELETE'});toast('FAQ deleted');loadSettings()}

/* modal */
function openModal(html){$('#modalBox').innerHTML=html;$('#modalBack').classList.add('open')}
function closeModal(){$('#modalBack').classList.remove('open')}
$('#modalBack').onclick=e=>{if(e.target.id==='modalBack')closeModal()};

const loaders={dashboard:loadDashboard,orders:loadOrders,products:loadProducts,chat:greet,report:loadReport,settings:loadSettings};
loadDashboard();greet();setTimeout(movePill,60);
