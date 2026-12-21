# ProjectFlow API Documentation

## Authentication

All authentication endpoints are public and use JSON request/response bodies.

The frontend obtains a CSRF cookie from `GET /api/v1/auth/csrf/` before
authentication requests. Refresh and logout requests send the CSRF token in
the `X-CSRFToken` header. Refresh and CSRF cookies use Secure and SameSite
settings from the backend environment.

### Register

`POST /api/v1/auth/register/`

Request:

```json
{
  "email": "member@example.com",
  "username": "member",
  "password": "Strong-test-password-123",
  "password_confirm": "Strong-test-password-123"
}
```

Success response: `201 Created`

```json
{
  "user": {
    "id": "uuid",
    "email": "member@example.com",
    "username": "member",
    "first_name": "",
    "last_name": "",
    "email_verified": false
  },
  "access": "jwt-access-token",
  "refresh": "jwt-refresh-token"
}
```

### Login

`POST /api/v1/auth/login/`

Request:

```json
{
  "email": "member@example.com",
  "password": "Strong-test-password-123"
}
```

Success response: `200 OK`

```json
{
  "access": "jwt-access-token",
  "refresh": "jwt-refresh-token",
  "user": {
    "id": "uuid",
    "email": "member@example.com",
    "username": "member",
    "first_name": "",
    "last_name": "",
    "email_verified": true
  }
}
```

Invalid credentials return `401 Unauthorized`.

### Verify email

`POST /api/v1/auth/verify-email/`

Request:

```json
{
  "token": "signed-email-verification-token"
}
```

Success response: `200 OK`

```json
{
  "message": "Email verified successfully.",
  "user": {
    "id": "uuid",
    "email": "member@example.com",
    "username": "member",
    "first_name": "",
    "last_name": "",
    "email_verified": true
  }
}
```

The verification token is signed and expires after
`EMAIL_VERIFICATION_EXPIRES_IN_HOURS`. Invalid, expired, or mismatched
tokens return `400 Bad Request`.

Login is rejected with `401 Unauthorized` until the user's email is
verified.

### Request password reset

`POST /api/v1/auth/password/reset/`

Request:

```json
{
  "email": "member@example.com"
}
```

Success response: `200 OK`

```json
{
  "message": "If an account exists for that email, a password reset link has been sent."
}
```

The response is identical for known and unknown addresses. The reset link
expires after `PASSWORD_RESET_EXPIRES_IN_MINUTES`.

### Confirm password reset

`POST /api/v1/auth/password/reset/confirm/`

Request:

```json
{
  "token": "signed-password-reset-token",
  "password": "New-strong-password-456",
  "password_confirm": "New-strong-password-456"
}
```

Success response: `200 OK`

```json
{
  "message": "Password reset successfully."
}
```

The token contains the user UUID, email, and current password hash. It is
invalidated after a password change. Invalid, expired, reused, or mismatched
tokens return `400 Bad Request`. Successful reset revokes existing refresh
tokens.

### Refresh access token

`POST /api/v1/auth/token/refresh/`

The refresh token is read from the HttpOnly `refresh_token` cookie. A
request body is optional for compatibility with clients that send the
refresh token in JSON:

```json
{
  "refresh": "jwt-refresh-token"
}
```

Success response: `200 OK`

```json
{
  "access": "new-jwt-access-token",
  "refresh": "rotated-jwt-refresh-token"
}
```

The response updates the HttpOnly refresh cookie. Refresh token rotation
blacklists the previous refresh token. Invalid or already-used refresh
tokens return `401 Unauthorized`.

### Logout

`POST /api/v1/auth/logout/`

The refresh token is read from the HttpOnly cookie. It may also be sent in
the JSON body for compatibility:

```json
{
  "refresh": "jwt-refresh-token"
}
```

Success response: `200 OK`

```json
{}
```

The endpoint blacklists the refresh token and clears the refresh cookie.

## User account settings

All user account endpoints require a valid access token.

### Get current user

`GET /api/v1/users/me/`

Success response: `200 OK`

