"use strict";

const PERSONAS = [
  { key: "sports_fan", label: "Sports fan", className: "sports", limit: 3, topic: "sports", coverage: "Sports articles" },
  { key: "entertainment_fan", label: "Entertainment fan", className: "entertainment", limit: 4, topic: "entertainment", coverage: "Entertainment articles" },
  { key: "current_affairs_fan", label: "Current affairs fan", className: "current", limit: 6, topic: "current_affairs", coverage: "Politics, business & tech articles" }
];
const key = (r,c) => r + "," + c;
const cellKey = (word, offset) => key(word.row - 1 + (word.direction === "down" ? offset : 0), word.col - 1 + (word.direction === "across" ? offset : 0));
const wordCells = word => Array.from(word.answer, (_,i) => cellKey(word,i));
function safeURL(value) {
  try { const url = new URL(value); return ["https:","http:"].includes(url.protocol) && !url.username && !url.password ? url.href : null; }
  catch { return null; }
}
function validatePuzzle(p) {
  if (!p || typeof p !== "object" || typeof p.news_date !== "string" || !Array.isArray(p.grid) || p.grid.length !== 9 || p.grid.some(row => typeof row !== "string" || !/^[A-Z#]{9}$/.test(row)) || !Array.isArray(p.words) || p.words.length !== 8) throw new Error("Unexpected puzzle structure.");
  const seen = new Set(), cells = new Set();
  for (const w of p.words) {
    if (typeof w.id !== "string" || !/^\d+[AD]$/.test(w.id) || seen.has(w.id) || !["across","down"].includes(w.direction) || !Number.isInteger(w.row) || !Number.isInteger(w.col) || !/^[A-Z]{3,9}$/.test(w.answer) || typeof w.clue !== "string") throw new Error("Invalid word definition.");
    seen.add(w.id);
    wordCells(w).forEach((k,i) => {
      const [r,c] = k.split(",").map(Number);
      if (p.grid[r]?.[c] !== w.answer[i]) throw new Error("A grid entry does not match its word.");
      cells.add(k);
    });
  }
  for (let r=0;r<9;r++) for (let c=0;c<9;c++) if (p.grid[r][c] !== "#" && !cells.has(key(r,c))) throw new Error("A letter is not in a word.");
  return p;
}
function dateText(value) {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return "Date unavailable";
  const d = new Date(value + "T00:00:00Z");
  return isNaN(d) ? value : new Intl.DateTimeFormat("en-GB",{day:"numeric",month:"short",year:"numeric",timeZone:"UTC"}).format(d);
}
function rating(score) { return score < 5 ? "Below target" : score <= 6 ? "In target" : "Above target"; }
function scoreFor(entry,keyName) {
  const value = entry?.scores?.[keyName] ?? entry?.[keyName] ?? entry?.plays?.find(p=>p.persona===keyName)?.words_solved;
  return Number.isInteger(value) && value>=0 && value<=8 ? value : null;
}
function evidenceLabel(log,date,persona) {
  const stats=log?.evidence?.days?.find(d=>d.news_date===date)?.topics?.[persona.topic];
  if (!stats || !Number.isInteger(stats.total) || !Number.isInteger(stats.full)) return persona.coverage+" (body coverage not recorded) · headlines only for other topics";
  if (stats.total===0) return persona.coverage+" (no own-topic articles) · headlines only for other topics";
  return persona.coverage+" ("+stats.full+"/"+stats.total+" full bodies) · headlines only for other topics";
}
function checkFeedback(solved,filled,total) {
  if(solved===total) return "All cells correct. Puzzle complete!";
  const incorrect=filled-solved;
  return solved+" correct of "+total+" cells. "+incorrect+(incorrect===1?" filled cell needs":" filled cells need")+" another look.";
}
function compareSummary(log) {
  const a=log?.summary?.baseline, b=log?.summary?.final;
  if (!a || !b || !Number.isFinite(a.mean_distance_to_target_band) || !Number.isFinite(b.mean_distance_to_target_band) || !Number.isInteger(a.within_5_6) || !Number.isInteger(b.within_5_6) || !Number.isInteger(b.total_persona_plays) || !Number.isInteger(a.total_persona_plays)) return null;
  return {baseline:a.mean_distance_to_target_band, final:b.mean_distance_to_target_band, baselineText:a.within_5_6+"/"+a.total_persona_plays, finalText:b.within_5_6+"/"+b.total_persona_plays, status:b.mean_distance_to_target_band<a.mean_distance_to_target_band?"Improved":b.mean_distance_to_target_band>a.mean_distance_to_target_band?"Regressed":"No change", fullyMet:b.within_5_6===b.total_persona_plays};
}
function formatChange(value) {
  if (value === undefined || value === null) return "Not recorded";
  if (typeof value === "string") return value;
  if (Array.isArray(value)) return value.map(formatChange).join(" · ") || "No changes recorded";
  if (typeof value === "object") return Object.entries(value).map(([k,v])=>k.replaceAll("_"," ")+": "+(typeof v==="object" ? JSON.stringify(v) : String(v))).join(" · ");
  return String(value);
}
if (typeof module !== "undefined" && module.exports) module.exports={validatePuzzle,wordCells,safeURL,rating,scoreFor,formatChange,dateText,evidenceLabel,compareSummary,checkFeedback};

if (typeof document !== "undefined") (() => {
  const $ = id => document.getElementById(id);
  const el = (tag,cls,text) => {
    const node=document.createElement(tag);
    if (cls) node.className=cls;
    if (text!==undefined) node.textContent=String(text);
    return node;
  };
  const replace=(node, ...children)=>node.replaceChildren(...children);
  const state={puzzles:[],puzzle:null,log:null,inputs:new Map(),wordMap:new Map(),active:null,current:null,revealed:false,view:"play"};
  const select=$("puzzle-select");
  const setMessage=(message)=>{$("play-feedback").textContent=message;};
  const wordSort=(a,b)=>parseInt(a.id,10)-parseInt(b.id,10)||a.id.localeCompare(b.id);
  function progress(){
    const filled=[...state.inputs.values()].filter(input=>input.value!=="").length;
    const total=state.inputs.size;
    $("progress-label").textContent=filled+" / "+total;
    $("progress-fill").style.width=(total?filled/total*100:0)+"%";
  }
  function clearMarks(){ for(const input of state.inputs.values()) input.parentElement.classList.remove("correct","incorrect"); }
  function markActive(focus=false){
    const activeCells=new Set(state.active?wordCells(state.active):[]);
    for(const [k,input] of state.inputs){
      input.parentElement.classList.toggle("active-word",activeCells.has(k));
      input.parentElement.classList.toggle("current",k===state.current);
    }
    document.querySelectorAll(".clue-row").forEach(row=>row.setAttribute("aria-pressed",String(row.dataset.word===state.active?.id)));
    const c=$("active-clue");
    c.textContent=state.active ? state.active.id+" · "+state.active.clue+" ("+state.active.answer.length+")" : "Choose a clue to begin";
    if(focus && state.current) state.inputs.get(state.current)?.focus({preventScroll:true});
  }
  function chooseWord(word, focus=true){
    state.active=word;
    const cells=wordCells(word);
    state.current=cells.find(k=>!state.inputs.get(k)?.value) ?? cells[0];
    markActive(focus);
  }
  function selectCell(k, cycle=false){
    const candidates=state.wordMap.get(k)??[];
    if(!candidates.length)return;
    if(cycle && state.current===k && candidates.length>1){
      const next=candidates[(candidates.findIndex(w=>w.id===state.active?.id)+1)%candidates.length];
      state.active=next;
    }else if(!candidates.some(w=>w.id===state.active?.id)){
      state.active=candidates.find(w=>w.direction===state.active?.direction)??candidates[0];
    }
    state.current=k;markActive();
  }
  function directionSwitch(){
    const words=state.wordMap.get(state.current)??[];
    if(words.length>1){state.active=words.find(w=>w.id!==state.active?.id)??words[0];markActive();setMessage(state.active.direction==="across"?"Across selected.":"Down selected.");}
  }
  function nextInWord(delta){
    if(!state.active)return;
    const cells=wordCells(state.active), index=cells.indexOf(state.current)+delta;
    if(index>=0 && index<cells.length){state.current=cells[index];markActive(true);}
  }
  function move(dr,dc){
    if(!state.current)return;
    let [r,c]=state.current.split(",").map(Number);
    const direction=dc?"across":"down";
    for(let step=0;step<9;step++){
      r+=dr;c+=dc;if(r<0||r>8||c<0||c>8)return;
      const k=key(r,c);if(!state.inputs.has(k))continue;
      state.active=(state.wordMap.get(k)??[]).find(w=>w.direction===direction)??state.active;
      selectCell(k);markActive(true);return;
    }
  }
  function applyInput(input,k,value){
    if(state.revealed){input.value=state.puzzle.grid[Number(k.split(",")[0])][Number(k.split(",")[1])];return;}
    const char=String(value).toUpperCase().replace(/[^A-Z]/g,"").slice(-1);
    input.value=char;clearMarks();setMessage("");progress();
    if(char)nextInWord(1);
  }
  function renderGrid(){
    const grid=$("crossword-grid");grid.replaceChildren();state.inputs=new Map();state.wordMap=new Map();state.active=null;state.current=null;state.revealed=false;
    $("reveal").setAttribute("aria-pressed","false");$("reveal").textContent="Reveal answers";
    $("check").disabled=false;$("grid-badge").textContent="9 × 9";setMessage("");
    const numbers=new Map();
    for(const word of [...state.puzzle.words].sort(wordSort)){
      for(const k of wordCells(word)){if(!state.wordMap.has(k))state.wordMap.set(k,[]);state.wordMap.get(k).push(word);}
      numbers.set(key(word.row-1,word.col-1),String(parseInt(word.id,10)));
    }
    for(let r=0;r<9;r++)for(let c=0;c<9;c++){
      const k=key(r,c),char=state.puzzle.grid[r][c],cell=el("div",char==="#"?"cell block":"cell");
      if(char==="#"){cell.setAttribute("aria-hidden","true");grid.append(cell);continue;}
      if(numbers.has(k)){const num=el("span","number",numbers.get(k));num.setAttribute("aria-hidden","true");cell.append(num);}
      const input=el("input");input.type="text";input.maxLength=1;input.autocomplete="off";input.spellcheck=false;input.autocapitalize="characters";input.inputMode="text";
      input.setAttribute("aria-label","Row "+(r+1)+", column "+(c+1)+(numbers.has(k)?", clue "+numbers.get(k):""));
      input.addEventListener("focus",()=>{selectCell(k);input.select();});
      input.addEventListener("pointerdown",()=>{if(document.activeElement===input)selectCell(k,true);});
      input.addEventListener("input",()=>applyInput(input,k,input.value));
      input.addEventListener("keydown",event=>{
        const arrow={"ArrowLeft":[0,-1],"ArrowRight":[0,1],"ArrowUp":[-1,0],"ArrowDown":[1,0]}[event.key];
        if(arrow){event.preventDefault();move(...arrow);}
        else if(event.key==="Enter"||event.key===" "){event.preventDefault();directionSwitch();}
        else if(event.key==="Backspace"&&!state.revealed){event.preventDefault();if(input.value){input.value="";clearMarks();setMessage("");progress();}else{nextInWord(-1);const previous=state.inputs.get(state.current);if(previous){previous.value="";progress();}}}
        else if(/^[A-Za-z]$/.test(event.key)&&!event.ctrlKey&&!event.metaKey&&!event.altKey){event.preventDefault();applyInput(input,k,event.key);}
      });
      state.inputs.set(k,input);cell.append(input);grid.append(cell);
    }
    chooseWord([...state.puzzle.words].sort(wordSort)[0],false);progress();
  }
  function renderClues(){
    const clues=$("clues");clues.replaceChildren();$("clue-count").textContent=state.puzzle.words.length+" clues";
    for (const direction of ["across","down"]){
      const group=el("section","clue-group");group.append(el("h3",null,direction==="across"?"Across":"Down"));
      const words=state.puzzle.words.filter(w=>w.direction===direction).sort(wordSort);
      words.forEach(w=>{
        const btn=el("button","clue-row");btn.type="button";btn.dataset.word=w.id;btn.setAttribute("aria-pressed",String(state.active?.id===w.id));
        btn.append(el("span","clue-num",w.id),el("span",null,w.clue),el("span","clue-length","("+w.answer.length+")"));
        btn.addEventListener("click",()=>chooseWord(w));group.append(btn);
      });
      clues.append(group);
    }
    markActive();
    const sourceList=$("sources");sourceList.replaceChildren();const seen=new Set();
    for (const w of state.puzzle.words){
      const source=w.source;if(!source||seen.has(source.url))continue;
      seen.add(source.url);const item=el("div","source-item");const url=safeURL(source.url);
      if(url){const a=el("a",null,source.title||"Source article");a.href=url;a.target="_blank";a.rel="noopener noreferrer";item.append(a);}
      else item.append(el("span",null,source.title||"Source article"));
      item.append(el("small",null,dateText(source.published_date)));sourceList.append(item);
    }
    document.querySelector("details.provenance").open=false;
  }
  function renderPersona(){
    const container=$("persona-cards");container.replaceChildren();
    for(const p of PERSONAS){
      const play=state.puzzle.plays?.find(item=>item.persona===p.key), value=play?.words_solved;
      const card=el("article","persona-card");card.append(el("div","persona-name",p.label));
      const metric=el("div","persona-metric",Number.isInteger(value)?value:"—");metric.append(el("small",null," / 8"));card.append(metric);
      const segments=el("div","score-segments");segments.setAttribute("aria-hidden","true");
      for(let i=0;i<8;i++)segments.append(el("span",Number.isInteger(value)&&value>i?"filled":null));
      card.append(segments);
      const status=Number.isInteger(value)?rating(value):"No trace";
      card.append(el("span","persona-status"+(value>=5&&value<=6?" target":value>6?" over":""),status));
      card.append(el("p","muted",evidenceLabel(state.log,state.puzzle.news_date,p)+" · "+p.limit+" consecutive misses to stop"+(play?" · "+(play.gave_up?"Gave up":"Finished"):"")));
      container.append(card);
    }
  }
  function renderTraces(){
    const trace=$("trace-content");trace.replaceChildren();const play=state.puzzle.plays?.find(p=>p.persona===$("trace-select").value);
    if(!play||!Array.isArray(play.attempts)){trace.append(el("p","empty-state","No trace was recorded for this persona."));return;}
    const wrap=el("div","table-wrap"),table=el("table"),head=el("thead"),hr=el("tr");
    ["Attempt","Clue","Guess","Outcome"].forEach(v=>hr.append(el("th",null,v)));head.append(hr);table.append(head);
    const body=el("tbody");
    for(const [index,attempt] of play.attempts.entries()){
      const word=state.puzzle.words.find(w=>w.id===attempt.word),guess=typeof attempt.guess==="string"?attempt.guess:"";
      const row=el("tr");row.append(el("td",null,index+1),el("td",null,attempt.word||"—"),el("td",null,guess||"No guess"));
      const matched=!!word&&guess===word.answer;
      row.append(el("td",matched?"trace-correct":"trace-miss",matched?"Correct":guess?"Miss":"No answer"));body.append(row);
    }table.append(body);wrap.append(table);
    trace.append(wrap,el("p","muted",play.words_solved+" / 8 solved · "+(play.gave_up?"Stopped at miss limit":"Did not reach miss limit")));
  }
  function renderTraining(){
    const chart=$("training-chart"),tableHost=$("training-table");chart.replaceChildren();tableHost.replaceChildren();
    const summary=$("benchmark-summary");summary.replaceChildren();
    const benchmark=compareSummary(state.log);
    if(benchmark){
      const box=el("div","benchmark-grid");
      for(const [label,metric] of [["Initial target-band loss",benchmark.baseline.toFixed(2)],["Frozen target-band loss",benchmark.final.toFixed(2)],["Final plays in target",benchmark.finalText]]){
        const tile=el("div","benchmark-tile");tile.append(el("span","muted",label),el("strong",null,metric));box.append(tile);
      }
      summary.append(box,el("p","muted",benchmark.status+" versus initial policy on the same dates. Target coverage: "+benchmark.baselineText+" at baseline → "+benchmark.finalText+" final. "+(benchmark.fullyMet?"Every final persona play reached 5–6.":"The target was not fully met.")+" Lower target-band loss is better."));
    }
    const rounds=Array.isArray(state.log)?state.log:state.log?.rounds;
    if(!Array.isArray(rounds)||!rounds.length){$("training-note").textContent="No improvement log available. Run the engine to produce outputs/improvement_log.json.";return;}
    $("training-note").textContent="The shaded band marks the 5–6 word target. The table records the creator's actual policy adjustments.";
    const graph=el("div","chart");
    graph.setAttribute("role","img");graph.setAttribute("aria-label","Training round scores, with exact values in the table below.");
    for(const [index,round] of rounds.entries()){
      const group=el("div","chart-group"),column=el("div","chart-column");
      for(const p of PERSONAS){
        const score=scoreFor(round,p.key),bar=el("div","bar "+p.className);
        if(score===null){bar.style.opacity="0";bar.style.height="0%";}else{bar.style.height=score/8*100+"%";bar.append(el("b",null,score));}
        column.append(bar);
      }
      group.append(column,el("div","chart-label","Round "+(round.round??index+1)));graph.append(group);
    }
    const legend=el("div","chart-legend");["#278577","#b17d45","#607f9d"].forEach((color,i)=>{const entry=el("span",null,PERSONAS[i].label);entry.style.setProperty("--c",color);legend.append(entry);});
    chart.append(graph,legend);
    const wrap=el("div","table-wrap"),table=el("table"),head=el("thead"),tr=el("tr"),body=el("tbody");
    ["Round / date","Sports","Entertainment","Current affairs","Observed update","Loss"].forEach(s=>tr.append(el("th",null,s)));head.append(tr);table.append(head);
    rounds.forEach((r,i)=>{
      const row=el("tr");row.append(el("td",null,"R"+(r.round??i+1)+" · "+dateText(r.news_date??r.date)));
      PERSONAS.forEach(p=>row.append(el("td","score",scoreFor(r,p.key)??"—")));
      row.append(el("td",null,formatChange(r.changes??r.update??r.adjustments)),el("td",null,typeof r.loss==="number"?r.loss.toFixed(2):"—"));body.append(row);
    });table.append(body);wrap.append(table);tableHost.append(wrap);
    if(Array.isArray(state.log?.holdout)&&state.log.holdout.length){
      const h=el("p","muted","Held-out scores are shown on each puzzle. The creator remains frozen during those final evaluations.");tableHost.append(h);
    }
  }
  function renderPuzzle(puzzle){state.puzzle=puzzle;$("puzzle-heading").textContent=dateText(puzzle.news_date);renderGrid();renderClues();renderPersona();renderTraces();setView(state.view);}
  function setView(view){
    state.view=view;$("play-tab").setAttribute("aria-pressed",String(view==="play"));$("analysis-tab").setAttribute("aria-pressed",String(view==="analysis"));
    $("play-panel").hidden=view!=="play"||!state.puzzle;$("analysis-panel").hidden=view!=="analysis"||!state.puzzle;
  }
  $("play-tab").addEventListener("click",()=>setView("play"));$("analysis-tab").addEventListener("click",()=>setView("analysis"));
  $("trace-select").addEventListener("change",()=>{if(state.puzzle)renderTraces();});
  $("reset").addEventListener("click",()=>{if(!state.puzzle)return;renderGrid();renderClues();setMessage("Puzzle reset.");});
  $("check").addEventListener("click",()=>{
    if(!state.puzzle||state.revealed)return;
    let solved=0,filled=0;
    for(const [k,input] of state.inputs){const [r,c]=k.split(",").map(Number),correct=input.value===state.puzzle.grid[r][c];input.parentElement.classList.toggle("correct",correct);input.parentElement.classList.toggle("incorrect",!!input.value&&!correct);if(input.value)filled++;if(correct)solved++;}
    setMessage(checkFeedback(solved,filled,state.inputs.size));
  });
  $("reveal").addEventListener("click",()=>{
    if(!state.puzzle)return;
    if(state.revealed){renderGrid();renderClues();setMessage("Answers hidden. Puzzle reset.");return;}
    state.revealed=true;clearMarks();for(const [k,input] of state.inputs){const[r,c]=k.split(",").map(Number);input.value=state.puzzle.grid[r][c];input.readOnly=true;}progress();$("reveal").textContent="Hide & reset";$("reveal").setAttribute("aria-pressed","true");$("check").disabled=true;setMessage("Answers revealed. Hide and reset to play again.");
  });
  select.addEventListener("change",()=>{const p=state.puzzles[Number(select.value)];if(p)renderPuzzle(p);});
  async function fetchJSON(path){const response=await fetch(path,{cache:"no-store"});if(!response.ok)throw new Error("Missing artifact "+path);return response.json();}
  async function init(){
    const [puzzles,log]=await Promise.all([
      Promise.allSettled([1,2,3].map(n=>fetchJSON("../outputs/final-"+n+".json").then(validatePuzzle))),
      fetchJSON("../outputs/improvement_log.json").catch(()=>null)
    ]);
    state.puzzles=puzzles.filter(r=>r.status==="fulfilled").map(r=>r.value);state.log=log;renderTraining();
    if(!state.puzzles.length){$("load-status").textContent="No valid generated puzzles found. Run the engine first, then serve the project root with python -m http.server 8000 and open /ui/.";return;}
    select.replaceChildren();state.puzzles.forEach((p,i)=>{const opt=el("option",null,dateText(p.news_date));opt.value=String(i);select.append(opt);});
    select.disabled=false;select.value="0";$("load-status").textContent=state.puzzles.length===3?"":state.puzzles.length+" of 3 final puzzle files loaded. Missing or invalid artifacts were not displayed.";
    renderPuzzle(state.puzzles[0]);
  }
  init().catch(()=>{$("load-status").textContent="The artifacts could not be loaded. Check the local server and generated files.";});
})();
