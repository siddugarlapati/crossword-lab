"use strict";
const test=require("node:test");
const assert=require("node:assert/strict");
const { validatePuzzle,wordCells,safeURL,rating,scoreFor,formatChange,dateText,evidenceLabel,compareSummary,checkFeedback }=require("./app.js");

test("across and down coordinates convert 1-based positions correctly",()=>{
  assert.deepEqual(wordCells({direction:"across",row:2,col:3,answer:"CAT"}),["1,2","1,3","1,4"]);
  assert.deepEqual(wordCells({direction:"down",row:2,col:3,answer:"CAT"}),["1,2","2,2","3,2"]);
});
function fixture(){
  // Synthetic format-only data (not part of final engine outputs).
  const grid=["ABCDEFGHI","#########","ABCDEFGHI","#########","ABCDEFGHI","#########","ABCDEFGHI","#########","#########"];
  const words=[];
  for(let row=1;row<=7;row+=2)for(let col=1;col<=4;col+=3)
    words.push({id:(words.length+1)+"A",direction:"across",row,col,answer:col===1?"ABC":"DEFGHI",clue:"Synthetic test"});
  return {news_date:"2026-12-01",grid,words};
}
test("valid shape and coordinate content accepted",()=>assert.equal(validatePuzzle(fixture()).words.length,8));
test("invalid coordinate/content and orphan grid cells rejected",()=>{
  const p=fixture();p.words[0].answer="XYZ";assert.throws(()=>validatePuzzle(p));
  const q=fixture();q.grid[8]="Z########";assert.throws(()=>validatePuzzle(q));
});
test("external URLs constrained to safe protocols and no credentials",()=>{
  assert.equal(safeURL("https://example.test/story"),"https://example.test/story");
  assert.equal(safeURL("javascript:alert(1)"),null);
  assert.equal(safeURL("data:text/html,hi"),null);
  assert.equal(safeURL("//example.test"),null);
  assert.equal(safeURL("https://name:pass@example.test"),null);
});
test("score and policy renderers preserve zero and target bounds",()=>{
  assert.equal(scoreFor({scores:{sports_fan:0}},"sports_fan"),0);
  assert.equal(scoreFor({scores:{sports_fan:9}},"sports_fan"),null);
  assert.equal(rating(4),"Below target");assert.equal(rating(5),"In target");assert.equal(rating(6),"In target");assert.equal(rating(7),"Above target");
  assert.equal(formatChange(["one","two"]),"one · two");
  assert.equal(formatChange({threshold:2}),"threshold: 2");
  assert.equal(dateText("2026-12-30"),"30 Dec 2026");
});

test("HTML matches all script-bound controls and has no remote executable assets",()=>{
  const fs=require("node:fs"),path=require("node:path");
  const html=fs.readFileSync(path.join(__dirname,"index.html"),"utf8");
  const script=fs.readFileSync(path.join(__dirname,"app.js"),"utf8");
  const ids=[...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
  assert.equal(ids.length,new Set(ids).size);
  for(const [,id] of script.matchAll(/\$\("([^"]+)"\)/g))assert.ok(ids.includes(id),"Missing id: "+id);
  assert.ok(!/<(?:script|link)[^>]*(?:src|href)="https?:/i.test(html));
  assert.ok(!/\.innerHTML\s*=/.test(script));
  assert.ok(!/\beval\(/.test(script));
});

test("evidence labels never claim unrecorded full body access",()=>{
 const persona={topic:"sports",coverage:"Sports articles"};
 assert.match(evidenceLabel(null,"2026-12-30",persona),/not recorded/);
 assert.match(evidenceLabel({evidence:{days:[{news_date:"2026-12-30",topics:{sports:{full:1,total:2}}}]}},"2026-12-30",persona),/1\/2 full bodies/);
});
test("paired baseline summary reports a regression and missed target honestly",()=>{
 const s=compareSummary({summary:{baseline:{mean_distance_to_target_band:1,within_5_6:5,total_persona_plays:9},final:{mean_distance_to_target_band:2,within_5_6:3,total_persona_plays:9}}});
 assert.equal(s.status,"Regressed");assert.equal(s.fullyMet,false);assert.equal(s.finalText,"3/9");
});

test("check feedback uses accurate singular/plural and completion messages",()=>{
  assert.equal(checkFeedback(0,1,26),"0 correct of 26 cells. 1 filled cell needs another look.");
  assert.equal(checkFeedback(2,2,26),"2 correct of 26 cells. 0 filled cells need another look.");
  assert.equal(checkFeedback(26,26,26),"All cells correct. Puzzle complete!");
});
