import {findDepots} from './model.mjs';
const $ = id => document.getElementById(id);
const material = $('material'), place = $('place'), status = $('status'), list = $('list');
const text = (tag, content, cls) => {
  const e=document.createElement(tag); e.textContent=content; if(cls) e.className=cls; return e;
};
function link(label, href) {
  const a=text('a',label); a.href=href; a.referrerPolicy='no-referrer'; return a;
}
function card(row) {
  const box=document.createElement('article'); box.className='card';
  box.append(text('div',row.source==='calgary'?'City of Calgary':'Manitoba Government','source'),text('h3',row.name));
  box.append(text('p',[row.address,row.place,row.postal].filter(Boolean).join(', ')));
  if(!row.place) box.append(text('p','Municipality not supplied by the source.','source'));
  box.append(text('p',row.materials.join(' · '),'material'));
  if(row.phone) box.append(text('p','Phone: '+row.phone));
  if(row.hours) box.append(text('p','Listed hours: '+row.hours));
  if(row.website) box.append(link(row.source==='calgary'?'City directory':'Operator website',row.website));
  if(row.directions) { if(row.website) box.append(' · '); box.append(link('Map',row.directions)); }
  return box;
}
async function load() {
  const response=await fetch('./data/depots.json');
  if(!response.ok) throw new Error('Snapshot unavailable');
  const {rows, search}=await response.json();
  const options=[...new Set(rows.flatMap(r=>r.materials))].sort((a,b)=>a.localeCompare(b,'en-CA'));
  material.replaceChildren(new Option('All listed materials',''),...options.map(m=>new Option(m,m)));
  let limit=search.page_size;
  let cityPreset=null;
  const draw = () => {
    const results=findDepots(rows,material.value,place.value,cityPreset);
    list.replaceChildren(...results.slice(0,limit).map(card));
    status.textContent=results.length ? `${results.length.toLocaleString('en-CA')} matching depot listings. Showing ${Math.min(limit,results.length)}.` : 'No matching listings. Try another material, clear the place, or check the other provincial directories below.';
    if(cityPreset) status.textContent+=' City filter: '+cityPreset.place+'.';
    $('more').hidden=results.length<=limit;
  };
  const reset=()=>{limit=search.page_size;draw();};
  const preset=example=>{cityPreset=example;material.value=example.material;place.value=example.place;reset();};
  for(const example of search.examples){
    const b=text('button',example.place+' · '+example.material);b.type='button';
    b.addEventListener('click',()=>preset(example));$('examples').append(b);
  }
  for(const control of [material,place,$('clear')]) control.disabled=false;
  material.addEventListener('change',reset); place.addEventListener('input',()=>{cityPreset=null;reset();});
  $('clear').addEventListener('click',()=>{cityPreset=null;material.value='';place.value='';reset();});
  $('more').addEventListener('click',()=>{limit+=search.page_size;draw();});
  // Only named public examples appear in links; free-text place searches stay on the device.
  const requested=new URLSearchParams(location.search).get('example');
  const initial=search.examples.find(ex=>ex.slug===requested)||search.starting_search;
  preset(initial);
}
load().catch(()=>{status.textContent='The directory could not be loaded. Reload to try again or open a drop-off guide below.';});
