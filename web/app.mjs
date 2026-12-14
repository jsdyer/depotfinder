import {findDepots, overlap, namedExample, splitBasket} from './model.mjs?v=trip';
const $ = id => document.getElementById(id);
const material = $('material'), place = $('place'), status = $('status'), list = $('list');
const text = (tag, content, cls) => {
  const e=document.createElement(tag); e.textContent=content; if(cls) e.className=cls; return e;
};
function link(label, href) {
  const a=text('a',label); a.href=href; a.referrerPolicy='no-referrer'; return a;
}
function card(row, sources, dates, selected, directory, stop=0) {
  const box=document.createElement('article'); box.className='card';
  if (stop) box.append(text('div','Stop '+stop+' · Bring '+selected.join(' · '),'assignment'));
  box.append(text('div',(sources[row.source]?.title ?? row.source)+' · '+dates[row.source],'source'),text('h3',row.name));
  box.append(text('p',[row.address,row.place,row.postal].filter(Boolean).join(', ')));
  if(!row.place) box.append(text('p','Municipality not supplied by the source.','source'));
  const materials=text('p','','material');
  row.materials.forEach((label,i)=>{
    if(i) materials.append(' · ');
    materials.append(selected.includes(label) ? text('strong',label) : label);
  });
  box.append(materials);
  const source=sources[row.source];
  if(source?.reviewed && directory!==row.source) {
    const scope=text('p',source.attribution,'source');
    if(source.rules) scope.append(' ',link('Program rules',source.rules));
    box.append(scope);
  }
  if(row.note) box.append(text('p',row.note));
  if(row.phone) {
    const contact=text('p','Contact · ');
    const href=row.contact_href || '';
    contact.append(/^(?:tel:|mailto:)/.test(href) ? link(row.phone,href) : row.phone);
    box.append(contact);
  }
  if(row.hours) box.append(text('p','Listed hours: '+row.hours));
  if(row.mobile) box.append(text('p','Mobile stop · Check the collection date with the depot.'));
  if(row.programs?.length) box.append(text('p','Also listed by the operator · '+row.programs.join(' · '),'source'));
  const websiteLabel = {bc:'Return-It listing and hours',calgary:'City directory', 'nova-scotia':'Divert NS listing and hours'};
  if(row.website) box.append(link(websiteLabel[row.source] || 'Official directory and hours',row.website));
  if(row.directions) { if(row.website) box.append(' · '); box.append(link('Map',row.directions)); }
  if (stop) {
    const evidence=text('p','','source');
    evidence.append(link('Acceptance source',source.url),' · Listing '+row.id);
    box.append(evidence);
  }
  return box;
}
const number = n => n.toLocaleString('en-CA');
function button(label, action, cls) {
  const b=text('button',label,cls);
  b.type='button';
  b.addEventListener('click',action);
  return b;
}