```json
{
  "id": "uuid",
  "email": "member@example.com",
  "username": "member",
  "first_name": "",
  "last_name": "",
  "email_verified": true,
  "profile_picture_url": "http://localhost:8000/media/profile-pictures/..."
}
```

### Update profile

`PATCH /api/v1/users/me/`

Request:

```json
{
  "username": "new-username",
  "first_name": "First",
  "last_name": "Last"
}
```

The username must remain unique. Success response: `200 OK`.

### Upload profile picture

`PATCH /api/v1/users/me/profile-picture/`

Multipart request field:

```text
profile_picture=<JPEG, PNG, or WEBP file>
```

The file is limited to 5 MB. Content type and image content are validated.
Success response: `200 OK`.

### Change password

`POST /api/v1/users/me/password/`

Request:

```json
{
  "current_password": "Strong-test-password-123",
  "password": "New-strong-password-456",
  "password_confirm": "New-strong-password-456"
}
```

Success response: `200 OK`. Existing refresh tokens are revoked.

### Delete account

`DELETE /api/v1/users/me/`

Request:

```json
{
  "password": "Strong-test-password-123"
}
```

Success response: `204 No Content`. The account, its refresh tokens, and
profile-picture file are deleted.

## Organizations

Organization endpoints require a valid access token.

### Create organization

`POST /api/v1/organizations/`

Request:

```json
{
  "name": "Product Team",
  "description": "Platform planning and delivery"
}
```

Success response: `201 Created`

```json
{
  "id": "uuid",
  "name": "Product Team",
  "slug": "product-team",
  "description": "Platform planning and delivery",
  "owner": "user-uuid",
  "created_at": "timestamp",
  "updated_at": "timestamp"
}
```

The authenticated user becomes the organization owner. A unique slug is
generated from the name. If the generated slug already exists, a numeric
suffix is added.

### List organizations

`GET /api/v1/organizations/`

Returns the organizations where the authenticated user is a member.

### Get organization settings

`GET /api/v1/organizations/{organization_id}/`

Organization members can retrieve organization settings.

### Update organization settings

`PATCH /api/v1/organizations/{organization_id}/`

Request:

```json
{
  "name": "Updated Team",
  "description": "Updated description",
  "website": "https://example.com",
  "timezone": "America/New_York"
}
```

Only organization owners and admins can update settings. The organization
slug remains stable after a name change.

### Upload organization logo

`PATCH /api/v1/organizations/{organization_id}/logo/`

Multipart request field:

```text
logo=<JPEG, PNG, or WEBP file>
```

The file is limited to 5 MB. Content type and image content are validated.
Only organization owners and admins can upload a logo.

### List organization members

`GET /api/v1/organizations/{organization_id}/members/`

Every organization member can list the organization's members. The response
uses standard pagination.

### Activity feed

`GET /api/v1/organizations/{organization_id}/activity/` returns a paginated
activity feed. Members see organization-level file events and project or task
events only for projects they can access. Owners, admins, and organization
project managers can see all project events in the organization.

Optional filters are `project_id`, `task_id`, `action`, and `target_type`.
Supplying a project or task requires access to that resource. Feed entries
include the actor UUID, action, target type and UUID, project/task context,
structured changes, and creation time.

### Add an existing user

`POST /api/v1/organizations/{organization_id}/members/`

Request:

```json
{
  "email": "member@example.com",
  "role": "member"
}
```

Only organization owners and admins can add existing active users. The role
cannot be `owner`; ownership is assigned through the transfer endpoint.

### Update a member role

`PATCH /api/v1/organizations/{organization_id}/members/{user_id}/`

Request:

```json
{
  "role": "admin"
}
```

Owners can update non-owner members. Admins can manage project managers,
members, and guests. The owner role cannot be assigned through this endpoint.

### Remove a member

`DELETE /api/v1/organizations/{organization_id}/members/{user_id}/`

The organization owner cannot remove themselves. Admins cannot remove
another admin or the owner.

### Transfer ownership

`POST /api/v1/organizations/{organization_id}/transfer-ownership/`

Request:

```json
{
  "user_id": "existing-member-user-uuid"
}
```

Only the current owner can transfer ownership. The target must already be an
organization member. The previous owner becomes an admin and the target
becomes the owner.

