import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Check, Clock3, ShieldCheck, X } from 'lucide-react'
import { api, type ApprovalInstance, type Page } from '../api'
import { Modal } from '../components/Modal'

export function ApprovalsPage() {
  const queryClient=useQueryClient()
  const [rejecting,setRejecting]=useState<ApprovalInstance|null>(null)
  const [comment,setComment]=useState('')
  const inbox=useQuery({queryKey:['approval-inbox'],queryFn:()=>api<Page<ApprovalInstance>>('/api/v1/approvals/instances/my-inbox/?pageSize=50')})
  const decide=useMutation({mutationFn:({item,decision,comment}:{item:ApprovalInstance;decision:'approve'|'reject';comment:string})=>api(decisionPath(item),{method:'POST',body:JSON.stringify({decision,comment,idempotency_key:crypto.randomUUID()})}),onSuccess:()=>{queryClient.invalidateQueries({queryKey:['approval-inbox']});setRejecting(null);setComment('')}})
  const decisionPath=(item:ApprovalInstance)=>`/api/v1/proposals/${item.entity_type==='commercial_proposal'?'commercial':'technical'}/${item.entity_id}/decide-approval/`
  return <>
    <div className="page-heading"><div><p className="eyebrow">Decision center</p><h1>My approvals</h1><p>Review exact proposal versions and leave a permanent decision trail.</p></div></div>
    <section className="panel approval-list"><div className="panel-header"><div><h2>Assigned decisions</h2><p>Ordered by request date and workflow SLA</p></div><span className="queue-number">{inbox.data?.count ?? 0}</span></div>{inbox.isLoading?<div className="loading-list">Loading approval inbox…</div>:inbox.data?.results.length===0?<div className="empty-state"><ShieldCheck size={30}/><strong>Your approval queue is clear</strong><span>New assigned proposal decisions will appear here.</span></div>:inbox.data?.results.map((item)=>{const step=item.steps.find((candidate)=>candidate.status==='active');return <article className="approval-row" key={item.id}><div className="approval-icon"><Clock3 size={18}/></div><div className="approval-copy"><strong>{item.title_snapshot}</strong><span>{step?.name_snapshot} · Requested by {item.requested_by_name}</span><small>{step?.due_at?`Due ${new Intl.DateTimeFormat(undefined,{dateStyle:'medium',timeStyle:'short'}).format(new Date(step.due_at))}`:'No SLA deadline'}</small></div><div className="approval-actions"><button className="secondary-button reject" onClick={()=>setRejecting(item)}><X size={15}/> Reject</button><button className="primary-button compact" onClick={()=>decide.mutate({item,decision:'approve',comment:'Approved'})}><Check size={15}/> Approve</button></div></article>})}{decide.error&&<div className="inline-error">{decide.error.message}</div>}</section>
    {rejecting&&<Modal title="Reject approval" description="A rejection comment is mandatory and becomes part of the immutable history." onClose={()=>setRejecting(null)}><form className="modal-form" onSubmit={(e)=>{e.preventDefault();decide.mutate({item:rejecting,decision:'reject',comment})}}><label>Reason for rejection<textarea value={comment} onChange={(e)=>setComment(e.target.value)} rows={5} required/></label><footer className="modal-actions"><button type="button" className="secondary-button" onClick={()=>setRejecting(null)}>Cancel</button><button className="danger-button" disabled={decide.isPending||!comment.trim()}>Reject proposal</button></footer></form></Modal>}
  </>
}
