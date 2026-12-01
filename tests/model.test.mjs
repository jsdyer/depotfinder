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
