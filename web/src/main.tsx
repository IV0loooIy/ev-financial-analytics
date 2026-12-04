import React,{useEffect,useRef,useState} from 'react';
import {createRoot} from 'react-dom/client';
import Chart from 'chart.js/auto';
import {colors,currency,format,metricsOf,sortedRows,missingReason,exportTable,csvText} from './model';
import type {Annual,Metric,Snapshot,Ticker} from './model';
import './style.css';

const pages=['Compare','Company','Data & Sources','Findings'];
const slug=(p:string)=>p.toLowerCase().replaceAll(' & ','-');
const route=()=>pages.find(p=>slug(p)===location.hash.slice(1))??pages[0];
function Selector({label,value,options,onChange}:{label:string;value:string;options:[string,string][];onChange:(v:string)=>void}){
  return <label className="selectLabel">{label}<select aria-label={label} value={value} onChange={e=>onChange(e.target.value)}>{options.map(([v,t])=><option key={v} value={v}>{t}</option>)}</select></label>;
}
function FinancialChart({d,rows,m,trend}:{d:Snapshot;rows:Annual[];m:Metric;trend:boolean}){
  const ref=useRef<HTMLCanvasElement>(null);
  const def=d.definitions[m], unit=def.kind==='ratio'?'%':currency(rows[0]?.currency)+' billion';
  useEffect(()=>{
    if(!ref.current||!rows.length)return;
    const codes=[...new Set(rows.map(r=>r.ticker))], years=[...new Set(rows.map(r=>r.year))].sort();
    const scale=(v:number|null|undefined)=>v==null?null:def.kind==='ratio'?v*100:v/1000;
    const name=(c:Ticker)=>d.companies.find(x=>x.ticker===c)!.name;
    const labels=trend?years.map(String):codes.map(name);
    const sets=trend?codes.map((c,i)=>({label:name(c),data:years.map(y=>scale(rows.find(r=>r.ticker===c&&r.year===y)?.[m])),borderColor:colors[c],backgroundColor:colors[c],borderDash:[[],[6,3],[2,3],[8,3,2,3]][i],borderWidth:2,pointRadius:3,spanGaps:false})):
      [{label:def.title,data:codes.map(c=>scale(rows.find(r=>r.ticker===c)?.[m])),backgroundColor:codes.map(c=>colors[c]),barThickness:21}];
    const chart=new Chart(ref.current,{type:trend?'line':'bar',data:{labels,datasets:sets},options:{responsive:true,maintainAspectRatio:false,animation:false,indexAxis:trend?'x':'y',plugins:{legend:{display:trend,position:'bottom',labels:{boxWidth:16}},tooltip:{callbacks:{label(ctx){const r=trend?rows.find(x=>x.year===years[ctx.dataIndex]&&x.ticker===codes[ctx.datasetIndex]):rows.find(x=>x.ticker===codes[ctx.dataIndex]);return r?'FY'+r.year+' '+r.ticker+' '+format(r[m],def,r.currency,true):'N/A';}}}},scales:{x:{beginAtZero:true,grid:{display:!trend},title:{display:!trend,text:unit}},y:{beginAtZero:true,grid:{display:trend},title:{display:trend,text:unit}}}}});
    return ()=>chart.destroy();
  },[d,rows,m,trend,unit,def]);
  return <div className="plot"><canvas ref={ref} role="img" aria-label={def.title+' in '+unit}/></div>;
}
function Table({d,rows,metrics,download=false}:{d:Snapshot;rows:Annual[];metrics:Metric[];download?:boolean}){
  const [sort,setSort]=useState<'year'|'ticker'|Metric>('year'),[desc,setDesc]=useState(false),[status,setStatus]=useState('');
  const ordered=sortedRows(rows,sort,desc,d.definitions);
  const column=(key:typeof sort,label:string)=><th key={key} aria-sort={sort===key?(desc?'descending':'ascending'):'none'}><button onClick={()=>{setDesc(key===sort?!desc:false);setSort(key)}}>{label}{key===sort?(desc?' ▾':' ▴'):''}</button></th>;
  async function save(excel:boolean){
    try{
      setStatus('Preparing download…');
      const blob=excel?new Blob([new Uint8Array(await (await import('./export')).workbook(d,ordered,metrics))],{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}):new Blob([csvText(exportTable(d,ordered,metrics))],{type:'text/csv;charset=utf-8'});
      const url=URL.createObjectURL(blob), link=document.createElement('a');link.href=url;link.download='ev-financials-'+d.as_of+(excel?'.xlsx':'.csv');link.click();setTimeout(()=>URL.revokeObjectURL(url),3000);setStatus('Download ready.');
    }catch{setStatus('Download failed. Please try again.')}
  }
  return <section><div className="sectionHead"><h2>{download?'Comparison table':'Annual data'}</h2>{download&&<div><button disabled={!rows.length} onClick={()=>save(false)}>CSV</button> <button disabled={!rows.length} onClick={()=>save(true)}>Excel</button></div>}</div><small role="status">{status}</small><div className="scroll"><table><thead><tr>{column('ticker','Company')}{column('year','FY')}{metrics.map(m=>column(m,d.definitions[m].title))}</tr></thead><tbody>{ordered.map(r=><tr key={r.ticker+r.year}><th>{r.ticker}</th><td>{r.year}</td>{metrics.map(m=><td key={m} title={r[m]===null?missingReason(d,r,m):format(r[m],d.definitions[m],r.currency,true)}>{format(r[m],d.definitions[m],r.currency)}</td>)}</tr>)}</tbody></table></div>{!rows.length&&<p>No companies match this selection.</p>}</section>
}
function Charts({d,rows,m,trend}:{d:Snapshot;rows:Annual[];m:Metric;trend:boolean}){
  const groups=d.definitions[m].kind==='amount'?[...new Set(rows.map(r=>r.currency))]:[''];
  return <>{groups.map(g=><FinancialChart key={g} d={d} rows={rows.filter(r=>!g||r.currency===g)} m={m} trend={trend}/>)}</>;
}
function Compare({d,single}:{d:Snapshot;single:boolean}){
  const [year,Y]=useState('2025'),[metric,M]=useState(single?'revenue':'all'),[codes,C]=useState<Ticker[]>(d.companies.map(c=>c.ticker)),[one,O]=useState('LI');
  const [chartMetric,setChartMetric]=useState<Metric>('gross_margin');
  const metricOptions=metricsOf(d).map(key=>[key,d.definitions[key].title] as [string,string]);
  const metrics=metric==='all'?metricsOf(d):[metric as Metric],m=single?metric as Metric:chartMetric;
  const trend=d.annual.filter(r=>single?r.ticker===one:codes.includes(r.ticker)&&r.year<=Number(year)),rows=single?trend:trend.filter(r=>String(r.year)===year);
  return <><div className="filters">{single?<Selector label="Company" value={one} options={d.companies.map(c=>[c.ticker,c.name])} onChange={O}/>:<Selector label="Fiscal year" value={year} options={[...d.years].reverse().map(y=>[String(y),'FY '+y])} onChange={Y}/>}<Selector label={single?"Metric":"Table metrics"} value={metric} options={[...(!single?[['all','All eight metrics'] as [string,string]]:[]),...metricOptions]} onChange={M}/>{!single&&<Selector label="Chart metric" value={chartMetric} options={metricOptions} onChange={v=>setChartMetric(v as Metric)}/>}
  {!single&&<fieldset><legend>Companies</legend>{d.companies.map(c=><label key={c.ticker}><input type="checkbox" checked={codes.includes(c.ticker)} onChange={()=>C(codes.includes(c.ticker)?codes.filter(x=>x!==c.ticker):[...codes,c.ticker])}/>{c.name}</label>)}</fieldset>}</div>
  {!!rows.length&&<div className={single?'':'charts'}>{!single&&<section><small>FY {year}</small><h2>{d.definitions[m].title}</h2><Charts d={d} rows={rows} m={m} trend={false}/></section>}<section><small>{single?one:'Annual trend'} · FY 2021–{single?'2025':year}</small><h2>{d.definitions[m].title}</h2><Charts d={d} rows={trend} m={m} trend/></section></div>}
  <Table d={d} rows={rows} metrics={metrics} download={!single}/>{!single&&rows.length>0&&<details><summary>Trend data table</summary><Table d={d} rows={trend} metrics={[m]}/></details>}<details><summary>Definitions and units</summary>{metrics.map(m=><p key={m}><b>{d.definitions[m].title}.</b> {d.definitions[m].description}</p>)}<p>Amounts use billions of reporting currency. RMB and USD are shown separately. Numeric exports use millions.</p></details></>
}
function groupedAmount(value:string|number){
  const [whole,fraction]=String(value).split('.');
  const grouped=whole.replace(/\B(?=(\d{3})+(?!\d))/g,',');
  return fraction===undefined?grouped:grouped+'.'+fraction;
}
const generatedTime=new Intl.DateTimeFormat('en-US',{year:'numeric',month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23',timeZone:'UTC',timeZoneName:'short'});

function Sources({d}:{d:Snapshot}){
 const [code,C]=useState('all'),[year,Y]=useState('all'),[metric,M]=useState('all'),[order,S]=useState('year'),[reverse,R]=useState(false);
 const facts=d.facts.filter(f=>(code==='all'||code===f.ticker)&&(year==='all'||year===String(f.year))&&(metric==='all'||metric===f.metric));
 const columns=['ticker','year','metric','raw_value','unit','currency','amount_m','filed'] as const;
 const titles=['Company','FY','Field','Printed value','Printed unit','Currency','Amount (million)','Filed'];
 const displayed=[...facts].sort((a,b)=>{const key=order as typeof columns[number];if(['amount_m','raw_value'].includes(key)&&a.currency!==b.currency)return a.currency.localeCompare(b.currency);if(['raw_value','amount_m','year'].includes(key))return (reverse?-1:1)*(Number(a[key])-Number(b[key]));return (reverse?-1:1)*String(a[key]).localeCompare(String(b[key]),'en',{numeric:true})});
 const opts=(a:string[]):[string,string][]=>[['all','All'],...a.map(x=>[x,x.replaceAll('_',' ')] as [string,string])];
 return <><div className="filters"><Selector label="Company" value={code} onChange={C} options={opts(d.companies.map(c=>c.ticker))}/><Selector label="Fiscal year" value={year} onChange={Y} options={opts(['2020',...d.years.map(String)])}/><Selector label="Financial field" value={metric} onChange={M} options={opts([...new Set(d.facts.map(f=>f.metric))])}/></div><details><summary>Company Facts reconciliation</summary><p>Each row compares an eligible API observation with the reviewed statement value in millions of reporting currency. A nonzero difference retains both sources.</p><a href={import.meta.env.BASE_URL+'reconciliation.csv'} download>Download reconciliation CSV</a></details><h2>Statement observations</h2><p>{facts.length} selected values · Generated <time dateTime={d.generated_utc}>{generatedTime.format(new Date(d.generated_utc))}</time></p><p>FY2020 revenue supplies only the baseline for FY2021 revenue growth. Printed values retain their original signs. Standardized cost of revenue and R&amp;D use positive expense amounts. Losses and operating cash outflows retain their negative signs.</p><div className="scroll"><table><thead><tr>{columns.map((k,i)=><th key={k}><button onClick={()=>{S(k);R(order===k?!reverse:false)}}>{titles[i]}</button></th>)}<th>Source &amp; period</th></tr></thead><tbody>{displayed.map(f=><tr key={f.ticker+f.year+f.metric}>{columns.map(k=><td key={k}>{k==='currency'?currency(f[k]):k==='amount_m'||k==='raw_value'?groupedAmount(f[k]):String(f[k]).replaceAll('_',' ')}</td>)}<td><details><summary>Filing details</summary><a href={f.url}>{f.label}</a><p>{f.start} – {f.end}. Report ended {f.report_end}. {f.method}. {f.note}. {f.decision}.</p></details></td></tr>)}</tbody></table></div>{!facts.length&&<p>No observations match these filters.</p>}<details><summary>Coverage and validation</summary>{d.coverage.map(c=><span key={c.ticker+c.year}>{c.ticker} {c.year}: {c.available}/{c.expected}. </span>)}{d.checks.map((c,i)=><p key={i}>{c.ticker} {c.year} · {c.rule} · {c.status}. {c.detail}</p>)}</details><details><summary>Methodology and definitions</summary><p>Full calendar years, consolidated US GAAP. Reviewed statements take precedence. Printed expense signs are converted to expense magnitudes. 2020 supplies only the growth baseline. Missing values remain N/A.</p>{metricsOf(d).map(m=><p key={m}>{d.definitions[m].title}. {d.definitions[m].description}</p>)}</details></>
}
function App({d}:{d:Snapshot}){
 const [page,P]=useState(route);
 useEffect(()=>{const handle=()=>{P(route());window.scrollTo(0,0)};window.addEventListener('hashchange',handle);return ()=>window.removeEventListener('hashchange',handle)},[]);
 useEffect(()=>{document.title=page+' · EV Financial Analytics'},[page]);
 return <><header><div className="bar"><strong>EV Financial Analytics</strong><nav>{pages.map(p=><a key={p} aria-current={page===p?'page':undefined} href={'#'+slug(p)}>{p}</a>)}</nav></div></header><main><div className="intro"><div><small>Annual financial statements</small><h1>{{Compare:'Company comparison',Company:'Company trends','Data & Sources':'Data & sources',Findings:'Research findings'}[page]}</h1><p>{['Compare growth, profitability and operating cash flow across EV manufacturers.','Explore five years of consolidated financial performance.','Trace each financial measure to its original disclosure.','How did sales growth translate into margins and operating cash flow?'][pages.indexOf(page)]}</p></div><aside>Disclosure cutoff<br/><b>{d.as_of}</b></aside></div>
 {page==='Compare'||page==='Company'?<Compare key={page} d={d} single={page==='Company'}/>:page==='Data & Sources'?<Sources d={d}/>:d.findings.map(f=><article key={f.ticker}><small>{f.ticker} · FY 2024–2025</small><h2>{f.title}</h2><b>{f.question}</b><p>{f.answer}</p><p>{f.evidence}</p><Table d={d} rows={d.annual.filter(r=>r.ticker===f.ticker&&f.years.includes(r.year))} metrics={f.metrics}/><p>{f.interpretation}</p><p><b>Limitation.</b> {f.limitation}</p><ul>{f.sources.map(s=><li key={s.url}><a href={s.url}>{s.label}</a></li>)}</ul></article>)}</main><footer>EV Financial Analytics <span>FY 2021–2025</span></footer></>
}
const root=createRoot(document.getElementById('root')!);
async function load(){root.render(<main>Loading annual statements…</main>);try{const res=await fetch(import.meta.env.BASE_URL+'snapshot.json');if(!res.ok)throw Error();const d=await res.json();if(!d.annual?.length||!d.companies?.length||!d.definitions)throw Error();root.render(<App d={d}/>)}catch{root.render(<main><h1>Financial data unavailable</h1><button onClick={load}>Retry</button></main>)}}
void load();