async function load() {
  const response=await fetch('./data/depots.json');
  if(!response.ok) throw new Error('Snapshot unavailable');
  const {rows, search, sources, review_dates:dates}=await response.json();
  const town=$('town');
  const options=[...new Set(rows.flatMap(r=>r.materials))].sort((a,b)=>a.localeCompare(b,'en-CA'));
  material.replaceChildren(new Option('All listed materials',''),...options.map(m=>new Option(m,m)));

  // A named place uses the publisher's exact community field. Editing the text
  // switches to a broad local search without publishing what the visitor typed.
  let directory='', city='', pinned=false, typed=false, selected=[], limit=search.page_size, expanded=false;
  const regionName=key=>search.regions[key] || sources[key].title;
  const regions=Object.keys(dates).sort((a,b)=>regionName(a).localeCompare(regionName(b)));
  const regionButtons=new Map();
  function towns() {
    const names=new Set(rows.filter(r=>!directory || r.source===directory).map(r=>r.place).filter(Boolean));
    town.replaceChildren(new Option('All communities',''),
      ...Array.from(names).sort((a,b)=>a.localeCompare(b,'en-CA')).map(name=>new Option(name,name)));
    town.value=city;
  }
  function reset(focus=false) {
    expanded=false;
    limit=search.page_size;
    draw();
    if(focus) $('overlap').focus({preventScroll:true});
  }
  function browse(key) {
    directory=key; pinned=Boolean(key); city=''; typed=false; selected=[]; place.value='';
    towns(); reset();
  }
  for(const key of regions) {
    const b=button(regionName(key),()=>browse(key));
    regionButtons.set(key,b);
    $('regions').append(b);
  }

  function planTrip(candidates, total) {
    const show = !total && selected.length > 1;
    $('plan').hidden = !show;
    $('single').hidden = show;
    $('stops').replaceChildren();
    if (!show) return [];
    const {stops,missing} = splitBasket(candidates,selected);
    $('plan-title').textContent = !missing.length ? 'A two-stop plan' :
      stops.length ? 'Part of your trip is covered' : 'No matching items in this area';
    const sameArea = stops.length === 2 && stops[0].row.place && stops[0].row.place === stops[1].row.place;
    $('summary').textContent = (missing.length ? 'Still to place · '+missing.join(' · ') : 'Every selected material is listed at one of these two stops.') +
      (stops.length === 2 && !sameArea ? ' Check the locations carefully. These listings have different or missing communities.' : '');
    $('plan-note').hidden = !stops.length;
    $('stops').replaceChildren(...stops.map(({row,items},i)=>card(row,sources,dates,items,directory,i+1)));
    return stops.map(s=>s.row);
  }
  function draw() {
    const area=rows.filter(r=>!directory || r.source===directory);
    const candidates=city ? area.filter(r=>r.place===city) :
      typed ? findDepots(area,'',place.value,null,sources) : area;
    const {matches,bars}=overlap(candidates,selected);
    const fallback = planTrip(candidates,matches.length);
    const extra = $('extra');
    const available = new Set(candidates.flatMap(r=>r.materials));
    const others = options.filter(item=>!selected.includes(item));
    $('basket').hidden = !selected.length || !others.length;
    if (!$('basket').hidden) {
      extra.replaceChildren(new Option('Choose a material',''));
      for (const here of [true,false]) {
        const group = document.createElement('optgroup');
        group.label = here ? 'Listed in this area' : 'No listing in this area';
        for (const item of others) if (available.has(item)===here) group.append(new Option(item,item));
        if (group.childElementCount) extra.append(group);
      }
    }
    const example=typed ? null : namedExample(search.examples,directory,city,selected);
    const url=new URL(location.href);
    if(example) url.searchParams.set('example',example.slug);
    else url.searchParams.delete('example');
    if(url.href!==location.href) history.replaceState(null,'',url);
    for(const [key,b] of regionButtons) b.setAttribute('aria-pressed',String(directory===key));
    material.value=selected[0] || '';
    const locationLabel=[city || (typed ? place.value.trim() : ''),directory ? regionName(directory) : 'All directories'].filter(Boolean).join(' · ');
    $('scope').textContent=locationLabel+' · '+number(matches.length)+' of '+number(candidates.length)+' listings';
    $('question').textContent=selected.length ? 'What else can go on the same trip?' : 'What can you take here?';
    $('chosen').replaceChildren(...selected.map(label=>{
      const b=button(label+' ×',()=>{selected=selected.filter(item=>item!==label);reset(true);},'chip');
      b.setAttribute('aria-label','Remove '+label);
      return b;
    }));
    const total=matches.length;
    $('basis').textContent=!$('plan').hidden ?
      (fallback.length ? 'No one-stop match. See the plan below or remove an item to try another combination.' : 'No exact label matches. Try a wider area or remove an item.') :
      !total ? 'No listing matches this combination. Remove an item or change the place. A missing label means the directory gives no match.' :
      !bars.length ? 'These listings have no other material labels. Remove an item to see more options.' :
      'Choose a bar to '+(selected.length ? 'add that item' : 'start your trip')+'. A full bar means '+(total===1 ? 'the matching listing includes it.' : 'all '+number(total)+' matching listings include it.');
    $('bars').replaceChildren(...bars.slice(0,expanded ? bars.length : search.chart_limit).map(({label,count})=>{
      const b=button('',()=>{selected.push(label);reset(true);},'bar');
      b.setAttribute('aria-label','Add '+label+' · '+number(count)+' of '+number(total)+' listings');
      const track=text('span','','track'),fill=text('span','','fill');
      fill.style.width=(100*count/total)+'%';
      track.append(fill);
      b.append(text('span',label),track,text('strong',number(count)),text('span','+','plus'));
      return b;
    }));
    $('expand').hidden=bars.length<=search.chart_limit;
    $('expand').textContent=expanded ? 'Show fewer materials' : 'Show all '+bars.length+' materials';
    $('expand').setAttribute('aria-expanded',String(expanded));
    $('jump').textContent=total ? 'See '+number(total)+(total===1?' listing':' listings') : 'Search tips';
    $('jump').href = $('plan').hidden ? '#results-title' : '#plan-title';
    if (!$('plan').hidden) $('jump').textContent = $('plan-title').textContent;
    const evidenceRows = total ? matches : fallback;
    const credits=$('credits');
    credits.replaceChildren();
    const keys=directory ? [directory] : regions.filter(key=>evidenceRows.some(r=>r.source===key));
    for(const key of keys) {
      if(credits.childNodes.length) credits.append(' · ');
      credits.append(link(sources[key].title,sources[key].url),' · '+(key==='bc'||sources[key].reviewed?'reviewed ':'checked ')+dates[key]);
    }
    if(keys.length) credits.append(' · ');
    credits.append(link('Coverage and counting','#sources'));
    const reviewed=sources[directory];
    const note=$('review-note');
    note.hidden=!reviewed?.reviewed;
    if(!note.hidden){
      note.replaceChildren('Reviewed '+reviewed.reviewed+' · '+reviewed.attribution+' ',link('Official directory',reviewed.url));
      if(reviewed.rules) note.append(' · ',link('Program rules',reviewed.rules));
    }
    $('bc-note').hidden=directory!=='bc' && !evidenceRows.some(row=>row.source==='bc');
    $('overlap').hidden=false;
    $('chart-link').hidden=false;
    list.replaceChildren(...matches.slice(0,limit).map(row=>card(row,sources,dates,selected,directory)));
    status.textContent=total ? number(total)+' matching depot listings. Showing '+number(Math.min(limit,total))+'. Confirm your items and hours before visiting.' :
      'No matching listings. Try another material, clear the place or open the full directory under Coverage and sources.';
    if(city) status.textContent+=' City filter: '+city+'.';
    if(directory && !city) status.textContent+=' Directory filter: '+regionName(directory)+'.';
    if(directory==='bc') status.textContent+=' These selected B.C. records are reviewed separately. Return-It has more locations.';
    $('more').hidden=total<=limit;
  }
  function preset(ex) {
    directory=ex.source || ''; pinned=false;
    city=ex.scope==='source' ? '' : ex.place;
    selected=[ex.material,...(ex.also || [])].filter(Boolean);
    typed=false; place.value=ex.place; towns(); reset();
  }
  $('other').hidden=search.examples.every(ex=>ex.featured);
  for(const ex of search.examples) {
    $(ex.featured?'examples':'more-examples').append(button(ex.label || ex.place+' · '+ex.material,()=>{preset(ex);$('overlap').focus();$('overlap').scrollIntoView();}));
  }
  for(const control of [material,place,town,$('clear')]) control.disabled=false;
  $('basket').addEventListener('submit',event=>{
    event.preventDefault();
    const label = $('extra').value;
    if (!label || selected.includes(label)) return;
    selected.push(label);
    reset(true);
    if (!$('plan').hidden) $('plan-title').focus();
    else $('overlap').scrollIntoView({block:'nearest'});
  });
  material.addEventListener('change',()=>{selected=material.value?[material.value]:[];reset();});
  town.addEventListener('change',()=>{city=town.value;typed=false;place.value=city;reset();});
  place.addEventListener('input',()=>{
    // A typed search replaces a named example. Keep a directory explicitly chosen above.
    if(!pinned) directory='';
    city='';typed=true;towns();reset();
  });
  $('clear').addEventListener('click',()=>browse(''));
  $('expand').addEventListener('click',()=>{expanded=!expanded;draw();});
  $('more').addEventListener('click',()=>{limit+=search.page_size;draw();});
  const requested=new URLSearchParams(location.search).get('example');
  preset(search.examples.find(ex=>ex.slug===requested) || search.starting_search);
  if(location.hash==='#overlap') $('overlap').scrollIntoView();
}
load().catch(()=>{status.textContent='The directory could not be loaded. Reload to try again or open a drop-off guide below.';});
