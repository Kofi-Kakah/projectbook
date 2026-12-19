export interface Organization {
  id: string
  name: string
  slug: string
  description: string
  owner: string
  created_at: string
  updated_at: string
}

export interface OrganizationCreatePayload {
  name: string
  description: string
}
