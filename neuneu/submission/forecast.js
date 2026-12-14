const $=id=>document.getElementById(id);
const size=$('size'), task=$('task'), plot=$('plot');
const colors=['#123e3d','#bd470b','#6642ca','#026c95','#ac225b'];
const names=['Actual','You','NeuNeu','LC-PFN','Logistic'];
const fmt=x=>(x*100).toFixed(2)+'%';
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
let steps,cut,truth,neural,lc,logistic,matched,knots,guess,shown,drag,scale;
for(const s of Object.keys(dataset))size.add(new Option(s,s));
size.value='300M';
for(const key of Object.keys(dataset[size.value].tasks)){
 const title=key==='hellaswag'?'HellaSwag':key.replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase()).replace(/^Arc /,'ARC ').replace(/^Mmlu /,'MMLU · ');
 task.add(new Option(title,key));
}
task.value='arc_easy';
function start(){
 const d=dataset[size.value];
 steps=d.steps;cut=d.cut;
 [truth,neural,lc]=d.tasks[task.value];
 logistic=selectedBaseline();
 matched=logistic.flatMap((v,i)=>v===null?[]:[i]);
 $('advantage').hidden=true;
 shown=false; drag=null;
 knots=[cut-1,...[1,2,3].map(k=>cut-1+Math.round((steps.length-cut)*k/3))];
 guess=knots.map(()=>truth[cut-1]);
 $('controls').hidden=false;$('scores').hidden=true;$('scores').replaceChildren();
 $('controls').innerHTML=knots.slice(1).map((i,j)=>'<label>Step '+steps[i].toLocaleString('en-US')+' <output></output><input type="range" min="0" max="1000" aria-label="Predicted accuracy at step '+steps[i]+'"></label>').join('');
 sliders().forEach((el,j)=>el.oninput=()=>{guess[j+1]=+el.value/1000;draw()});
 $('go').textContent='Reveal results →';
 $('reset').textContent='Reset';
 $('hint').textContent='Drag the three orange points or adjust the sliders. A flat line predicts no change.';
 draw();
}
function sliders(){return [...$('controls').querySelectorAll('input')]}
function predict(i){
 const j=knots.findIndex(k=>k>=i);
 if(!j)return guess[0];
 const t=(steps[i]-steps[knots[j-1]])/(steps[knots[j]]-steps[knots[j-1]]);
 return guess[j-1]+t*(guess[j]-guess[j-1]);
}
function draw(){
 if (!steps || !plot.clientWidth || !plot.clientHeight) return;
 const w=plot.clientWidth,h=plot.clientHeight,L=42,R=w-19,B=h-40,T=37;
 const x=i=>L+(R-L)*(steps[i]-steps[0])/(steps.at(-1)-steps[0]);
 const prefix=truth.slice(0,cut), last=prefix.at(-1);
 const values=shown?[...truth,...neural,...lc,...logistic.filter(v=>v!==null),...guess]:[...prefix,...guess];
 const low=Math.floor(Math.min(...values,last-.12)*10)/10;
 const high=Math.ceil(Math.max(...values,last+.12)*10)/10;
 if(drag===null)scale=[Math.max(0,low),Math.min(1,high)];
 const [lo,hi]=scale,y=v=>B-(v-lo)*(B-T)/(hi-lo);
 plot.coords={x,y,inv:p=>clamp(lo+(B-p)*(hi-lo)/(B-T),0,1)};
 const anchor=x(cut-1);
 const user=steps.map((_,i)=>predict(i));
 const lines=[shown?truth:prefix,user.slice(cut-1),[last,...neural],[last,...lc],[null,...logistic]];
 const shownNames=shown?names:['Observed','Your forecast'];
 $('legend').innerHTML=shownNames.map((n,j)=>'<span class="key" style="--c:'+colors[j]+'">'+n+'</span>').join('');
 $('count').textContent=cut+' observed · '+(shown?matched.length+' scored':(steps.length-cut)+' hidden');
 const label=(a,b,s,align='middle')=>'<text x="'+a+'" y="'+b+'" text-anchor="'+align+'" fill="#45635f" font-size="12">'+s+'</text>';
 let svg='<rect x="'+anchor+'" y="'+T+'" width="'+(R-anchor)+'" height="'+(B-T)+'" fill="'+(shown?'#f2f6f6':'#fff6e9')+'"/>';
 svg+=label(L,22,'Accuracy','start')+label(R,22,shown?'Forecast period':'Draw your guess →','end');
 for(let k=0;k<=4;k++){
  const v=lo+k*(hi-lo)/4,p=y(v);
  svg+='<path stroke="#dce5e3" d="M'+L+' '+p+'H'+R+'"/>'+label(L-6,p+4,+(v*100).toFixed(1)+'%','end');
 }
 svg+='<path stroke="#829792" stroke-dasharray="3 4" d="M'+anchor+' '+T+'V'+B+'"/>';
 svg+=(anchor-L>62?label(L,B+18,stepLabel(steps[0]),'start'):'')+label(anchor,B+18,stepLabel(steps[cut-1]))+label(R,B+18,stepLabel(steps.at(-1)),'end')+label((L+R)/2,h-2,'Training step');
 for(const j of shown?[3,2,1,0]:[0,1]){
  const points=lines[j].map((v,i)=>[x(i+(j?cut-1:0)),y(v)]);
  svg+='<polyline fill="none" stroke="'+colors[j]+'" stroke-width="'+(j===0?3:2.5)+'" stroke-linejoin="round" stroke-dasharray="'+['none','7 4','none','2 3'][j]+'" points="'+points.join(' ')+'"/>';
  if(!j)for(const [a,b] of points)svg+='<circle cx="'+a+'" cy="'+b+'" r="3.2" fill="'+colors[j]+'"/>';
 }
 if(!shown)sliders().forEach((el,j)=>{
  const v=guess[j+1];
  el.value=Math.round(v*1000);el.setAttribute('aria-valuetext',fmt(v));
  el.previousElementSibling.textContent=fmt(v);
  svg+='<circle cx="'+x(knots[j+1])+'" cy="'+y(v)+'" r="8" stroke="#bd470b" stroke-width="4" fill="white" style="cursor:ns-resize"/>';
 });
 if(shown){
  let path='';
  logistic.forEach((v,i)=>{
   const a=x(cut+i);
   if(v===null){
    svg+='<path stroke="#976620" d="M'+(a-3)+' '+(B-6)+'l6 6m0 -6l-6 6"/>';
    return;
   }
   path+=(i && logistic[i-1]!==null?'L':'M')+a+' '+y(v);
   svg+='<rect width="5" height="5" x="'+(a-2.5)+'" y="'+(y(v)-2.5)+'" fill="'+colors[4]+'"/>';
  });
  svg+='<path data-series="logistic" d="'+path+'" fill="none" stroke="'+colors[4]+'" stroke-width="2"/>';
 }
 plot.innerHTML=svg;
 $('table').innerHTML='<caption>'+size.value+' · '+task.selectedOptions[0].text+' · accuracy at each checkpoint'+(shown?' · Logistic with '+$('lossChoice').selectedOptions[0].text:'')+'</caption><thead><tr><th>Step</th>'+shownNames.map(n=>'<th>'+n+'</th>').join('')+'</tr></thead><tbody>'+lines[0].map((v,i)=>'<tr'+(shown&&logistic[i-cut]===null?' class="excluded"':'')+'><td>'+steps[i]+'</td><td>'+fmt(v)+'</td>'+(shown?[user[i],neural[i-cut],lc[i-cut],logistic[i-cut]].map(t=>'<td>'+(i<cut?'—':t===null?'Skipped':fmt(t))+'</td>').join(''):'<td>—</td>')+'</tr>').join('')+'</tbody>';
}
function move(e){
 if(drag===null||e.pointerId!==drag.id)return;
 guess[drag.j]=Math.round(1000*plot.coords.inv(e.clientY-plot.getBoundingClientRect().top))/1000;
 draw();
}
plot.onpointerdown=e=>{
 if(shown||drag!==null)return;
 if(!plot.coords)return;
 const px=e.clientX-plot.getBoundingClientRect().left;
 if(px<plot.coords.x(cut-1))return;
 const distance=j=>Math.abs(plot.coords.x(knots[j])-px);
 drag={id:e.pointerId,j:[1,2,3].sort((a,b)=>distance(a)-distance(b))[0]};
 plot.setPointerCapture(e.pointerId);move(e);
};
plot.onpointermove=move;
plot.onlostpointercapture=()=>{drag=null;draw()};
function selectedBaseline(){
 return dataset[size.value].tasks[task.value][$('lossChoice').value==='pile'?3:4];
}
function reveal(){
 shown=true;drag=null;
 logistic=selectedBaseline();
 const actual=truth.slice(cut);
 const errors=[actual.map((_,i)=>predict(i+cut)),neural,lc,logistic].map(arr=>
  100*matched.reduce((s,i)=>s+Math.abs(arr[i]-actual[i]),0)/matched.length);
 $('scores').innerHTML=errors.map((v,i)=>'<div style="color:'+colors[i+1]+'">'+names[i+1]+'<strong>'+v.toFixed(2)+' pp</strong></div>').join('');
 $('controls').hidden=true;$('scores').hidden=false;
 const best=errors.indexOf(Math.min(...errors));
 $('advantage').hidden=false;
 $('lossNote').textContent=($('lossChoice').value==='pile'
   ? 'Measured future loss on one text collection, the Pile.'
   : 'Mean of measured future losses on ten validation sets.')+
 (matched.length<actual.length?' × marks 11,250 and 22,500. Missing loss leaves 26 of 28 steps for everyone.':'');
 const misses=matched.map(i=>predict(i+cut)-actual[i]);
 const worst=misses.reduce((a,b,i)=>Math.abs(b)>Math.abs(misses[a])?i:a,0);
 const gap=misses[worst];
 $('hint').textContent=['You were','NeuNeu was','LC-PFN was','Logistic was'][best]+' closest. Lower error is better. Your biggest miss was '+(100*Math.abs(gap)).toFixed(1)+' percentage points (pp) too '+(gap>0?'high':'low')+' at step '+steps[cut+matched[worst]].toLocaleString('en-US')+'.';
 $('go').textContent='Next curve →';$('reset').textContent='Retry';
 draw();
}
function shuffle(){
 const n=task.length, k=size.selectedIndex*n+task.selectedIndex;
 const next=(k+1+Math.floor(Math.random()*(n*size.length-1)))%(n*size.length);
 size.selectedIndex=Math.floor(next/n);task.selectedIndex=next%n;start();
}
$('go').onclick=()=>shown?shuffle():reveal();
$('mix').onclick=shuffle;
$('lossChoice').onchange=()=>{if(shown)reveal()};
$('reset').onclick=size.onchange=task.onchange=start;

