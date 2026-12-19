export interface Organization {
  id: string
  name: string
  slug: string
  description: string
  website: string
  timezone: string
  logo_url: string | null
  owner: string
  created_at: string
  updated_at: string
}

export interface OrganizationCreatePayload {
  name: string
  description: string
}

export interface OrganizationSettingsPayload {
  name: string
  description: string
  website: string
  timezone: string
}

export type OrganizationRole =
  | 'owner'
  | 'admin'
  | 'project_manager'
  | 'member'
  | 'guest'

export interface OrganizationMember {
  id: string
  organization: string
  user: string
  user_email: string
  username: string
  role: OrganizationRole
  created_at: string
  updated_at: string
}

export interface OrganizationInvitation {
  id: string
  organization: string
  invited_by: string
  email: string
  role: OrganizationRole
  status: 'pending' | 'accepted' | 'rejected' | 'revoked'
  expires_at: string
  accepted_at: string | null
  rejected_at: string | null
  revoked_at: string | null
  created_at: string
  updated_at: string
}
