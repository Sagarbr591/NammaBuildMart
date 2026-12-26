'use strict';
const uiText=(en,kn)=>document.documentElement?.lang==='kn'?kn:en;
document.addEventListener('DOMContentLoaded', () => {
  const role = document.querySelector('select[name="role"]');
  const supplier = document.getElementById('supplier-fields');
  if (role && supplier) {
    const sync = () => {
      supplier.hidden = role.value !== 'supplier';
      supplier.querySelectorAll('input').forEach(el => {
        el.disabled = supplier.hidden;
        el.required = !supplier.hidden && el.name !== 'shop_address';
      });
    };
    role.addEventListener('change', sync); sync();
  }
  const result = document.getElementById('results');
  document.querySelectorAll('[data-view]').forEach(btn => btn.addEventListener('click', () => {
    if (result) result.classList.toggle('list-view', btn.dataset.view === 'list');
  }));
  const checkout = document.getElementById('checkout-form');
  if (checkout) {
    const method = checkout.querySelector('[name="fulfillment"]');
    const payment = checkout.querySelector('[name="payment"]');
    const summary = checkout.querySelector('.summary');
    const address = document.getElementById('address-section');
    const demo = document.getElementById('demo-payment');
    const fmt = n => new Intl.NumberFormat('en-IN', {style:'currency',currency:'INR'}).format(n/100);
    const sync = () => {
      const delivery = method.value === 'delivery' ? Number(summary.dataset.delivery) : 0;
      address.hidden = method.value !== 'delivery';
      address.querySelector('select').required = !address.hidden;
      demo.hidden = payment.value !== 'demo_online';
      demo.querySelector('input').required = !demo.hidden;
      document.getElementById('checkout-delivery').textContent = fmt(delivery);
      document.getElementById('checkout-total').textContent = fmt(Number(summary.dataset.sub) + delivery);
    };
    method.addEventListener('change',sync);payment.addEventListener('change',sync);sync();
  }
  const type = document.getElementById('estimate-type');
  if (type) {
    const factor = document.getElementById('est-factor');
    const title = document.getElementById('est-factor-label');
    const out = document.getElementById('estimate-output');
    const math = document.getElementById('estimate-math');
    const types = {
      tiles: [uiText('Coverage per tile (m²)','ಒಂದು ಟೈಲ್ ಆವರಿಸುವ ವಿಸ್ತೀರ್ಣ (ಮೀ²)'),0.36,uiText('tiles','ಟೈಲ್‌ಗಳು')],
      paint: [uiText('Coverage per litre for the selected coat plan (m²)','ಪ್ರತಿ ಲೀಟರ್ ಬಣ್ಣ ಆವರಿಸುವ ವಿಸ್ತೀರ್ಣ (ಮೀ²)'),10,uiText('litres','ಲೀಟರ್')],
      gravel: [uiText('Loose layer depth (metres)','ಜಲ್ಲಿ ಪದರದ ಆಳ (ಮೀಟರ್)'),0.1,'m³']
    };
    type.addEventListener('change',() => {title.textContent = types[type.value][0];factor.value = types[type.value][1];out.textContent='—';math.textContent=uiText('Calculate the updated estimate.','ಹೊಸ ಅಂದಾಜನ್ನು ಲೆಕ್ಕ ಹಾಕಿ.');});
    document.getElementById('estimate-btn').addEventListener('click',() => {
      const l = Number(document.getElementById('est-length').value), w=Number(document.getElementById('est-width').value),
        f=Number(factor.value), extra=Number(document.getElementById('est-waste').value);
      if (![l,w,f,extra].every(Number.isFinite)||l<=0||w<=0||f<=0||extra<0||extra>50) {out.textContent='—';math.textContent=uiText('Enter positive measurements and an allowance between 0 and 50%. ','ಧನಾತ್ಮಕ ಅಳತೆ ಮತ್ತು 0 ರಿಂದ 50% ನಡುವಿನ ಹೆಚ್ಚುವರಿ ಪ್ರಮಾಣ ನಮೂದಿಸಿ.');return;}
      const gross = l*w*(1+extra/100);
      const result = type.value==='gravel'?gross*f:gross/f;
      out.textContent=(type.value==='tiles'?Math.ceil(result):result.toFixed(2))+' '+types[type.value][2];
      math.textContent=uiText('Area: ','ವಿಸ್ತೀರ್ಣ: ')+(l*w).toFixed(2)+uiText(' m²; allowance: ',' ಮೀ²; ಹೆಚ್ಚುವರಿ ಪ್ರಮಾಣ: ')+extra+uiText('%. Estimate only.','%. ಅಂದಾಜು ಮಾತ್ರ.');
    });
  }
});

// Lift and gently tilt cards under the mouse, without changing their layout.
if (matchMedia('(hover:hover) and (pointer:fine) and (prefers-reduced-motion:no-preference)').matches) {
  document.querySelectorAll('.hover-motion').forEach(card => {
    card.addEventListener('pointermove', e => {
      const r=card.getBoundingClientRect();
      card.style.setProperty('--rx', ((.5-(e.clientY-r.top)/r.height)*3)+'deg');
      card.style.setProperty('--ry', (((e.clientX-r.left)/r.width-.5)*3)+'deg');
    });
    card.addEventListener('pointerleave',()=>{card.style.removeProperty('--rx');card.style.removeProperty('--ry');});
  });
}
document.querySelectorAll('[data-filter]').forEach(tab=>tab.addEventListener('click',()=>{
  const filter=tab.dataset.filter; let visible=0;
  document.querySelectorAll('[data-filter]').forEach(b=>b.classList.toggle('selected',b===tab));
  document.querySelectorAll('#featured .product-card').forEach(card=>{
    const cat=Number(card.dataset.category);
    const show=filter==='all'||(filter==='building'&&cat<=4)||(filter==='tools'&&cat>=7)||(filter==='rating'&&Number(card.dataset.rating)>=4);
    card.hidden=!show;if(show) visible++;
  });
  const empty=document.getElementById('filter-empty');if(empty)empty.hidden=visible>0;
}));

