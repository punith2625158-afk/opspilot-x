import {Component, signal} from '@angular/core';
import {bootstrapApplication} from '@angular/platform-browser';
interface Analysis {status:string;assessment:string|null;baseline_count:number;minimum_history?:number;score:number|null;signals:{metric:string;observed:number;baseline_median:number}[]}
interface Incident {id:number;service:string;latency:number;errors:number;status:string}
@Component({selector:'app-root',template:`
<main><header><h1>OpsPilot X</h1><p>Reliability operations console</p></header>
<label>Access token <input type="password" #token autocomplete="off" [disabled]="busy()" (input)="clearSession()"></label>
<button (click)="load(token.value)" [disabled]="busy()">Refresh incidents</button>
<section aria-label="Synthetic telemetry"><article><h2>Inject synthetic telemetry</h2>
<form (submit)="$event.preventDefault(); inject(token.value,service.value,latency.valueAsNumber,errors.valueAsNumber)">
<label>Service <input #service value="demo-api" maxlength="80" required [disabled]="busy()"></label>
<label>Latency (ms) <input #latency type="number" min="0" max="100000" step="any" value="800" required [disabled]="busy()"></label>
<label>Error rate (0–1) <input #errors type="number" min="0" max="1" step="any" value="0.08" required [disabled]="busy()"></label>
<button type="submit" [disabled]="busy()">Submit telemetry</button>
</form><small>Operator or admin token required. Use synthetic data only.</small>
</article></section>
<p role="status">{{message()}}</p>
<section><article><small>Recent incidents</small><h2>{{rows().length}}</h2></article><article><small>Open among latest 100</small><h2>{{openCount()}}</h2></article></section>
<section aria-label="Incident latency chart"><article><h3>Recent incident latency</h3>@for(row of rows().slice(0,10);track row.id){<div>{{row.service}} · {{row.latency}} ms <progress [value]="row.latency" [max]="chartMax()"></progress></div>}</article></section>
<div class="table"><table><thead><tr><th>Service</th><th>Latency (ms)</th><th>Error rate</th><th>Status</th><th>Action</th></tr></thead><tbody>
@for (row of rows(); track row.id) {<tr><td>{{row.service}}</td><td>{{row.latency}}</td><td>{{row.errors*100}}%</td><td>{{row.status}}</td><td><button [disabled]="busy()" (click)="diagnose(row,token.value)">Diagnose</button><button [disabled]="busy()" (click)="analyze(token.value,row.id)">Analyze</button><button [disabled]="busy()" (click)="simulate(token.value,row.id)">Simulate recovery</button>@if(row.status !== 'resolved'){<button [disabled]="busy()" (click)="transition(row,token.value)">{{row.status === 'open' ? 'Acknowledge' : 'Resolve'}}</button>}</td></tr>}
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
 private jobKeys=new Map<number,string>();
 rows=signal<Incident[]>([]);busy=signal(false);message=signal('Enter operator credentials to load incidents.');
 clearSession(){this.rows.set([]);this.analysis.set(null);this.jobKeys.clear();this.message.set('Enter your access token to load incidents.');}
 chartMax(){return Math.max(500,...this.rows().map(r=>r.latency));}
 openCount(){return this.rows().filter(r=>r.status==='open').length;}
 async diagnose(row:Incident,token:string){this.busy.set(true);try{const response=await fetch('/api/incidents/'+row.id+'/recommendations',{headers:{Authorization:'Bearer '+token},cache:'no-store',signal:AbortSignal.timeout(8000)});if(!response.ok)throw new Error('Diagnostics failed: '+response.status);const result=await response.json();this.message.set('Advisory: '+result.actions.join(', '));}catch(e){this.message.set(e instanceof Error?e.message:'Network error');}finally{this.busy.set(false);}}
 async transition(row:Incident,token:string){this.busy.set(true);try{const response=await fetch('/api/incidents/'+row.id+'/transition',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({status:row.status==='open'?'acknowledged':'resolved'}),signal:AbortSignal.timeout(8000)});if(!response.ok)throw new Error('Transition failed: '+response.status);await this.load(token);}catch(e){this.message.set(e instanceof Error?e.message:'Network error');}finally{this.busy.set(false);}}
 async load(token:string){this.analysis.set(null);this.busy.set(true);this.rows.set([]);try{const response=await fetch('/api/incidents',{headers:{Authorization:'Bearer '+token},cache:'no-store',signal:AbortSignal.timeout(8000)});if(!response.ok)throw new Error('Request failed: '+response.status);this.rows.set(await response.json());this.message.set('Incidents loaded.');return true;}catch(e){this.message.set(e instanceof Error?e.message:'Network error');return false;}finally{this.busy.set(false);}}
 async inject(token:string,service:string,latency:number,errors:number){
  if(this.busy()) return;
  if(!token.trim()){this.message.set('Enter an access token first.');return;}
  if(!/^[A-Za-z0-9_.-]{1,80}$/.test(service)||!Number.isFinite(latency)||latency<0||latency>100000||!Number.isFinite(errors)||errors<0||errors>1){this.message.set('Invalid synthetic telemetry.');return;}
  this.busy.set(true);
  try{
   const response=await fetch('/api/telemetry',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({service,latency,errors}),signal:AbortSignal.timeout(8000)});
   if(response.status===403)throw new Error('An operator or admin token is required to submit telemetry.');
   if(!response.ok)throw new Error('Telemetry rejected: '+response.status);
   const result=await response.json();
   const refreshed=await this.load(token);
   const outcome=result.incident?'Telemetry accepted; incident detected.':'Telemetry accepted; no incident detected.';
   this.message.set(refreshed?outcome:outcome+' Queue refresh failed; use Refresh incidents.');
  }catch(e){this.message.set(e instanceof Error?e.message+' (Refresh before retrying an uncertain submission.)':'Network error');}
  finally{this.busy.set(false);}
 }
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
 async simulate(token:string,id:number) {
  if(!confirm('Queue a simulation only? No real infrastructure actions will run.')) return;
  this.busy.set(true);
  this.message.set('Queuing the recovery simulation…');
  const base='/api/incidents/'+id+'/simulation-jobs';
  const key=this.jobKeys.get(id) ?? crypto.randomUUID();
  this.jobKeys.set(id,key);
  const headers={Authorization:'Bearer '+token,'Content-Type':'application/json'};
  try{
   const response=await fetch(base,{method:'POST',headers,body:JSON.stringify({requestKey:key}),signal:AbortSignal.timeout(8000)});
   if(response.status===403) throw new Error('An operator or admin token is required to queue a simulation.');
   if(!response.ok) throw new Error('Cannot queue simulation: '+response.status);
   let job=await response.json();
   for(let i=0;i<15&&job.status!=='completed';i++){
    await new Promise(resolve=>setTimeout(resolve,400));
    const read=await fetch(base+'/'+job.id,{headers,cache:'no-store',signal:AbortSignal.timeout(3000)});
    if(!read.ok) throw new Error('Cannot check simulation status: '+read.status);
    job=await read.json();
   }
   this.message.set(job.status==='completed'?'Simulation completed. No real infrastructure changed.':'Simulation queued. Check again shortly.');
  }catch(e){this.message.set(e instanceof Error?e.message:'Simulation unavailable');}
  finally{this.busy.set(false);}
 }
}
bootstrapApplication(Dashboard);
