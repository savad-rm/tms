import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Building2, Mail, MapPin, Plus, Search, Users2 } from 'lucide-react'
import { api, type Page, type Supplier } from '../api'
import { Modal } from '../components/Modal'

const emptyForm = { code: '', legal_name: '', trading_name: '', email: '', phone: '', country_code: '' }

export function SuppliersPage() {
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [showCreate, setShowCreate] = useState(false)
  const [form, setForm] = useState(emptyForm)
  const suppliers = useQuery({
    queryKey: ['suppliers', search],
    queryFn: () => api<Page<Supplier>>(`/api/v1/suppliers/?ordering=legal_name&pageSize=50&search=${encodeURIComponent(search)}`),
  })
  const create = useMutation({
    mutationFn: () => api<Supplier>('/api/v1/suppliers/', { method: 'POST', body: JSON.stringify(form) }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['suppliers'] })
      setForm(emptyForm)
      setShowCreate(false)
    },
  })

  const submit = (event: FormEvent) => { event.preventDefault(); create.mutate() }

  return (
    <>
      <div className="page-heading"><div><p className="eyebrow">Master data</p><h1>Suppliers</h1><p>Qualify sourcing partners, capabilities, contacts, and certifications.</p></div><button className="primary-button compact" onClick={() => setShowCreate(true)}><Plus size={16}/> Add supplier</button></div>
      <section className="panel data-panel">
        <div className="list-toolbar"><div className="list-search"><Search size={17}/><input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search suppliers…" aria-label="Search suppliers"/></div><span>{suppliers.data?.count ?? 0} suppliers</span></div>
        <div className="data-table supplier-table" role="table" aria-label="Suppliers">
          <div className="table-header" role="row"><span>Supplier</span><span>Contact</span><span>Country</span><span>Products</span><span>Status</span></div>
          {suppliers.isLoading ? <div className="loading-list">Loading suppliers…</div> : suppliers.error ? <div className="empty-state">Unable to load supplier data.</div> : suppliers.data?.results.length === 0 ? <div className="empty-state"><Users2 size={28}/><strong>No suppliers found</strong><span>Add the first sourcing partner or change your search.</span></div> : suppliers.data?.results.map((supplier) => <div className="table-row" role="row" key={supplier.id}><div className="entity-cell"><span className="record-icon"><Building2 size={17}/></span><div><strong>{supplier.legal_name}</strong><small>{supplier.code}{supplier.trading_name ? ` · ${supplier.trading_name}` : ''}</small></div></div><div className="stacked-cell"><span>{supplier.primary_contact?.name || supplier.email || '—'}</span><small>{supplier.primary_contact?.email || supplier.phone}</small></div><span className="icon-text"><MapPin size={14}/>{supplier.country_code || 'Not set'}</span><strong className="count-value">{supplier.product_count}</strong><span className={`status ${supplier.status}`}>{supplier.status.replaceAll('_', ' ')}</span></div>)}</div>
      </section>
      {showCreate && <Modal title="Add supplier" description="Create the supplier profile. Qualification and approval follow as controlled steps." onClose={() => setShowCreate(false)}><form className="modal-form" onSubmit={submit}><div className="form-grid"><label>Supplier code<input value={form.code} onChange={(e) => setForm({...form, code:e.target.value.toUpperCase()})} placeholder="SUP-001" required/></label><label>Legal name<input value={form.legal_name} onChange={(e) => setForm({...form, legal_name:e.target.value})} required/></label><label>Trading name<input value={form.trading_name} onChange={(e) => setForm({...form, trading_name:e.target.value})}/></label><label>Country code<input value={form.country_code} maxLength={2} onChange={(e) => setForm({...form, country_code:e.target.value.toUpperCase()})} placeholder="AE"/></label><label>Email<input type="email" value={form.email} onChange={(e) => setForm({...form, email:e.target.value})}/></label><label>Phone<input value={form.phone} onChange={(e) => setForm({...form, phone:e.target.value})}/></label></div>{create.error && <div className="form-error" role="alert">{create.error.message}</div>}<footer className="modal-actions"><button type="button" className="secondary-button" onClick={() => setShowCreate(false)}>Cancel</button><button className="primary-button" disabled={create.isPending}>{create.isPending ? 'Creating…' : <><Mail size={16}/> Create supplier</>}</button></footer></form></Modal>}
    </>
  )
}
