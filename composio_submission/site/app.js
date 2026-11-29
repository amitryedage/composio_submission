'use strict';
const {rows, patterns, report} = JSON.parse(document.getElementById('data').textContent);
const el = id => document.getElementById(id);
function node(tag, text, cls) {
  const n = document.createElement(tag);
  if (text !== undefined) n.textContent = text;
  if (cls) n.className = cls;
  return n;
}
const label = s => String(s ?? 'unresolved').replaceAll('_',' ');
const show = v => Array.isArray(v) ? v.map(label).join(', ') : label(v);
const value = (row,k) => row.final[k].value;
function link(url) {
  const a = node('a','Source');
  try {
    const u = new URL(url);
    if (u.protocol === 'https:') { a.href = u.href; a.textContent = u.hostname; a.target = '_blank'; a.rel='noopener noreferrer'; }
  } catch { a.textContent = 'Source unavailable'; }
  return a;
}
function option(select, value, title) {
  const o = node('option',title); o.value=value; el(select).append(o);
}
function gridRow(table, cells, heading=false) {
  const tr=node('tr');
  cells.forEach(text => tr.append(node(heading ? 'th':'td',text)));
  table.append(tr);
}
const known = k => rows.filter(r=>value(r,k)!==null).length;
el('lead').textContent = 'A source-linked review of developer access, authentication and integration feasibility across '+rows.length+' assigned app'+(rows.length===1?'':'s')+'.';
for (const [n,title] of [[rows.length,'Apps attempted'],[rows.filter(r=>r.sources.length).length,'Apps with retrieved pages'],[known('production_access'),'Production access classified'],[known('buildability'),'Buildability verdicts']]) {
  const d=node('div',undefined,'metric'); d.append(node('b',n),node('span',title)); el('metrics').append(d);
}
const auth = Object.entries(patterns.auth_methods).filter(([k])=>k!=='unresolved');
for (const [k,v] of auth.slice(0,5)) {
  const d=node('div',undefined,'bar'); const bar=node('i'); bar.style.width=(100*v/Math.max(1,auth[0][1]))+'%';
  d.append(node('span',label(k)),bar,node('b',v)); el('bars').append(d);
}
function insight(t) {el('insights').append(node('li',t));}
if(auth.length) insight(label(auth[0][0])+' was the most frequently detected auth method ('+auth[0][1]+' apps). Apps can support multiple methods.');
insight(known('production_access')+' of '+rows.length+' apps have enough evidence in this run to classify production access. Treat category comparisons as provisional.');
const commonBlock=Object.entries(patterns.main_blocker).find(([k])=>k!=='unresolved');
if(commonBlock) insight('The most frequently recorded blocker was '+label(commonBlock[0])+' ('+commonBlock[1]+' apps). '+known('main_blocker')+' apps have a classified blocker.');
insight(known('existing_mcp')+' apps have a documented MCP server in these sources. An unresolved MCP field means discovery was inconclusive.');
const verdicts=patterns.buildability;
insight((verdicts.ready_now||0)+' apps meet the ready-now rule. '+(verdicts.blocked_needs_outreach||0)+' have a documented external approval or outreach gate.');
insight('Versioned API specifications yielded operation counts for '+known('api_breadth')+' apps. The remaining API sizes need research.');
const gates=[...new Set(Object.values(patterns.categories).flatMap(x=>Object.keys(x)))].sort();
gridRow(el('matrix'),['Category',...gates.map(label)],true);
Object.entries(patterns.categories).forEach(([cat,v])=>gridRow(el('matrix'),[cat,...gates.map(k=>v[k]||0)]));
Object.keys(patterns.categories).forEach(c=>option('cat',c,c));
Object.keys(verdicts).forEach(v=>option('verdict',v,label(v)));
function detail(r) {
  const td=node('td'); td.colSpan=5; td.className='detail';
  td.append(node('h3',r.name),node('p',r.overview),node('p','Editorial overview · '+r.category,'tag'));
  for(const [k,it] of Object.entries(r.final)) {
    const d=node('details'), sum=node('summary',label(k)+' · '+show(it.value));
    d.append(sum,node('p',it.scope || it.reason || label(it.status),'muted'));
    for(const e of it.evidence) {
      d.append(link(e.url),node('small',' · '+e.retrieved_at.slice(0,10)),node('blockquote',e.snippet));
      if(e.method) d.append(node('p',it.operation_count+' operations in '+it.spec_title+'. '+e.method));
    }
    td.append(d);
  }
  const audit=node('details'); audit.append(node('summary','Source history and changes'));
  r.sources.forEach(s=>{const p=node('p');p.append(link(s.url),node('small',' · '+s.retrieved_at.slice(0,10)));audit.append(p);});
  r.errors.forEach(err=>{const p=node('p',err.error+' · '); p.append(link(err.url));audit.append(p);});
  if(!r.sources.length && !r.errors.length) audit.append(node('p','No unambiguous public documentation URL supplied.'));
  r.changes.forEach(c=>audit.append(node('p',label(c.field)+' changed from '+show(c.before)+' to '+show(c.after)+' ('+(c.human?'human review':'source annotation')+').')));
  td.append(audit);return td;
}
function render(){
  const q=el('query').value.toLowerCase().trim(), cat=el('cat').value, v=el('verdict').value;
  const matches=rows.filter(r=>(r.name+' '+r.category).toLowerCase().includes(q)&&(!cat||r.category===cat)&&(!v||(value(r,'buildability')||'unresolved')===v));
  if(el('sort').value==='name')matches.sort((a,b)=>a.name.localeCompare(b.name));
  el('rows').replaceChildren(); el('count').textContent=matches.length+' of '+rows.length+' apps';
  for(const r of matches){
    const tr=node('tr'), first=node('td'), b=node('button',r.name), extra=node('tr');
    b.setAttribute('aria-expanded','false'); extra.hidden=true;
    b.onclick=()=>{if(!extra.childNodes.length) extra.append(detail(r));extra.hidden=!extra.hidden;b.setAttribute('aria-expanded',String(!extra.hidden));};
    first.append(b,node('div',r.category,'tag'));tr.append(first);
    ['auth_methods','production_access','api_type','buildability'].forEach(k=>tr.append(node('td',show(value(r,k)))));
    el('rows').append(tr,extra);
  }
}
['query','cat','verdict','sort'].forEach(id=>el(id).addEventListener('input',render));render();
el('vintro').textContent=report.checks.length+' source-backed assertion checks from a preselected 20-app sample are available in this report. These AI-reviewed checks test one documented value at a time. They do not establish complete field-level accuracy. The final stage includes source annotations.';
gridRow(el('scores'),['Stage','Matched checks','Human-labeled field matches'],true);
for(const [k,name] of [['baseline','First retrieved page'],['grounded','All retrieved pages'],['verified','Automated verification'],['final','After source annotations and review']]){
  gridRow(el('scores'),[name,report.checks.filter(c=>c.outcomes[k]).length+' / '+report.checks.length,report.human.length?report.human.filter(c=>c.outcomes[k]).length+' / '+report.human.length:'Pending']);
}
for(const c of report.checks){
  const p=node('p',(rows.find(r=>r.id===c.id)?.name||c.id)+' · '+label(c.field)+' · '+c.expected+' · first '+(c.outcomes.baseline?'hit':'miss')+', final '+(c.outcomes.final?'hit':'miss')+' · ');
  p.append(link(c.url));el('checks').append(p,node('blockquote',c.quote));
}
el('human').textContent=report.human.length?'Human-labeled field outcomes are included in the verification download.':'Human sign-off is pending. The review queue and preselected sample are included for a reviewer to complete.';
