export type User = {
  id: string
  email: string
  display_name: string
  department: string
  job_title: string
  roles: string[]
  permissions: string[]
}

export type Tender = {
  id: string
  number: string
  title: string
  customer_name: string
  department: string
  category: string
  submission_deadline: string
  owner_name: string
  status: string
  item_count: number
  customer: string
  owner: string
}

export type TenderItem = {
  id: string
  line_number: number
  description: string
  quantity: string
  unit_of_measure: string
  status: string
}

export type TenderDetail = Tender & { items: TenderItem[] }

export type Supplier = {
  id: string
  code: string
  legal_name: string
  trading_name: string
  email: string
  phone: string
  country_code: string
  status: string
  product_count: number
  primary_contact: { name: string; email: string; phone: string } | null
}

export type Rfq = {
  id: string
  number: string
  title: string
  tender: string
  tender_number: string
  tender_title: string
  response_deadline: string
  status: string
  supplier_count: number
  response_count: number
  version: number
  created_at: string
}

export type DocumentRecord = {
  id: string
  tender: string
  tender_number: string
  module: string
  category: string
  display_name: string
  sensitivity: string
  status: string
  current_version: number
  updated_at: string
  versions?: Array<{ id: string; version_number: number; original_name: string; scan_status: string; is_published: boolean }>
}

export type ApprovalInstance = {
  id: string
  entity_type: 'commercial_proposal' | 'technical_proposal' | 'document'
  entity_id: string
  title_snapshot: string
  requested_by_name: string
  requested_at: string
  status: string
  current_sequence: number
  steps: Array<{
    id: string
    sequence: number
    name_snapshot: string
    assigned_group_name: string | null
    assigned_user_name: string | null
    status: string
    due_at: string | null
  }>
}

export type Proposal = {
  id: string
  tender: string
  tender_number: string
  tender_title: string
  version: number
  revision_reason: string
  status: string
  currency?: string
  total_amount?: string
  created_at: string
}

export type SampleRequest = {
  id: string; tender: string; tender_number: string; tender_item: string; product_name: string
  quantity: string; unit_of_measure_snapshot: string; purpose: string; status: string
  return_required: boolean; required_by: string | null; evaluation_result: string
}

export type LabelTemplate = {
  id: string; code: string; name: string; label_type: string; version: number; width_mm: string
  height_mm: string; orientation: string; allowed_variables: string[]; status: string
}

export type LabelPrintJob = {
  id: string; template: string; template_name: string; template_version_snapshot: number
  source_type: string; source_id: string; copies: number; status: string; created_at: string
}

export type CustomerOrderLine = { id: string; tender_item: string; description_snapshot: string; quantity: string; unit_of_measure_snapshot: string; unit_price: string }
export type CustomerOrder = { id: string; number: string; tender: string; tender_number: string; customer_po_number: string; currency: string; status: string; total_amount: string; lines: CustomerOrderLine[] }
export type SupplierOrderLine = { id: string; customer_order_line: string; description: string; quantity: string; unit_price: string }
export type SupplierOrder = { id: string; number: string; customer_order: string; customer_order_number: string; tender_number: string; supplier: string; supplier_name: string; currency: string; status: string; lines: SupplierOrderLine[] }
export type ShipmentLine = { id: string; supplier_order_line: string; description: string; quantity: string }
export type Shipment = { id: string; number: string; supplier_order: string; supplier_order_number: string; tender_number: string; carrier: string; tracking_number: string; status: string; inspection_result: string; lines: ShipmentLine[] }
export type InvoiceEvidence = { id: string; customer_order: string; customer_order_number: string; tender_number: string; external_invoice_number: string; amount: string; currency: string; status: string; submitted_at: string }

export type Customer = { id:string; code:string; legal_name:string; trading_name:string; email:string; phone:string; tax_identifier:string; status:string; created_at:string }
export type ProductCategory = { id:string; code:string; name:string; is_active:boolean }
export type Product = { id:string; sku:string; name:string; description:string; category:string; category_name:string; manufacturer:string|null; manufacturer_name:string; specifications:Record<string,string>; unit_of_measure:string; status:string; created_at:string }
export type Role = { id:number; name:string; permissions:number[]; member_count:number }
export type AdminUser = { id:string; email:string; display_name:string; department:string; job_title:string; is_active:boolean; is_staff:boolean; must_change_password:boolean; groups:number[]; role_names:string[]; last_login:string|null; date_joined:string }

export type Page<T> = { count: number; next: string | null; previous: string | null; results: T[] }

function cookie(name: string) {
  return document.cookie.split('; ').find((row) => row.startsWith(`${name}=`))?.split('=')[1]
}

function firstErrorDetail(value: unknown): string | null {
  if (typeof value === 'string') return value
  if (Array.isArray(value)) return value.map(firstErrorDetail).find(Boolean) ?? null
  if (value && typeof value === 'object') {
    for (const [field, detail] of Object.entries(value)) {
      const message = firstErrorDetail(detail)
      if (message) return field === 'non_field_errors' ? message : `${field.replaceAll('_', ' ')}: ${message}`
    }
  }
  return null
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const isFormData = typeof FormData !== 'undefined' && init.body instanceof FormData
  const response = await fetch(path, {
    credentials: 'include',
    ...init,
    headers: {
      Accept: 'application/json',
      ...(init.body && !isFormData ? { 'Content-Type': 'application/json' } : {}),
      ...(cookie('csrftoken') ? { 'X-CSRFToken': decodeURIComponent(cookie('csrftoken')!) } : {}),
      ...init.headers,
    },
  })
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(firstErrorDetail(body?.details) ?? body?.message ?? 'Request failed')
  }
  return response.status === 204 ? (undefined as T) : response.json()
}

export async function signIn(email: string, password: string) {
  await api<{ csrfToken: string }>('/api/v1/auth/csrf/')
  return api<User>('/api/v1/auth/login/', { method: 'POST', body: JSON.stringify({ email, password }) })
}
