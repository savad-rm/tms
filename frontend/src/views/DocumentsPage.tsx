import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { FileArchive, FileText, Plus, Search, Upload } from 'lucide-react'
import { api, type DocumentRecord, type Page, type Tender } from '../api'
import { Modal } from '../components/Modal'

export function DocumentsPage() {
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [open, setOpen] = useState(false)
  const [tender, setTender] = useState('')
  const [displayName, setDisplayName] = useState('')
  const [category, setCategory] = useState('source')
  const [sensitivity, setSensitivity] = useState('internal')
  const [file, setFile] = useState<File | null>(null)
  const documents = useQuery({ queryKey:['documents',search], queryFn:()=>api<Page<DocumentRecord>>(`/api/v1/documents/?ordering=-updated_at&pageSize=50&search=${encodeURIComponent(search)}`) })
  const tenders = useQuery({ queryKey:['document-tenders'], queryFn:()=>api<Page<Tender>>('/api/v1/tenders/?pageSize=100&ordering=-created_at') })
  const create = useMutation({
    mutationFn: async () => {
      const document = await api<DocumentRecord>('/api/v1/documents/', {method:'POST',body:JSON.stringify({tender,module:'tender',category,display_name:displayName,sensitivity})})
      if (file) { const data = new FormData(); data.append('file',file); await api(`/api/v1/documents/${document.id}/versions/`,{method:'POST',body:data}) }
      return document
    },
    onSuccess:()=>{queryClient.invalidateQueries({queryKey:['documents']});setOpen(false);setTender('');setDisplayName('');setFile(null)},
  })
  const submit=(event:FormEvent)=>{event.preventDefault();create.mutate()}
  return <>
    <div className="page-heading"><div><p className="eyebrow">Controlled information</p><h1>Documents</h1><p>Versioned tender evidence with checksum, safety state, and download history.</p></div><button className="primary-button compact" onClick={()=>setOpen(true)}><Plus size={16}/> Add document</button></div>
    <section className="panel data-panel"><div className="list-toolbar"><div className="list-search"><Search size={17}/><input value={search} onChange={(e)=>setSearch(e.target.value)} placeholder="Search documents…" aria-label="Search documents"/></div><span>{documents.data?.count ?? 0} controlled records</span></div><div className="data-table document-table"><div className="table-header"><span>Document</span><span>Tender</span><span>Category</span><span>Version</span><span>Sensitivity</span><span>Status</span></div>{documents.isLoading?<div className="loading-list">Loading documents…</div>:documents.data?.results.length===0?<div className="empty-state"><FileArchive size={28}/><strong>No controlled documents</strong><span>Add the first source document or generated artifact.</span></div>:documents.data?.results.map((item)=><div className="table-row" key={item.id}><div className="entity-cell"><span className="record-icon"><FileText size={17}/></span><div><strong>{item.display_name}</strong><small>{item.module}</small></div></div><span>{item.tender_number}</span><span>{item.category}</span><strong className="count-value">v{item.current_version}</strong><span>{item.sensitivity}</span><span className={`status ${item.status}`}>{item.status}</span></div>)}</div></section>
    {open&&<Modal title="Add controlled document" description="The original file becomes version 1 and is checksummed automatically." onClose={()=>setOpen(false)}><form className="modal-form" onSubmit={submit}><div className="form-grid"><label className="span-two">Tender<select value={tender} onChange={(e)=>setTender(e.target.value)} required><option value="">Select tender</option>{tenders.data?.results.map((item)=><option key={item.id} value={item.id}>{item.number} · {item.title}</option>)}</select></label><label className="span-two">Display name<input value={displayName} onChange={(e)=>setDisplayName(e.target.value)} required/></label><label>Category<select value={category} onChange={(e)=>setCategory(e.target.value)}><option value="source">Source document</option><option value="certificate">Certificate</option><option value="catalogue">Catalogue</option><option value="proposal">Proposal artifact</option><option value="acknowledgement">Acknowledgement</option></select></label><label>Sensitivity<select value={sensitivity} onChange={(e)=>setSensitivity(e.target.value)}><option value="internal">Internal</option><option value="customer">Customer-facing</option><option value="restricted">Restricted</option></select></label><label className="span-two file-picker"><Upload size={18}/><span>{file?.name || 'Choose a file up to the configured limit'}</span><input type="file" onChange={(e)=>setFile(e.target.files?.[0] ?? null)} required/></label></div>{create.error&&<div className="form-error">{create.error.message}</div>}<footer className="modal-actions"><button type="button" className="secondary-button" onClick={()=>setOpen(false)}>Cancel</button><button className="primary-button" disabled={create.isPending}>{create.isPending?'Uploading…':'Create and upload'}</button></footer></form></Modal>}
  </>
}
