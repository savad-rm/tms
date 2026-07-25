import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  Bell, Boxes, Building2, ChevronDown, CircleHelp, ClipboardCheck, FileCheck2, Files, FlaskConical,
  LayoutDashboard, LogOut, Menu, PackageSearch, Search, Settings, ShieldCheck, Sparkles,
  Send, Tags, Truck, Users2,
} from 'lucide-react'
import { api, type Page, type Tender, type User, signIn } from './api'
import { ApprovalsPage } from './views/ApprovalsPage'
import { DocumentsPage } from './views/DocumentsPage'
import { ProcurementPage } from './views/ProcurementPage'
import { ProposalsPage } from './views/ProposalsPage'
import { SuppliersPage } from './views/SuppliersPage'
import { SamplesPage } from './views/SamplesPage'
import { LabelsPage } from './views/LabelsPage'
import { SubmissionPage } from './views/SubmissionPage'
import { FulfillmentPage } from './views/FulfillmentPage'
import { AdministrationPage } from './views/AdministrationPage'
import { CustomersPage } from './views/CustomersPage'
import { ProductsPage } from './views/ProductsPage'
import { TendersPage } from './views/TendersPage'

const nav = [
  { label: 'Overview', icon: LayoutDashboard },
  { label: 'Tenders', icon: FileCheck2 },
  { label: 'Customers', icon: Building2 },
  { label: 'Products', icon: Boxes },
  { label: 'Suppliers', icon: Users2 },
  { label: 'Procurement', icon: PackageSearch },
  { label: 'Proposals', icon: FileCheck2 },
  { label: 'Documents', icon: Files },
  { label: 'Approvals', icon: ClipboardCheck },
  { label: 'Samples', icon: FlaskConical },
  { label: 'Labels', icon: Tags },
  { label: 'Submission', icon: Send },
  { label: 'Fulfillment', icon: Truck },
]

function initials(name: string) {
  return name.split(' ').filter(Boolean).slice(0, 2).map((part) => part[0]).join('').toUpperCase()
}

