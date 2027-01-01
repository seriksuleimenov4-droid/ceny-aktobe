() => {
window.__m=new Map();window.__st={log:[],done:false};
const S=ms=>new Promise(r=>setTimeout(r,ms)),L='a[class*="bottom-link"]';
const pic=a=>{let e=a;for(let i=0;i<4&&e;i++){e=e.parentElement;if(!e||e.querySelectorAll(L).length>1)return'';const m=e.querySelector('img[class*="root__img"]');if(m){const u=m.currentSrc||m.src||'';return u.startsWith('https://')?u:''}}return''};
const grab=cat=>{for(const a of [...document.querySelectorAll(L)].slice(-60)){const h=(a.getAttribute('href')||'').split('/product/')[1],b=a.querySelector('[class*="root__info"]');if(!h||!b)continue;const o=__m.get(h);if(o){if(cat&&!o[5])o[5]=cat;if(!o[6])o[6]=pic(a);continue}const n=(b.innerText.match(/[\d\s\u00a0]+₸/g)||[]).map(s=>+s.replace(/\D/g,''));const u=(a.innerText.match(/(?:за|\/)\s*1?\s*(шт|кг|г|л|мл|уп)/)||[])[1]||'';__m.set(h,[h,a.querySelector('h3')?.innerText.trim(),n[0],n[1]||0,u,cat,pic(a)])}};
const all=async(cat,cap)=>{let idle=0,last=-1;while(idle<4){window.scrollTo({top:document.documentElement.scrollHeight,behavior:'instant'});window.dispatchEvent(new Event('scroll'));document.dispatchEvent(new Event('scroll'));await S(1100);grab(cat);const c=document.querySelectorAll(L).length;idle=c===last?idle+1:0;last=c;if(c>=cap)break}return last};
(async()=>{const anvar=location.host.includes('anvar'),re=anvar?/\/catalog\/(01\.(0[1-9]|1[0-3]|15)|06\.)/:/\/catalog\/(ovoshchi|hleb|myaso|moloko|gotovaya|kolbasa|makarony|maslo|produkty|zamorozka|voda|chay|kofe|konserv|sneki|orehi|sladosti|suhie|zdorovoe|novogodnie)[^/]*\/./;
const skip=anvar?/^$/:/\/catalog\/(alkogol|tabak|novogodnie)|product-filter|sale-products|popular-products|new-products/,want=anvar?/\/catalog\/01\.(16|17|18|19)\./:/\/catalog\/[^/]+\/./;
// Не продукты (химия, гигиена, корм) помечаются решёткой перед названием раздела
const menu=()=>[...document.querySelectorAll('a[href*="/catalog/"]')].map(a=>[a.innerText.trim(),a.getAttribute('href')]).filter((v,i,s)=>v[0]&&!skip.test(v[1])&&(re.test(v[1])||want.test(v[1]))&&s.findIndex(x=>x[1]===v[1])===i).map(v=>[(re.test(v[1])?'':'#')+v[0],v[1]]);
await all('',1500);__st.sale=__m.size;
let food=menu(),n=0;while(n<60&&(food.length<20||true)){const k=food.length;await S(1000);n++;food=menu();if(food.length===k&&k>=20)break}  // меню появляется не сразу
__st.cats=food.length;
for(const [nm,h] of food){const a=[...document.querySelectorAll('a[href]')].find(x=>x.getAttribute('href')===h);if(!a){__st.log.push([nm,'nolink']);continue}a.click();await S(2500);__st.log.push([nm,await all(nm,400)])}
__st.done=true})().catch(e=>{__st.done='error '+e});
}
