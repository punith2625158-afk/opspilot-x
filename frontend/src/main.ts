import {Component, signal} from '@angular/core';
import {bootstrapApplication} from '@angular/platform-browser';
interface Incident {id:number;service:string;latency:number;errors:number;status:string}
@Component({selector:'app-root',template:`
<main><header><h1>OpsPilot X</h1><p>Reliability operations console</p></header>
<label>Operator token <input type="password" #token autocomplete="off"></label>
<button (click)="load(token.value)" [disabled]="busy()">Refresh incidents</button>
<p role="status">{{message()}}</p>
<section><article><small>Recent incidents</small><h2>{{rows().length}}</h2></article><article><small>Open incidents</small><h2>{{openCount()}}</h2></article></section>
<section aria-label="Incident latency chart"><article><h3>Recent incident latency</h3>@for(row of rows().slice(0,10);track row.id){<div>{{row.service}} · {{row.latency}} ms <progress [value]="row.latency" [max]="chartMax()"></progress></div>}</article></section><div class="table"><table><thead><tr><th>Service</th><th>Latency (ms)</th><th>Error rate</th><th>Status</th><th>Action</th></tr></thead><tbody>
@for (row of rows(); track row.id) {<tr><td>{{row.service}}</td><td>{{row.latency}}</td><td>{{row.errors*100}}%</td><td>{{row.status}}</td><td><button [disabled]="busy()" (click)="diagnose(row,token.value)">Diagnose</button>@if(row.status !== 'resolved'){<button [disabled]="busy()" (click)="transition(row,token.value)">{{row.status === 'open' ? 'Acknowledge' : 'Resolve'}}</button>}</td></tr>}
</tbody></table></div></main>`,styles:[` :host{display:block;background:#101827;color:#e2e8f0;min-height:100vh;font:16px system-ui}main{max-width:1100px;margin:auto;padding:32px}header{border-bottom:1px solid #334155;margin-bottom:24px}section{display:flex;gap:16px;margin:24px 0;flex-wrap:wrap}article{background:#1e293b;padding:20px;flex:1;border-radius:12px}input,button{padding:10px;margin:8px;border-radius:6px}button{background:#93c5fd;color:#102030;border:0;cursor:pointer}.table{overflow:auto}table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:14px;border-bottom:1px solid #334155}`]})
class Dashboard {
 rows=signal<Incident[]>([]);busy=signal(false);message=signal('Enter operator credentials to load incidents.');
 chartMax(){return Math.max(500,...this.rows().map(r=>r.latency));}
 openCount(){return this.rows().filter(r=>r.status==='open').length;}
 async diagnose(row:Incident,token:string){this.busy.set(true);try{const response=await fetch('/api/incidents/'+row.id+'/recommendations',{headers:{Authorization:'Bearer '+token}});if(!response.ok)throw new Error('Diagnostics failed: '+response.status);const result=await response.json();this.message.set('Advisory: '+result.actions.join(', '));}catch(e){this.message.set(e instanceof Error?e.message:'Network error');}finally{this.busy.set(false);}}
 async transition(row:Incident,token:string){this.busy.set(true);try{const response=await fetch('/api/incidents/'+row.id+'/transition',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({status:row.status==='open'?'acknowledged':'resolved'})});if(!response.ok)throw new Error('Transition failed: '+response.status);await this.load(token);}catch(e){this.message.set(e instanceof Error?e.message:'Network error');}finally{this.busy.set(false);}}
 async load(token:string){this.busy.set(true);this.rows.set([]);try{const response=await fetch('/api/incidents',{headers:{Authorization:'Bearer '+token},cache:'no-store'});if(!response.ok)throw new Error('Request failed: '+response.status);this.rows.set(await response.json());this.message.set('Incidents loaded.');}catch(e){this.message.set(e instanceof Error?e.message:'Network error');}finally{this.busy.set(false);}}
}
bootstrapApplication(Dashboard);
