import fs from 'node:fs/promises';
import {workbook} from '../web/src/export.ts';
import {metricsOf} from '../web/src/model.ts';
const d=JSON.parse(await fs.readFile('web/public/snapshot.json','utf8'));
await fs.writeFile('reports/annual-financials.xlsx',new Uint8Array(await workbook(d,d.annual,metricsOf(d))));