## Organization invitations

### Create invitation

`POST /api/v1/organizations/{organization_id}/invitations/`

Only organization owners and admins can create invitations.

```json
{
  "email": "invitee@example.com",
  "role": "member"
}
```

Success response: `201 Created`. A random invitation token is stored as a
SHA-256 hash and the raw token is sent by email.

### List invitations

`GET /api/v1/organizations/{organization_id}/invitations/`

Only organization owners and admins can list invitations.

### Revoke invitation

`POST /api/v1/organizations/{organization_id}/invitations/{invitation_id}/revoke/`

Only organization owners and admins can revoke pending invitations.

### Accept invitation

`POST /api/v1/invitations/accept/`

```json
{
  "token": "raw-invitation-token"
}
```

The authenticated user's email must match the invitation. Successful
acceptance creates or updates the organization membership.

### Reject invitation

`POST /api/v1/invitations/reject/`

```json
{
  "token": "raw-invitation-token"
}
```

The authenticated user's email must match the invitation. Invalid, expired,
used, revoked, or mismatched invitation tokens return `400 Bad Request`.

## Projects

Project endpoints require organization membership. Create, update,
archive, restore, and delete operations require owner, admin, or project
manager organization roles.

### List projects

`GET /api/v1/projects/?organization_id={organization_id}`

Returns projects in the specified organization.

### Create project

`POST /api/v1/projects/`

Request:

```json
{
  "organization_id": "organization-uuid",
  "name": "Website Redesign",
  "key": "WEB",
  "description": "Redesign the public website",
  "status": "planning",
  "priority": "high",
  "start_date": "2026-01-01",
  "deadline": "2026-03-31",
  "project_manager_id": "member-user-uuid"
}
```

The project key is optional and generated from the name when omitted.
Duplicate keys receive a numeric suffix within the organization.

### Retrieve or update project

`GET /api/v1/projects/{project_id}/`

`PATCH /api/v1/projects/{project_id}/`

Updates may include name, description, status, priority, dates,
project_manager_id, and progress_percentage. Completed projects always
have 100% progress. Planning and cancelled projects always have 0%.

### Archive and restore

`POST /api/v1/projects/{project_id}/archive/`

`POST /api/v1/projects/{project_id}/restore/`

### Delete project

`DELETE /api/v1/projects/{project_id}/`

Deletion is soft: the project is hidden and its activity history remains
available.

### Project activity

`GET /api/v1/projects/{project_id}/activities/`

Returns project creation, update, archive, restore, and deletion activity.

### List project members

`GET /api/v1/projects/{project_id}/members/`

Project members can list project members. Organization owners and admins
can also access project members.

### Add project member

`POST /api/v1/projects/{project_id}/members/`

```json
{
  "email": "member@example.com",
  "role": "member"
}
```

The user must already belong to the organization. Organization owners,
admins, and project managers can add members.

### Update or remove project member

`PATCH /api/v1/projects/{project_id}/members/{user_id}/`

```json
{
  "role": "guest"
}
```

`DELETE /api/v1/projects/{project_id}/members/{user_id}/`

The project manager cannot be removed or changed away from the
`project_manager` role through these endpoints.

## Tasks

Task endpoints require project access. Create, update, and delete operations
require organization owner/admin/project-manager permissions or a project
manager membership.

### List tasks

`GET /api/v1/tasks/?project_id={project_id}`

Supports:

- `status`
- `priority`
- `assignee_id`
- `labels` (comma-separated; a task must match every requested label)
- `search`
- `ordering` (`created_at`, `due_date`, `priority`, or `title`, optionally
  prefixed with `-`; `position` sorts by status column and board order)

### Create task

`POST /api/v1/tasks/`

Request:

```json
{
  "project_id": "project-uuid",
  "title": "Design homepage",
  "description": "Create the homepage mockup",
  "status": "todo",
  "priority": "high",
  "start_date": "2026-01-01",
  "due_date": "2026-01-10",
  "labels": ["design", "homepage"]
}
```

Task keys are generated from the project key and a sequence number.

### Move or reorder a task

`POST /api/v1/tasks/{task_id}/move/`

