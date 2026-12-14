import test from 'node:test';
import assert from 'node:assert/strict';
import {findDepots} from '../web/model.mjs';
const rows=[{source:'manitoba',name:'École du Parc',place:'Ste. Anne',address:'200 First St',postal:'R0A 1R0',materials:['Paint']},
  {source:'calgary',name:'New depot',place:'Calgary',address:'100 4 St SW',postal:'',materials:['Cardboard']}];
test('finds an arbitrary place with accents, punctuation and unspaced postal code',()=>{
  for(const place of ['ecole ste','R0A1R0','R0A 1R0','first MB'])assert.equal(findDepots(rows,'Paint',place).length,1);
});
test('keeps distinct material streams apart',()=>{
  assert.equal(findDepots(rows,'Paint','Calgary').length,0);
  assert.equal(findDepots(rows,'Cardboard','Calgary')[0].name,'New depot');
});

test('a named city preset uses exact locality, while free text includes names and addresses',()=>{
  const other={...rows[0],name:'Brandon service on Calgary Road',place:'Winnipeg',materials:['Cardboard']};
  assert.deepEqual(findDepots([...rows,other],'Cardboard','Calgary',{source:'calgary'}),[rows[1]]);
  assert.deepEqual(findDepots([...rows,other],'Cardboard','Calgary'),[rows[1],other]);
  assert.deepEqual(findDepots([...rows,other],'Cardboard','Calgary Road'),[other]);
});

test('province aliases keep Nova Scotia separate from Manitoba and exact-place examples',()=>{
  const sources={'nova-scotia':{search_terms:'Nova Scotia NS'}};
  const depots=[
    {source:'nova-scotia',name:'Town depot',place:'Dartmouth',address:'10 Main',postal:'B2Y 1K7',materials:['Electronics']},
    {source:'nova-scotia',name:'Dartmouth Road shop',place:'Another town',address:'11 Main',postal:'',materials:['Used paint']}
  ];
  assert.equal(findDepots(depots,'','Nova Scotia',null,sources).length,2);
  assert.deepEqual(findDepots(depots,'','MB',null,sources),[]);
  assert.deepEqual(findDepots(depots,'Electronics','B2Y1K7',null,sources),[depots[0]]);
  assert.deepEqual(findDepots(depots,'','Dartmouth',{source:'nova-scotia'},sources),[depots[0]]);
});

import {overlap,namedExample} from '../web/model.mjs';
test('bars count listings once and intersect every requested material',()=>{
  const data=[{materials:['A','B','A','C']},{materials:['A','B']},{materials:['A','C']},{materials:['Future label']}];
  assert.deepEqual(overlap(data,[]).bars,[{label:'A',count:3},{label:'B',count:2},{label:'C',count:2},{label:'Future label',count:1}]);
  assert.deepEqual(overlap(data,['A','B']),{matches:data.slice(0,2),bars:[{label:'C',count:1}]});
  assert.deepEqual(overlap(data,['B','C','A']),{matches:[data[0]],bars:[]});
  assert.deepEqual(overlap(data,['B','Missing']),{matches:[],bars:[]});
});
test('only a matching public example gets a URL, including a new pair in either order',()=>{
  const pair={source:'new',place:'Town',material:'A',also:['B']};
  assert.equal(namedExample([pair],'new','Town',['B','A']),pair);
  for(const args of [['new','Town',['A']],['new','Other',['A','B']],['else','Town',['A','B']]])
    assert.equal(namedExample([pair],...args),undefined);
  const all={...pair,scope:'source'};
  assert.equal(namedExample([all],'new','',['A','B']),all);
  assert.equal(namedExample([all],'new','Town',['A','B']),undefined);
});

import {splitBasket} from '../web/model.mjs';
test('checks every pair, assigns shared labels once and prefers a single stop on ties',()=>{
  const row = (...materials)=>({materials,source:'new',place:'Town'});
  const first=row('B','C','D','E'), a=row('A','B','C','E'), b=row('D','E','F');
  const selected=['A','B','C','D','E','F'];
  assert.deepEqual(splitBasket([first,a,b],selected),{
    stops:[{row:a,items:['A','B','C','E']},{row:b,items:['D','F']}],missing:[]
  });
  const all=row(...selected);
  assert.deepEqual(splitBasket([first,a,b,all],[...selected,'unlisted']),{
    stops:[{row:all,items:selected}],missing:['unlisted']
  });
});
test('keeps directories and distinct material names separate, prefers a local pair',()=>{
  const a={source:'one',place:'County',materials:['Paint']};
  const b={source:'two',place:'County',materials:['Used paint']};
  const c={...b,source:'one',place:'Town'};
  const d={...b,source:'one'};
  assert.deepEqual(splitBasket([a,b],['Paint','Used paint']).missing,['Used paint']);
  assert.deepEqual(splitBasket([a,b,c,d],['Paint','Used paint']).stops.map(s=>s.row),[a,d]);
  assert.deepEqual(splitBasket([],['A','B']),{stops:[],missing:['A','B']});
});