function statusLabel(status: string) {
  return status.replaceAll('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase())
}

function Login() {
  const queryClient = useQueryClient()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const login = useMutation({
    mutationFn: () => signIn(email, password),
    onSuccess: (user) => queryClient.setQueryData(['me'], user),
  })

  return (
    <main className="login-page">
      <section className="login-story">
        <div className="brand-mark large"><FileCheck2 size={26} /></div>
        <div>
          <p className="eyebrow">Tender intelligence, without the noise</p>
          <h1>Every tender.<br />One accountable journey.</h1>
          <p className="story-copy">Bring commercial, technical, procurement, finance, and logistics work into a single controlled workspace.</p>
        </div>
        <div className="trust-row"><ShieldCheck size={18} /><span>Permission controlled</span><span>·</span><span>Fully auditable</span></div>
      </section>
      <section className="login-panel">
        <form onSubmit={(event) => { event.preventDefault(); login.mutate() }} className="login-card">
          <div className="mobile-brand"><div className="brand-mark"><FileCheck2 size={21} /></div><strong>TMS</strong></div>
          <p className="eyebrow">Welcome back</p>
          <h2>Sign in to your workspace</h2>
          <p className="muted">Use your company account to continue.</p>
          <label>Email address<input autoFocus type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="name@company.com" required /></label>
          <label>Password<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Enter your password" required /></label>
          {login.error && <div className="form-error" role="alert">{login.error.message}</div>}
          <button className="primary-button" disabled={login.isPending}>{login.isPending ? 'Signing in…' : 'Sign in'}</button>
          <a className="help-link" href="mailto:support@example.com"><CircleHelp size={16} /> Need help signing in?</a>
        </form>
      </section>
    </main>
  )
}

function Metric({ label, value, detail, tone }: { label: string; value: string; detail: string; tone: string }) {
  return <article className="metric"><div className={`metric-icon ${tone}`}><Sparkles size={18} /></div><div><span>{label}</span><strong>{value}</strong><small>{detail}</small></div></article>
}

function Dashboard({ user }: { user: User }) {
  const queryClient = useQueryClient()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [section, setSection] = useState('Overview')
  const [tenderCreateRequested, setTenderCreateRequested] = useState(false)
  const tenders = useQuery({ queryKey: ['tenders'], queryFn: () => api<Page<Tender>>('/api/v1/tenders/?ordering=submission_deadline&pageSize=6') })
  const logout = useMutation({
    mutationFn: () => api<void>('/api/v1/auth/logout/', { method: 'POST' }),
    onSuccess: () => queryClient.setQueryData(['me'], null),
  })
  const records = tenders.data?.results ?? []
  const dueSoon = records.filter((t) => new Date(t.submission_deadline).getTime() - Date.now() < 7 * 86400000).length

  return (
    <div className="app-shell">
      <aside className={sidebarOpen ? 'sidebar open' : 'sidebar'}>
        <div className="brand"><div className="brand-mark"><FileCheck2 size={21} /></div><div><strong>TMS</strong><span>Tender workspace</span></div></div>
        <nav aria-label="Primary navigation">{nav.map(({ label, icon: Icon }) => <button key={label} onClick={() => { setSection(label); setSidebarOpen(false) }} className={section === label ? 'nav-item active' : 'nav-item'}><Icon size={19}/><span>{label}</span>{label === 'Tenders' && <b>{tenders.data?.count ?? 0}</b>}</button>)}</nav>
        <div className="sidebar-bottom"><button onClick={() => { setSection('Administration'); setSidebarOpen(false) }} className={section === 'Administration' ? 'nav-item active' : 'nav-item'}><Settings size={19}/><span>Administration</span></button><div className="environment"><ShieldCheck size={16}/><span>Secure workspace</span></div></div>
      </aside>
      <div className="workspace">
        <header className="topbar">
          <button className="icon-button menu-button" onClick={() => setSidebarOpen(!sidebarOpen)} aria-label="Toggle navigation"><Menu size={20}/></button>
          <div className="global-search"><Search size={18}/><input aria-label="Global search" placeholder="Search tenders, customers, products…"/><kbd>⌘ K</kbd></div>
          <div className="top-actions"><button className="icon-button" aria-label="Notifications"><Bell size={19}/><i /></button><button className="profile-button"><span>{initials(user.display_name)}</span><div><strong>{user.display_name}</strong><small>{user.job_title || user.department || 'Team member'}</small></div><ChevronDown size={16}/></button><button className="icon-button" onClick={() => logout.mutate()} aria-label="Sign out"><LogOut size={18}/></button></div>
        </header>
        <main className="content">
          {section === 'Tenders' ? <TendersPage user={user} createRequested={tenderCreateRequested} onCreateOpened={() => setTenderCreateRequested(false)} /> : section === 'Customers' ? <CustomersPage /> : section === 'Products' ? <ProductsPage /> : section === 'Suppliers' ? <SuppliersPage /> : section === 'Procurement' ? <ProcurementPage /> : section === 'Proposals' ? <ProposalsPage /> : section === 'Documents' ? <DocumentsPage /> : section === 'Approvals' ? <ApprovalsPage /> : section === 'Samples' ? <SamplesPage /> : section === 'Labels' ? <LabelsPage /> : section === 'Submission' ? <SubmissionPage /> : section === 'Fulfillment' ? <FulfillmentPage /> : section === 'Administration' ? <AdministrationPage currentUser={user} /> : <>
          <div className="page-heading"><div><p className="eyebrow">Operations overview</p><h1>Good morning, {user.display_name.split(' ')[0]}</h1><p>Here’s what needs your team’s attention today.</p></div><button className="primary-button compact" onClick={() => { setSection('Tenders'); setTenderCreateRequested(true) }}>+ Register tender</button></div>
          <section className="metrics" aria-label="Key metrics">
            <Metric label="Active tenders" value={String(tenders.data?.count ?? '—')} detail="Across all stages" tone="teal"/>
            <Metric label="Due this week" value={String(dueSoon)} detail="Submission deadlines" tone="amber"/>
            <Metric label="Awaiting approval" value="0" detail="Your decision queue" tone="violet"/>
            <Metric label="Award rate" value="—" detail="Insufficient history" tone="blue"/>
          </section>
          <section className="dashboard-grid">
            <article className="panel tender-panel">
              <div className="panel-header"><div><h2>Priority tenders</h2><p>Nearest deadlines across active work</p></div><button className="text-button" onClick={() => setSection('Tenders')}>View all →</button></div>
              {tenders.isLoading ? <div className="loading-list">Loading current work…</div> : tenders.error ? <div className="empty-state">We couldn’t load tenders. Try again shortly.</div> : records.length === 0 ? <div className="empty-state"><FileCheck2 size={28}/><strong>No tenders registered yet</strong><span>Create the first tender to begin the controlled workflow.</span></div> : <div className="tender-list">{records.map((tender) => <div className="tender-row" key={tender.id}><div className="tender-main"><span className="record-icon"><FileCheck2 size={17}/></span><div><strong>{tender.title}</strong><small>{tender.number} · {tender.customer_name}</small></div></div><span className={`status ${tender.status}`}>{statusLabel(tender.status)}</span><div className="deadline"><small>Deadline</small><strong>{new Intl.DateTimeFormat(undefined, { day: '2-digit', month: 'short' }).format(new Date(tender.submission_deadline))}</strong></div><button className="row-action" onClick={() => setSection('Tenders')} aria-label={`Open ${tender.number}`}>→</button></div>)}</div>}
            </article>
            <aside className="panel activity-panel"><div className="panel-header"><div><h2>My work queue</h2><p>Items assigned to you</p></div></div><div className="queue-item"><span className="queue-number">0</span><div><strong>Approvals</strong><small>No decisions pending</small></div></div><div className="queue-item"><span className="queue-number">{dueSoon}</span><div><strong>Deadlines</strong><small>Due within seven days</small></div></div><div className="queue-item"><span className="queue-number">0</span><div><strong>Exceptions</strong><small>Nothing blocked</small></div></div><div className="all-clear"><ShieldCheck size={20}/><div><strong>Workflow is clear</strong><span>No critical exceptions detected.</span></div></div></aside>
          </section>
          </>}
        </main>
      </div>
    </div>
  )
}

export function App() {
  const me = useQuery({ queryKey: ['me'], queryFn: () => api<User>('/api/v1/auth/me/'), retry: false })
  if (me.isLoading) return <div className="boot-screen"><div className="brand-mark"><FileCheck2 size={22}/></div><span>Preparing your workspace…</span></div>
  return me.data ? <Dashboard user={me.data} /> : <Login />
}