// Same model and anchor, two real test trajectories. The summary uses all future observations.
const example = dataset['300M'];
const tasks = ['hellaswag', 'mmlu_formal_logic'];
const labels = ['HellaSwag', 'Formal Logic'];
const curves = tasks.map(key => example.tasks[key][0]);
const mean = vals => vals.reduce((total, v) => total + v, 0) / vals.length;
const pairPct = v => (100 * v).toFixed(2) + '%';
const stepLabel = v => v.toLocaleString('en-US');
const pairChart = $('pairedPlot');
const split = example.cut - 1;
const pairColors = ['#00715d', '#b2470e'];
let answered = false;
let cursor = split;
let pickStep;
$('shared').textContent = pairPct(curves[0][split]);

function pairReadout(i) {
  cursor = i;
  const values = curves.map(curve => pairPct(curve[i]));
  $('hellaAcc').textContent = values[0];
  $('logicAcc').textContent = values[1];
  $('currentStep').textContent = 'Step ' + stepLabel(example.steps[i]);
  pairChart.setAttribute('aria-valuenow', i + 1);
  pairChart.setAttribute('aria-valuetext', $('currentStep').textContent +
    ', HellaSwag ' + values[0] + ', Formal Logic ' + values[1]);
}

function drawPair() {
  const width = pairChart.clientWidth, height = pairChart.clientHeight;
  if (!width || !height) return;
  const compact = width < 460;
  const L = 38, R = width - 14, T = 28, B = height - 37;
  const end = answered ? example.steps.length - 1 : split;
  const step = example.steps;
  const x = i => L + (step[i] - step[0]) * (R - L) / (step[end] - step[0]);
  // A fixed, shared vertical scale keeps the early and late curves comparable.
  const y = v => B - (v - .22) * (B - T) / .16;
  const text = (a, b, value, align = 'middle', style = '') =>
    '<text x="' + a + '" y="' + b + '" text-anchor="' + align + '" class="' + style + '">' + value + '</text>';
  const line = (a,b,c,d,color,dash='') =>
    '<line x1="'+a+'" y1="'+b+'" x2="'+c+'" y2="'+d+'" stroke="'+color+'" stroke-dasharray="'+dash+'"/>';
  // Before the reveal the x-axis shows only the eight visible points.
  let svg = text(L, 15, 'Accuracy', 'start', 'chart-title') +
    text(R, 15, answered ? '28 later checkpoints' : '8 early checkpoints', 'end');
  if (answered) {
    svg += '<rect x="'+x(split)+'" y="'+T+'" width="'+(R-x(split))+'" height="'+(B-T)+'" fill="#f1f6f4"/>';
    svg += line(x(split), T, x(split), B, '#5d7974', '4 4');
  }
  for (let i=0; i<=4; i++) {
    const tick = 22 + i * 4, pos = y(tick/100);
    svg += line(L,pos,R,pos,'#dce5e0') + text(L-6,pos+4,tick+'%','end');
  }
  const ticks = answered ? (compact ? [split, 19, end] : [0, split, 15, 23, end]) :
    (compact ? [0, 3, end] : [0, 1, 3, 5, end]);
  for (const i of ticks) {
    svg += text(x(i),B+17,stepLabel(step[i]),i===0?'start':i===end?'end':'middle');
  }
  svg += text((L+R)/2, height-1, 'Training step');
  svg += line(x(cursor),T,x(cursor),B,'#81958e','3 3');
  curves.forEach((curve, series) => {
    const points = curve.slice(0,end+1).map((v,i)=>[x(i),y(v)]);
    const color = pairColors[series];
    svg += '<polyline fill="none" stroke="'+color+'" stroke-linejoin="round" stroke-linecap="round" stroke-width="2.8" stroke-dasharray="'+
      (series ? '6 5':'none')+'" points="'+points.join(' ')+'"/>';
    for (const [i,[px,py]] of points.entries()) {
      const r = i === cursor ? (series ? 4 : 7) : (answered && compact ? 2 : 3.4);
      const stroke = i === cursor ? 'white' : 'none';
      const shape = series ? '<rect x="'+(px-r)+'" y="'+(py-r)+'" width="'+2*r+'" height="'+2*r+'" rx="1"' :
        '<circle cx="'+px+'" cy="'+py+'" r="'+r+'"';
      svg += shape+' fill="'+color+'" stroke="'+stroke+'" stroke-width="1.5"/>';
    }
  });
  pairChart.innerHTML = svg;
  pairChart.setAttribute('aria-valuemax', end + 1);
  pairChart.setAttribute('aria-label', answered ? 'Compare all training steps' : 'Explore the early training steps');
  pairReadout(cursor);
  pickStep = px => Math.round(clamp((px-L)/(R-L), 0, 1) * end);
}
function inspectStep(i) {
  const next = clamp(i, 0, answered ? example.steps.length - 1 : split);
  if (cursor !== next) { cursor = next; drawPair(); }
}
pairChart.addEventListener('keydown', event => {
  const indices = { ArrowLeft: cursor-1, ArrowDown: cursor-1, ArrowRight: cursor+1,
    ArrowUp: cursor+1, Home: 0, End: example.steps.length-1 };
  if (!Object.hasOwn(indices,event.key)) return;
  event.preventDefault();
  inspectStep(indices[event.key]);
});
function pointerStep(event) {
  if (pickStep) inspectStep(pickStep(event.clientX - pairChart.getBoundingClientRect().left));
}
pairChart.addEventListener('pointerdown', event => {
  pairChart.setPointerCapture(event.pointerId);
  pointerStep(event);
});
pairChart.addEventListener('pointermove', pointerStep);
function updatePairTable() {
  const visible = example.steps.slice(0,answered ? undefined : example.cut);
  $('pairTable').innerHTML = '<caption>300M · '+visible.length+' observed checkpoints. Accuracy is rounded to two decimal places.</caption>'+
    '<thead><tr><th scope="col">Step</th><th scope="col">HellaSwag</th><th scope="col">Formal Logic</th></tr></thead><tbody>'+
    visible.map((v,i)=>'<tr><th scope="row">'+stepLabel(v)+'</th><td>'+pairPct(curves[0][i])+
      '</td><td>'+pairPct(curves[1][i])+'</td></tr>').join('')+'</tbody>';
}
function showPair(choice) {
  answered = choice !== null;
  $('ask').hidden = answered;
  $('outcome').hidden = !answered;
  cursor = answered ? example.steps.length - 1 : split;
  if (answered) {
    const means = curves.map(curve=>mean(curve.slice(example.cut)));
    const gap = 100 * (means[0]-means[1]);
    const winner = Math.abs(gap)<=1 ? 2 : gap>0 ? 0 : 1;
    $('feedback').textContent = choice===winner ? 'You got it' : 'You chose '+(labels[choice] || 'a tie');
    $('outcomeTitle').textContent = labels[winner]+' led by '+Math.abs(gap).toFixed(2)+' percentage points.';
    $('insight').textContent = 'HellaSwag rose overall. Formal Logic fluctuated and fell back. One score hid two different paths.';
    $('hellaMean').textContent = pairPct(means[0]);
    $('logicMean').textContent = pairPct(means[1]);
  } else {
    for (const id of ['feedback','outcomeTitle','insight','hellaMean','logicMean']) $(id).textContent='';
  }
  drawPair();
  updatePairTable();
}
for (const button of document.querySelectorAll('[data-pick]')) {
  button.onclick = () => {
    showPair(Number(button.dataset.pick));
    $('outcomeTitle').focus({preventScroll:true});
  };
}
$('again').onclick = () => {
  showPair(null);
  $('choices').firstElementChild.focus({preventScroll:true});
};
for (const button of document.querySelectorAll('[data-try]')) {
  button.onclick = () => {
    size.value = '300M';
    task.value = button.dataset.try;
    start();
    location.hash = 'forecast';
  };
}

