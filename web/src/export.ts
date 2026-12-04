import ExcelJS from 'exceljs';
import {currency,exportTable,missingReason,support} from './model.ts';
import type {Annual,Metric,Snapshot} from './model.ts';

export async function workbook(data:Snapshot,rows:Annual[],metrics:Metric[]){
  const book=new ExcelJS.Workbook();
  book.creator='EV Financial Analytics';
  const compare=book.addWorksheet('Comparison');
  compare.addRows(exportTable(data,rows,metrics));
  metrics.forEach((m,i)=>{
    compare.getColumn(i+6).numFmt=data.definitions[m].kind==='amount'?'#,##0.000;[Red](#,##0.000);0.000':'0.00%;[Red](0.00%);0.00%';
    rows.forEach((r,j)=>{if(r[m]===null)compare.getCell(j+2,i+6).note=missingReason(data,r,m);});
  });
  const sheet=book.addWorksheet('Financial facts');
  sheet.addRow(['Ticker','Local name','Year','Field','Period start','Period end','Currency','Printed unit','Printed value','Amount (million)','Statement caption','Method','Filing date','Report end','Report','Selection','Review note']);
  const facts=support(data,rows,metrics);
  const links=[...new Set(facts.map(f=>f.url))];
  for(const f of facts)sheet.addRow([f.ticker,f.local_name,f.year,f.metric,f.start,f.end,currency(f.currency),f.unit,Number(f.raw_value),f.amount_m,f.label,f.method,f.filed,f.report_end,{text:'Annual filing '+(links.indexOf(f.url)+1),hyperlink:f.url},f.decision,f.note]);
  const dictionary=book.addWorksheet('Definitions');
  dictionary.addRow(['Metric','Unit in workbook','Calculation','Required fields']);
  for(const m of metrics){const d=data.definitions[m];dictionary.addRow([d.title,d.kind==='ratio'?'Ratio, displayed as %':'Reporting currency, million',d.description,d.inputs.join(', ')]);}
  const sources=book.addWorksheet('Sources');
  sources.addRow(['Report','Ticker','Report end','Filed','Snapshot','Report link']);
  links.forEach((link,i)=>{const f=facts.find(f=>f.url===link)!;sources.addRow([i+1,f.ticker,f.report_end,f.filed,data.as_of,{text:'Open annual filing',hyperlink:link}]);});
  for(const s of book.worksheets){
    s.views=[{state:'frozen',ySplit:1}];
    s.autoFilter={from:{row:1,column:1},to:{row:s.rowCount,column:s.columnCount}};
    const header=s.getRow(1);header.font={name:'Arial',bold:true,color:{argb:'FFFFFFFF'}};
    header.fill={type:'pattern',pattern:'solid',fgColor:{argb:'FF254A47'}};header.height=28;
    for(const col of s.columns){
      let length=10;
      col.eachCell?.(cell=>{length=Math.max(length,cell.text.length+3);if(cell.hyperlink)cell.font={color:{argb:'FF145A72'},underline:true};});
      col.width=Math.min(length,88);
    }
    s.eachRow((r,i)=>{if(i>1)r.alignment={vertical:'middle',wrapText:true};});
  }
  const noteRow=dictionary.rowCount+2;
  dictionary.mergeCells(noteRow,1,noteRow,4);
  const note=dictionary.getCell(noteRow,1);
  note.value='Static snapshot. Editing Financial facts does not recalculate Comparison. After updating the source data, run make data && make excel from the project root.';
  note.alignment={vertical:'middle',wrapText:true};
  dictionary.getRow(noteRow).height=52;
  return book.xlsx.writeBuffer();
}
