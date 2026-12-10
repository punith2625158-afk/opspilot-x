import {Component, signal} from '@angular/core';
import {bootstrapApplication} from '@angular/platform-browser';
interface Analysis {status:string;assessment:string|null;baseline_count:number;minimum_history?:number;score:number|null;signals:{metric:string;observed:number;baseline_median:number}[]}
interface Incident {id:number;service:string;latency:number;errors:number;status:string}
@Component({selector:'app-root',template:`
<main><header><h1>OpsPilot X</h1><p>Reliability operations console</p></header>
<label>Operator token <input type="password" #token autocomplete="off" [disabled]="busy()" (input)="clearSession()"></label>
<button (click)="load(token.value)" [disabled]="busy()">Refresh incidents</button>
<p role="status">{{message()}}</p>
<section><article><small>Recent incidents</small><h2>{{rows().length}}</h2></article><article><small>Open incidents</small><h2>{{openCount()}}</h2></article></section>
<div class="table"><table><thead><tr><th>Service</th><th>Latency (ms)</th><th>Error rate</th><th>Status</th><th>Analysis</th></tr></thead><tbody>
@for (row of rows(); track row.id) {<tr><td>{{row.service}}</td><td>{{row.latency}}</td><td>{{row.errors*100}}%</td><td>{{row.status}}</td><td><button [disabled]="busy()" (click)="analyze(token.value,row.id)">Analyze</button></td></tr>}
</tbody></table></div>
@if (analysis(); as result) {
  <section aria-label="Advisory analysis"><article>
    <h2>Advisory analysis</h2>
    @if(result.status==='insufficient_history') {
      <p>Not enough earlier data: {{result.baseline_count}} of {{result.minimum_history}} samples.</p>
    } @else {
      <p>{{result.assessment==='anomalous' ? 'Unusual deterioration detected' : 'No unusual deterioration flagged'}} from {{result.baseline_count}} earlier samples.</p>
      <ul>@for(signal of result.signals; track signal.metric) {<li>{{signal.metric}}: observed {{signal.observed}}; baseline median {{signal.baseline_median}}</li>}</ul>
    }
    <p>This is advisory, not a root-cause diagnosis or an automated action.</p>
  </article></section>
}
</main>`,styles:[` :host{display:block;background:#101827;color:#e2e8f0;min-height:100vh;font:16px system-ui}main{max-width:1100px;margin:auto;padding:32px}header{border-bottom:1px solid #334155;margin-bottom:24px}section{display:flex;gap:16px;margin:24px 0;flex-wrap:wrap}article{background:#1e293b;padding:20px;flex:1;border-radius:12px}input,button{padding:10px;margin:8px;border-radius:6px}button{background:#93c5fd;color:#102030;border:0;cursor:pointer}.table{overflow:auto}table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:14px;border-bottom:1px solid #334155}`]})
class Dashboard {
 analysis=signal<Analysis|null>(null);
 rows=signal<Incident[]>([]);busy=signal(false);message=signal('Enter operator credentials to load incidents.');
 clearSession(){this.rows.set([]);this.analysis.set(null);this.message.set('Enter operator credentials to load incidents.');}
 openCount(){return this.rows().filter(r=>r.status==='open').length;}
 async load(token:string){this.analysis.set(null);this.busy.set(true);this.rows.set([]);try{const response=await fetch('/api/incidents',{headers:{Authorization:'Bearer '+token},cache:'no-store'});if(!response.ok)throw new Error('Request failed: '+response.status);this.rows.set(await response.json());this.message.set('Incidents loaded.');}catch(e){this.message.set(e instanceof Error?e.message:'Network error');}finally{this.busy.set(false);}}
 async analyze(token:string,id:number){
  this.busy.set(true); this.analysis.set(null); this.message.set('Analyzing the incident…');
  try {
   const response=await fetch('/api/incidents/'+id+'/analysis',{
    headers:{Authorization:'Bearer '+token},cache:'no-store',signal:AbortSignal.timeout(8000)
   });
   if(response.status===503) throw new Error('Analysis is temporarily unavailable. Incident data is unchanged.');
   if(!response.ok) throw new Error('Analysis failed: '+response.status);
   this.analysis.set(await response.json()); this.message.set('Analysis loaded.');
  } catch(e) { this.message.set(e instanceof Error?e.message:'Network error'); }
  finally { this.busy.set(false); }
 }
}
bootstrapApplication(Dashboard);
