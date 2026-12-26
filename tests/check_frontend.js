// Run from project folder with Node.js: node tests/check_frontend.js
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const source=fs.readFileSync(require('node:path').join(__dirname,'../static/js/main.js'),'utf8').split('// Lift and gently tilt')[0];
function el(props={}) {return Object.assign({hidden:false,textContent:'',value:'',listeners:{}, addEventListener(name,callback){this.listeners[name]=callback;}},props);}
const role=el({value:'customer'}),shop=el({name:'shop_name'}),addressInput=el({name:'shop_address'});
const supplier=el({querySelectorAll:()=>[shop,addressInput]});
const fulfillment=el({value:'delivery'}),payment=el({value:'cod'}),addrSelect=el(),payConfirm=el();
const summary=el({dataset:{sub:'77000',delivery:'4000'}});
const checkout=el({querySelector:q=>({'[name="fulfillment"]':fulfillment,'[name="payment"]':payment,'.summary':summary})[q]});
const address=el({querySelector:()=>addrSelect}),demo=el({querySelector:()=>payConfirm});
const delivery=el(),total=el(),type=el({value:'tiles'}),factor=el({value:'0.36'}),title=el(),out=el(),math=el(),length=el({value:'5'}),width=el({value:'4'}),waste=el({value:'10'}),calc=el();
const ids={'supplier-fields':supplier,'checkout-form':checkout,'address-section':address,'demo-payment':demo,'checkout-delivery':delivery,'checkout-total':total,'estimate-type':type,'est-factor':factor,'est-factor-label':title,'estimate-output':out,'estimate-math':math,'est-length':length,'est-width':width,'est-waste':waste,'estimate-btn':calc};
const document={addEventListener:(e,fn)=>fn(),querySelector:q=>q==='select[name="role"]'?role:null,querySelectorAll:()=>[],getElementById:id=>ids[id]??null};
vm.runInNewContext(source,{document,Intl,Number,Math});
assert.equal(supplier.hidden,true);assert.equal(shop.disabled,true);role.value='supplier';role.listeners.change();assert.equal(supplier.hidden,false);assert.equal(shop.required,true);assert.equal(addressInput.required,false);console.log('PASS registration role toggle');
assert.equal(address.hidden,false);assert.equal(addrSelect.required,true);assert.equal(total.textContent,'₹810.00');fulfillment.value='pickup';fulfillment.listeners.change();assert.equal(address.hidden,true);assert.equal(total.textContent,'₹770.00');payment.value='demo_online';payment.listeners.change();assert.equal(demo.hidden,false);assert.equal(payConfirm.required,true);console.log('PASS checkout total, delivery and simulated payment controls');
calc.listeners.click();assert.equal(out.textContent,'62 tiles');type.value='paint';type.listeners.change();calc.listeners.click();assert.equal(out.textContent,'2.20 litres');type.value='gravel';type.listeners.change();calc.listeners.click();assert.equal(out.textContent,'2.20 m³');length.value='-2';calc.listeners.click();assert.equal(out.textContent,'—');console.log('PASS preliminary estimator calculations and invalid input');
