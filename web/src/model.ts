export type Ticker = 'LI'|'NIO'|'XPEV'|'TSLA';
export type Metric = 'revenue'|'growth'|'gross_margin'|'operating_margin'|'net_margin'|'rd_ratio'|'operating_cash_flow'|'ocf_ratio';
export interface Company {ticker:Ticker;name:string;local_name:string;currency:string;cik:string}
export type Annual = {ticker:Ticker;year:number;currency:string} & Record<Metric,number|null>;
export interface Fact {ticker:Ticker;local_name:string;year:number;metric:string;start:string;end:string;currency:string;unit:string;raw_value:string;amount_m:number;label:string;method:string;note:string;decision:string;url:string;filed:string;report_end:string}
export interface Definition {title:string;description:string;inputs:string[];kind:'ratio'|'amount'}
export interface Finding {ticker:Ticker;question:string;answer:string;title:string;evidence:string;interpretation:string;limitation:string;metrics:Metric[];years:number[];sources:{label:string;url:string}[]}
export interface Check {ticker:Ticker;year:number;rule:string;status:string;detail:string}
export interface Snapshot {as_of:string;generated_utc:string;companies:Company[];annual:Annual[];facts:Fact[];years:number[];definitions:Record<Metric,Definition>;findings:Finding[];checks:Check[];coverage:{ticker:Ticker;year:number;available:number;expected:number}[];streaks:{ticker:Ticker;metric:string;first_year:number;last_year:number;years:number}[]}
export const colors:Record<Ticker,string>={LI:'#23675f',NIO:'#527998',XPEV:'#9b663b',TSLA:'#705e7c'};
export const currency=(code:string)=>code==='CNY'?'RMB':code;
export const metricsOf=(data:Snapshot)=>Object.keys(data.definitions) as Metric[];
export function format(value:number|null,definition:Definition,code:string,precise=false){
  if(value===null)return 'N/A';
  if(definition.kind==='ratio')return (value*100).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:precise?5:2})+'%';
  return currency(code)+' '+(value/(precise?1:1000)).toLocaleString('en-US',{minimumFractionDigits:precise?3:2,maximumFractionDigits:precise?6:2})+(precise?' million':' bn');
}
export function support(data:Snapshot,rows:Annual[],metrics:Metric[]){
  const keys=new Set<string>();
  for(const row of rows) for(const metric of metrics) for(const input of data.definitions[metric].inputs){
    const prior=input==='prior_revenue';
    keys.add([row.ticker,row.year-(prior?1:0),prior?'revenue':input].join('/'));
  }
  // Include the statement cross-check for reported gross profit.
  if(metrics.includes('gross_margin')){
    for(const row of rows) keys.add([row.ticker,row.year,'cost_of_revenue'].join('/'));
  }
  return data.facts.filter(f=>keys.has([f.ticker,f.year,f.metric].join('/')));
}
export function missingReason(data:Snapshot,row:Annual,m:Metric){
  const required=data.definitions[m].inputs;
  for(const field of required){
    const prior=field==='prior_revenue', name=prior?'revenue':field, y=row.year-(prior?1:0);
    const f=data.facts.find(x=>x.ticker===row.ticker && x.year===y && x.metric===name);
    if(!f)return 'Missing '+name.replaceAll('_',' ')+' for FY'+y+'.';
    if(prior && f.amount_m<=0)return 'Prior-year revenue is zero or negative.';
    if(name==='revenue' && f.amount_m===0 && m!=='revenue' && m!=='growth')return 'Revenue denominator is zero.';
  }
  return 'No eligible value for this period.';
}
export function sortedRows(rows:Annual[],key:'ticker'|'year'|Metric,desc:boolean,defs:Snapshot['definitions']){
  return [...rows].sort((a,b)=>{
    const mixed=key!=='ticker' && key!=='year' && defs[key].kind==='amount';
    if(mixed && a.currency!==b.currency)return a.currency.localeCompare(b.currency);
    const x=a[key],y=b[key];
    if(x===null || y===null)return x===y?0:x===null?1:-1;
    const order=typeof x==='number'&&typeof y==='number'?x-y:String(x).localeCompare(String(y));
    return desc?-order:order;
  });
}
export function csvText(table:(string|number|null)[][]){
  return '\uFEFF'+table.map(row=>row.map(v=>'"'+String(v??'').replaceAll('"','""')+'"').join(',')).join('\r\n');
}
export function exportTable(data:Snapshot,rows:Annual[],metrics:Metric[]){
  const headers=metrics.map(m=>data.definitions[m].title+(data.definitions[m].kind==='ratio'?' (ratio)':' (million)'));
  return [['Ticker','Company','Fiscal year','Currency','Snapshot',...headers],...rows.map(r=>[r.ticker,data.companies.find(c=>c.ticker===r.ticker)!.name,r.year,currency(r.currency),data.as_of,...metrics.map(m=>r[m])])];
}