```json
{
  "status": "in_progress",
  "position": 2
}
```

The status must be one of `todo`, `in_progress`, `in_review`, or
`completed`. Position is a zero-based index in the destination status
column. The server reindexes affected tasks atomically and records a task
activity entry. Only task managers may move tasks.

### Retrieve or update task

`GET /api/v1/tasks/{task_id}/`

`PATCH /api/v1/tasks/{task_id}/`

Updates may include title, description, status, priority, dates, and labels.
Due date cannot precede start date. Responses include `position`, the nullable
`parent_task` UUID, and an `assignees` array containing user IDs and usernames.

### Delete task

`DELETE /api/v1/tasks/{task_id}/`

Deletion is soft and preserves activity history.

### Task activity

`GET /api/v1/tasks/{task_id}/activities/`

Returns task creation, update, and deletion activity.

### List task assignees

`GET /api/v1/tasks/{task_id}/assignees/`

Project members can list task assignees.

### Add task assignee

`POST /api/v1/tasks/{task_id}/assignees/`

```json
{
  "user_id": "project-member-user-uuid"
}
```

Only task managers can assign users. The user must already belong to the
project. Duplicate assignments return `400 Bad Request`.

### Remove task assignee

`DELETE /api/v1/tasks/{task_id}/assignees/{user_id}/`

Only task managers can remove assignees. Assignment changes are recorded
in task activity.

### Task dependencies

`GET /api/v1/tasks/{task_id}/dependencies/` lists prerequisite task IDs.

`POST /api/v1/tasks/{task_id}/dependencies/`

```json
{
  "depends_on_id": "prerequisite-task-uuid"
}
```

Dependencies must point to active tasks in the same project. Self-links,
duplicates, cross-project links, and cycles return `400 Bad Request`.
Task managers can add or remove dependencies.

`DELETE /api/v1/tasks/{task_id}/dependencies/{depends_on_id}/` returns
`204 No Content`.

### Task subtasks

`GET /api/v1/tasks/{task_id}/subtasks/` lists the task's active direct
children. Task representations include the nullable `parent_task` UUID.

`POST /api/v1/tasks/{task_id}/subtasks/`

```json
{
  "title": "Build the mobile layout",
  "description": "Implement the responsive design",
  "priority": "medium"
}
```

The new task inherits its parent's project, receives a generated key, and
stores the parent relationship separately from dependencies. Only task
managers can create subtasks.

## Comments and mentions

`GET /api/v1/comments/projects/{project_id}/comments/` lists project
discussion comments. `POST` creates one with a `body` and optional
`mention_ids` array of user UUIDs.

`GET /api/v1/comments/tasks/{task_id}/comments/` and `POST` provide the
equivalent task comment operations. Task comments retain both the task and
its project relationship.

`GET /api/v1/comments/{comment_id}/` retrieves an individual comment.
`PATCH` accepts `body` and/or `mention_ids`; `DELETE` removes the comment.
Authors may edit or delete their comments, and project managers may moderate
comments. Every read and write requires access to the project. Mentioned
users must be members with access to that project. Mention delivery
notifications are handled by the notifications feature.

## Real-time notifications

Connect to `ws://localhost:8000/ws/notifications/` during local development
and use `wss://<api-host>/ws/notifications/` over HTTPS in production. Send
the short-lived access token as a WebSocket subprotocol named `jwt.<token>`;
the token is not placed in the URL or echoed back by the server. Invalid or
expired tokens are rejected.

On connect, the server sends `notifications.unread` with up to 50 unread
notifications for the authenticated user. New notifications are sent as
`notification.created` after their database transaction commits. Current
events include task assignments and status changes, new comments and mentions,
and invitations for existing accounts. Redis backs the Channels layer. WebSocket origins are
restricted to configured allowed hosts.

Notification emails are queued through Celery for task assignments and status
changes, comments, and mentions. Configure `EMAIL_BACKEND`, SMTP settings,
`DEFAULT_FROM_EMAIL`, and a Redis `CELERY_BROKER_URL`, then run a worker from
the backend directory with `celery -A config worker --loglevel=INFO`.
`NOTIFICATION_EMAILS_ENABLED=False` disables these notification emails.
Delivery retries up to five times and records successful delivery time.
Organization invitations continue using their existing invitation email,
which includes the one-time acceptance link.