// The drawer reads session cart data from the same Flask database-backed workflow.
const drawer=document.getElementById('cart-drawer'),overlay=document.getElementById('cart-overlay'),body=document.getElementById('drawer-body');
let lastFocus,toastTimer;
const fmtMoney=n=>new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR'}).format(n);
function node(tag,text,className){const el=document.createElement(tag);el.textContent=text;if(className)el.className=className;return el;}
function toast(message){const t=document.getElementById('toast');t.textContent=message;clearTimeout(toastTimer);toastTimer=setTimeout(()=>t.textContent='',3000);}
async function refreshCart(){
  const response=await fetch('/api/cart',{credentials:'same-origin'});if(!response.ok)return;
  const data=await response.json();document.getElementById('cart-count').textContent=data.count;
  body.replaceChildren();
  if(!data.items.length){body.append(node('p',uiText('Your cart is empty. Explore materials to get started.','ನಿಮ್ಮ ಕಾರ್ಟ್ ಖಾಲಿಯಾಗಿದೆ. ಸಾಮಗ್ರಿಗಳನ್ನು ವೀಕ್ಷಿಸಿ.')));return;}
  for(const item of data.items){
    const row=node('div','','drawer-line'),info=node('div',''),controls=node('div','','drawer-controls');
    info.append(node('h3',uiText(item.name,item.name_kn||item.name)),node('p',fmtMoney(item.price)+uiText(' each',' ಒಂದಕ್ಕೆ')));
    for(const [caption,qty] of [['−',item.quantity-1],['+',item.quantity+1]]){
      const b=node('button',caption);b.type='button';b.setAttribute('aria-label',caption==='+'?uiText('Increase quantity','ಪ್ರಮಾಣ ಹೆಚ್ಚಿಸಿ'):uiText('Decrease quantity','ಪ್ರಮಾಣ ಕಡಿಮೆ ಮಾಡಿ'));
      if(caption==='+'&&item.quantity>=item.stock)b.disabled=true;
      b.addEventListener('click',()=>changeCart('cart/update',item.id,qty,data.csrf));controls.append(b);
      if(caption==='−')controls.append(node('b',String(item.quantity)));
    }
    const remove=node('button',uiText('Remove','ತೆಗೆದುಹಾಕಿ'),'drawer-remove');remove.addEventListener('click',()=>changeCart('cart/update',item.id,0,data.csrf));
    info.append(remove);row.append(info,controls);body.append(row);
  }
  const totals=node('div','','drawer-totals');totals.append(node('p',uiText('Subtotal: ','ಉಪಮೊತ್ತ: ')+fmtMoney(data.subtotal)),node('p',uiText('Delivery: ','ವಿತರಣೆ: ')+fmtMoney(data.delivery)),node('h3',uiText('Total: ','ಒಟ್ಟು: ')+fmtMoney(data.subtotal+data.delivery)));
  if(!data.unavailable){const checkout=node('a',uiText('Proceed to checkout','ಖರೀದಿ ಮುಂದುವರಿಸಿ'),'btn orange');checkout.href=data.checkout;totals.append(checkout);}else totals.append(node('p',uiText('Remove unavailable items to continue.','ಮುಂದುವರಿಸಲು ಲಭ್ಯವಿಲ್ಲದ ಸಾಮಗ್ರಿಗಳನ್ನು ತೆಗೆದುಹಾಕಿ.')));
  body.append(totals);
}
async function changeCart(operation,id,quantity,csrf){
  try{const r=await fetch('/api/'+operation,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:JSON.stringify({id,quantity})});const d=await r.json();if(!r.ok||!d.ok){toast(d.error||uiText('Unable to update cart.','ಕಾರ್ಟ್ ನವೀಕರಿಸಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ.'));return;}await refreshCart();}catch(e){toast(uiText('Could not reach the server. Try again.','ಸರ್ವರ್ ಸಂಪರ್ಕವಾಗಲಿಲ್ಲ. ಮತ್ತೊಮ್ಮೆ ಪ್ರಯತ್ನಿಸಿ.'));}
}
function openDrawer(){lastFocus=document.activeElement;drawer.classList.add('open');drawer.setAttribute('aria-hidden','false');overlay.hidden=false;drawer.querySelector('[data-close-cart]').focus();refreshCart().catch(()=>toast(uiText('Unable to load cart.','ಕಾರ್ಟ್ ಲೋಡ್ ಆಗಲಿಲ್ಲ.')));}
function closeDrawer(){drawer.classList.remove('open');drawer.setAttribute('aria-hidden','true');overlay.hidden=true;if(lastFocus)lastFocus.focus();}
document.querySelectorAll('[data-open-cart]').forEach(b=>b.addEventListener('click',openDrawer));
document.querySelectorAll('[data-close-cart]').forEach(b=>b.addEventListener('click',closeDrawer));
overlay?.addEventListener('click',closeDrawer);
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&drawer.classList.contains('open'))closeDrawer();});
document.querySelectorAll('[data-cart-form]').forEach(f=>f.addEventListener('submit',async e=>{
  e.preventDefault();const data=new FormData(f);await changeCart('cart/add',Number(data.get('id')),Number(data.get('quantity')),data.get('csrf'));openDrawer();
}));