// A controlled illustration. Loss is -ln(probability), so equal average
// losses do not imply equal probabilities at each word.
function wordExample() {
  const spread = Number($('variation').value) / 10;
  const words = ['The', 'small', 'dog', 'chased', 'a', 'ball'];
  const flat = [1, 1, 1, 1, 1, 1];
  const varied = [-1,1,-1,-1,1,1].map(sign => 1 + sign * spread);
  const strip = (title, values) =>
    '<div class="strip-head"><strong>'+title+'</strong><span>Mean loss '+mean(values).toFixed(2)+'</span></div>'+
    '<div class="strip">'+values.map((v,i)=>'<div><i style="height:'+v*50+'%"></i>'+
      '<strong>'+words[i]+'</strong><span>'+v.toFixed(1)+'</span></div>').join('')+'</div>';
  $('wordRows').innerHTML = strip('Model A · six words',flat) + strip('Model B · same words',varied);
  const low = (1-spread).toFixed(1), high = (1+spread).toFixed(1);
  $('variation').setAttribute('aria-valuetext', 'Model B word losses from '+low+' to '+high);
  $('wordSummary').textContent = spread ?
    'Both average 1.00. Model A assigns every word a probability of 37% (rounded). Model B ranges from '+
    Math.round(100*Math.exp(-1-spread))+'% to '+Math.round(100*Math.exp(-1+spread))+'%.' :
    'Both models assign every word the same probability. Move the slider right to make their patterns diverge.';
}
$('variation').oninput = wordExample;
$('openWords').onclick = () => { wordExample(); $('wordDemo').showModal(); };
$('detailsOpen').onclick = () => $('details').showModal();
function showTable() {
  const lab = !$('lab').hidden;
  $('pairTable').hidden = lab;
  $('table').hidden = !lab;
  $('tableTitle').textContent = lab ? 'Forecast checkpoints' : 'Two tasks at 300M';
  $('values').showModal();
  $('values').scrollTop = 0;
  $('values').querySelector('.tables').scrollTo(0, 0);
}
$('dataOpen').onclick = $('numbersOpen').onclick = showTable;
for (const button of document.querySelectorAll('.close')) {
  button.onclick = () => button.closest('dialog').close();
}
function route(focus=false) {
  const inLab = location.hash === '#forecast';
  $('guide').hidden = inLab;
  $('lab').hidden = $('numbersOpen').hidden = !inLab;
  $('compareLink').removeAttribute('aria-current');
  $('playLink').removeAttribute('aria-current');
  $(inLab ? 'playLink' : 'compareLink').setAttribute('aria-current', 'page');
  if (inLab) {
    if (!steps) start();
    else draw();
  } else drawPair();
  if (focus) {
    window.scrollTo(0,0);
    $(inLab ? 'labTitle' : 'guideTitle').focus({preventScroll:true});
  }
}
window.addEventListener('hashchange',()=>route(true));
showPair(null);
route();
new ResizeObserver(drawPair).observe(pairChart);
new ResizeObserver(draw).observe(plot);