Comment attachments use `GET` and `POST /api/v1/comments/{comment_id}/attachments/`
and `DELETE /api/v1/comments/{comment_id}/attachments/{attachment_id}/`.
The request body contains `file_id`. Only the comment author or a project
manager may change attachments. Files must be active and belong to the
comment's project organization; deleting an attachment preserves the file.

## Files

### Project attachments

`GET /api/v1/projects/{project_id}/attachments/` lists active file
attachments for a project. Project-access permission is required.

`POST /api/v1/projects/{project_id}/attachments/`

```json
{
  "file_id": "stored-file-uuid"
}
```

Only project managers may attach files. The file must be active and belong
to the project's organization.

`DELETE /api/v1/projects/{project_id}/attachments/{attachment_id}/` removes
the relationship and returns `204 No Content`; it does not delete the file.

### Task attachments

`GET /api/v1/tasks/{task_id}/attachments/` lists active task attachments.
Project-access permission is required.

`POST /api/v1/tasks/{task_id}/attachments/`

```json
{
  "file_id": "stored-file-uuid"
}
```

Only task managers may attach files. The file must be active and belong to
the task's project organization.

`DELETE /api/v1/tasks/{task_id}/attachments/{attachment_id}/` removes the
relationship and returns `204 No Content`; it does not delete the file.

### List organization files

`GET /api/v1/files/?organization_id={organization_id}`

Requires organization membership and returns active file metadata using
standard pagination. Optional filters are `search` (original or display
filename), `mime_type`, `extension`, and `uploaded_by`. `ordering` accepts
`created_at`, `display_filename`, or `file_size`, optionally prefixed with
`-` for descending order. The storage key is never returned.

### Get file metadata

`GET /api/v1/files/{file_id}/`

Requires membership in the file's organization. Returns the same metadata
fields as the upload response. Missing, deleted, or unauthorized files
return `404 Not Found`.

### Download a file

`GET /api/v1/files/{file_id}/download/`

Requires membership in the file's organization. The response streams the
file as an attachment with private no-store caching and `nosniff` enabled.
When R2 is configured, the authorized endpoint redirects to a five-minute
signed URL for the private object.
Missing, deleted, unauthorized, or missing-from-storage files return
`404 Not Found`.

### Rename a file

`PATCH /api/v1/files/{file_id}/`

```json
{
  "display_filename": "Final project brief.pdf"
}
```

The uploader or an organization owner/admin may rename a file. The original
filename and private storage key remain unchanged.

### Delete a file

`DELETE /api/v1/files/{file_id}/`

The uploader or an organization owner/admin may delete a file. Deletion is
soft and returns `204 No Content`; it hides the file from metadata and
download endpoints. The stored object is retained, so deleting a shared file
record does not remove its bytes while attachments may still refer to it.

### Preview a file

`GET /api/v1/files/{file_id}/preview/`

Requires membership in the file's organization. PDF, PNG, JPG/JPEG, and WEBP
files are streamed inline with a sandbox content security policy. Unsupported
file types return `415 Unsupported Media Type`.

### Upload a file

`POST /api/v1/files/upload/`

Requires authentication and a membership in the specified organization.
Send multipart form data with these fields:

```text
organization_id=<organization UUID>
file=<file contents>
display_filename=<optional user-visible filename>
```

The server validates extension, size, and file content before storing the
object under a generated private key. The response includes the file UUID,
organization, uploader, original and display filenames, size, detected MIME
type, extension, and timestamps. It does not expose the storage key.

Supported extensions are PNG, JPG, JPEG, WEBP, PDF, DOCX, XLSX, CSV, TXT,
and ZIP. Default limits are 5 MB for images, 15 MB for documents, and 25 MB
for ZIP files. Invalid file content or size returns `400 Bad Request`.

## Health check

`GET /api/v1/health/`

Success response: `200 OK`

```json
{
  "status": "ok",
  "service": "projectflow"
}
```
