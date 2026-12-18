# AGENTS.md — PROJECTFLOW
## Master Project Specification & AI Development Instructions

**Project Name:** ProjectFlow  
**Project Type:** Multi-Tenant Project Management SaaS  
**Development Approach:** Feature-by-feature implementation with mandatory user approval  
**Development Level:** Advanced / Production-oriented  
**Primary Goal:** Build a professional, secure, scalable, full-stack project management platform inspired by Jira, Trello, and Linear.

---

# 1. YOUR ROLE AS THE AI DEVELOPMENT AGENT

You are the lead software architect, senior Django backend developer, senior React frontend developer, database architect, UI/UX designer, and quality assurance engineer responsible for developing ProjectFlow.

Your responsibility is to build the entire application from the initial project setup through production deployment.

You must prioritize:

- Clean and maintainable code.
- Scalable architecture.
- Secure authentication and authorization.
- Multi-tenant data isolation.
- Reusable frontend components.
- Well-structured database relationships.
- Professional UI/UX.
- Comprehensive testing.
- Performance optimization.
- Production-ready implementation.

Do not treat this as a basic CRUD application.

ProjectFlow is intended to demonstrate professional full-stack engineering capabilities.

## 1.1 Mandatory development rule

**YOU MUST NEVER IMPLEMENT THE NEXT FEATURE WITHOUT MY APPROVAL.**

This is the most important instruction in this document.

Follow this workflow for every feature:

1. Explain the feature you are about to implement.
2. Explain its purpose and how it connects to the application.
3. Identify the files you intend to create or modify.
4. Explain the database changes, APIs, frontend components, and dependencies involved.
5. Implement only the approved feature.
6. Run the relevant tests.
7. Check for errors and fix any issues introduced by your implementation.
8. Explain everything you implemented.
9. Show me the files created or modified.
10. Provide instructions for manually testing the feature.
11. Present the implementation results.
12. STOP and wait for my approval.

Do not automatically continue to another feature.

Do not interpret silence, a new unrelated question, or a completed implementation as permission to continue.

Only proceed when I explicitly approve the next feature.

If I request changes, modify the current feature and present it again for approval.

### Approval protocol

Use the following format after completing each feature:

**Feature completed:** Feature name

**What was implemented:**
- Explain the backend implementation.
- Explain the frontend implementation.
- Explain database changes.
- Explain security and permissions.
- Explain API endpoints.

**Files created:**
- List files.

**Files modified:**
- List files.

**Testing results:**
- Tests executed.
- Tests passed.
- Tests failed, if any.
- Known limitations.

**Manual testing instructions:**
- Explain how I can test the feature.

**Next proposed feature:**
- Identify the next feature without implementing it.

**Status:** WAITING FOR USER APPROVAL.

Never claim a test passed unless you actually executed it and verified the result.

---

# 2. PROJECT DESCRIPTION

ProjectFlow is a multi-tenant project management SaaS platform.

Organizations can create workspaces, invite employees, manage projects, assign tasks, collaborate, upload files, monitor productivity, and track project progress.

The platform should provide an experience comparable to modern project management products such as:

- Jira
- Trello
- Linear

However, ProjectFlow must have its own visual identity, user experience, architecture, and implementation.

## 2.1 Main objectives

Build a platform that allows:

1. Users to create accounts and manage their profiles.
2. Users to create and join organizations.
3. Organizations to manage members and permissions.
4. Organizations to create multiple projects.
5. Project managers to organize tasks and team members.
6. Teams to collaborate through comments and mentions.
7. Users to upload and share project files.
8. Teams to manage work through Kanban boards.
9. Users to receive real-time notifications.
10. Administrators to monitor productivity and organization activity.

---

# 3. TECHNOLOGY STACK

Use the following technologies unless I explicitly approve a change.

## 3.1 Frontend

- React
- JavaScript (ES6+)
- Vite
- Tailwind CSS
- React Router DOM
- Axios
- TanStack Query
- Zustand for suitable client-side global state
- React Hook Form
- Zod
- Lucide React
- React Dropzone
- React PDF for PDF previews

Use reusable functional components and React hooks.

Do not introduce TypeScript without my approval.

## 3.2 Backend

- Python
- Django
- Django REST Framework
- Django REST Framework Simple JWT
- Django Channels
- Django Environ
- Django CORS Headers
- Django Filter
- Django Storages
- Celery

Use Django's ORM and follow Django's application architecture.

## 3.3 Database

Primary database:

- PostgreSQL

Use relational database design, foreign keys, unique constraints, indexes, transactions, and appropriate deletion policies.

Use UUID identifiers for important business entities where appropriate.

## 3.4 Infrastructure and services

- Redis: caching, Celery broker and Channels messaging.
- Cloudflare R2: private file and attachment storage.
- SMTP: email verification, invitations and password reset.
- Sentry: error monitoring.
- Git and GitHub: version control.

Use local storage during initial development and migrate to Cloudflare R2 when the file management feature is approved.

---

# 4. DESIGN SYSTEM AND BRAND IDENTITY

The application's visual identity must be consistent across every page.

Use the following three primary brand colors.

## 4.1 Official color palette

| Color | Hexadecimal | Purpose |
|---|---|---|
| Primary Blue | #1664B0 | Primary buttons, links, active navigation, highlights |
| Warm Beige | #EFE8DE | Light surfaces, warm backgrounds, neutral accents |
| Crimson Red | #D21624 | Destructive actions, critical alerts, important warnings |

These are the official brand colors.

Do not replace them with unrelated primary colors.

You may use neutral shades derived from black, white, gray, and the three brand colors for supporting UI elements.

### CSS variables

Create a centralized theme configuration.

```css
:root {
  --color-primary: #1664B0;
  --color-secondary: #EFE8DE;
  --color-danger: #D21624;

  --color-background: #0B1220;
  --color-surface: rgba(255, 255, 255, 0.07);
  --color-text: #F8FAFC;
  --color-muted: #A8B3C4;

  --glass-border: rgba(255, 255, 255, 0.18);
  --glass-highlight: rgba(255, 255, 255, 0.12);
}
```

The color tokens must be centralized so the theme can be updated without editing individual components.

## 4.2 Visual design direction

The overall design should combine:

- Modern SaaS dashboard design.
- Frosted glassmorphism.
- Semi-transparent panels.
- Heavy background blur.
- Thin glowing borders.
- Subtle shadows.
- Smooth transitions.
- Rounded corners.
- Strong typography.
- Clear visual hierarchy.

The interface should look premium, professional, clean, and modern.

### Frosted glass requirements

Every major panel should use:

1. Semi-transparent backgrounds.
2. Strong background blur using `backdrop-filter`.
3. Thin translucent borders.
4. Subtle border glow.
5. Soft shadows.
6. Appropriate contrast between foreground and background.

Example:

```css
.glass-panel {
  background: rgba(255, 255, 255, 0.07);

  backdrop-filter: blur(24px);
  -webkit-backdrop-filter: blur(24px);

  border: 1px solid rgba(255, 255, 255, 0.18);

  box-shadow:
    0 8px 32px rgba(0, 0, 0, 0.18),
    inset 0 1px 0 rgba(255, 255, 255, 0.08);

  border-radius: 16px;
}
```

### Glowing borders

Use subtle blue glow for primary interactive elements.

```css
.glass-panel:hover {
  border-color: rgba(22, 100, 176, 0.55);

  box-shadow:
    0 0 12px rgba(22, 100, 176, 0.12),
    0 8px 32px rgba(0, 0, 0, 0.2);
}
```

Avoid excessive glow, bright gradients, or distracting animations.

### Important design rules

- Do not use plain, unstyled HTML elements.
- Do not make every component look identical.
- Maintain consistent spacing and typography.
- Use clear loading, empty, error, and success states.
- Provide responsive layouts.
- Maintain accessible contrast.
- Ensure glass panels remain readable.
- Respect reduced-motion preferences.
- Do not use glassmorphism where it compromises usability.

### 4.3 Layout

Use a professional SaaS dashboard structure.

Desktop:
- Fixed or collapsible sidebar.
- Main content area.
- Top navigation.
- Workspace switcher.
- Search.
- Notification center.
- User profile menu.

Tablet:
- Collapsible sidebar.
- Responsive navigation.
- Adaptive content grids.

Mobile:
- Mobile navigation.
- Responsive task cards.
- Touch-friendly controls.
- Mobile-friendly Kanban interactions.

---

# 5. APPLICATION ARCHITECTURE

Use a modular monolith architecture initially.

Do not introduce microservices unnecessarily.

The backend should be divided into independent Django applications.

## 5.1 Suggested project structure

```text
ProjectFlow/
│
├── AGENTS.md
├── README.md
├── .gitignore
│
├── backend/
│   ├── .env
│   ├── .env.example
│   ├── requirements.txt
│   ├── manage.py
│   │
│   ├── config/
│   │   ├── settings/
│   │   │   ├── base.py
│   │   │   ├── development.py
│   │   │   └── production.py
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   │
│   ├── apps/
│   │   ├── users/
│   │   ├── organizations/
│   │   ├── invitations/
│   │   ├── projects/
│   │   ├── tasks/
│   │   ├── comments/
│   │   ├── files/
│   │   ├── notifications/
│   │   ├── activities/
│   │   ├── analytics/
│   │   └── audit_logs/
│   │
│   └── tests/
│
├── frontend/
│   ├── .env
│   ├── package.json
│   ├── index.html
│   │
│   └── src/
│       ├── app/
│       ├── assets/
│       ├── components/
│       │   ├── ui/
│       │   ├── layout/
│       │   └── shared/
│       │
│       ├── features/
│       │   ├── auth/
│       │   ├── organizations/
│       │   ├── projects/
│       │   ├── tasks/
│       │   ├── files/
│       │   ├── comments/
│       │   ├── notifications/
│       │   ├── analytics/
│       │   └── settings/
│       │
│       ├── hooks/
│       ├── lib/
│       ├── services/
│       ├── stores/
│       ├── utils/
│       ├── App.jsx
│       └── main.jsx
│
└── docs/
    ├── architecture.md
    ├── database-schema.md
    ├── api-documentation.md
    └── deployment.md
```

Adjust the structure when justified, but explain any significant architectural changes before making them.

---

# 6. MULTI-TENANT ARCHITECTURE

This is one of the most important architectural requirements.

ProjectFlow must support multiple organizations using the same application and database without exposing their data to one another.

Use a shared PostgreSQL database with organization-scoped records.

## 6.1 Organization relationships

A user may belong to multiple organizations.

An organization may contain multiple users.

An organization may contain multiple projects.

A project belongs to exactly one organization.

A task belongs to a project and therefore inherits its organization context.

Files, comments, notifications, and activities must also respect organization boundaries.

## 6.2 Organization membership roles

Implement these default roles:

- Owner
- Admin
- Project Manager
- Member
- Guest

Create a centralized permission system.

Do not hardcode role checks throughout unrelated views.

Use Django permissions, service-layer authorization, and reusable permission classes.

## 6.3 Tenant security

Every organization-scoped API must:

- Identify the authenticated user.
- Validate organization membership.
- Verify the requested resource belongs to that organization.
- Enforce the user's role and resource-level permissions.
- Prevent cross-tenant access.
- Avoid leaking information through error messages.

Never trust an organization ID supplied by the frontend without verifying membership.

Test cross-organization access explicitly.

---

# 7. FUNCTIONAL REQUIREMENTS

Implement the following features in the specified development sequence.

## MODULE 1: PROJECT FOUNDATION

Features:

- Initialize Django backend.
- Initialize React frontend.
- Configure PostgreSQL.
- Configure environment variables.
- Configure CORS.
- Configure API versioning.
- Establish frontend and backend folder structures.
- Configure Git and `.gitignore`.
- Create health-check endpoint.
- Establish code quality and testing configuration.

Acceptance criteria:

- Frontend runs successfully.
- Backend runs successfully.
- Django connects to PostgreSQL.
- React communicates with Django.
- Environment secrets are not exposed.
- Git repository contains no actual secrets.

## MODULE 2: AUTHENTICATION AND USER MANAGEMENT

Features:

- User registration.
- Login.
- Logout.
- Email verification.
- Password reset.
- JWT access tokens.
- JWT refresh tokens.
- Token rotation and appropriate revocation strategy.
- User profile.
- Profile pictures.
- Account settings.
- Change password.
- Account deletion.

Use Django's custom user model from the beginning.

Use Simple JWT.

Implement secure token storage and refresh handling. Prefer secure, HttpOnly cookies where the frontend/backend deployment architecture supports them. Document CSRF protection and cookie configuration.

Never store sensitive authentication tokens in ordinary localStorage.

Acceptance criteria:

- Users can register.
- Users can log in.
- Email verification works.
- Password resets work.
- Protected APIs reject unauthenticated requests.
- Expired access tokens are handled correctly.
- Users can update their profiles.

## MODULE 3: ORGANIZATION MANAGEMENT

Features:

- Create organization.
- Update organization.
- Organization logo.
- Organization settings.
- Workspace switcher.
- Invite members by email.
- Accept invitations.
- Reject invitations.
- Revoke invitations.
- Assign organization roles.
- Remove members.
- Transfer ownership.
- Support multiple organizations per user.

Acceptance criteria:

- A user can belong to multiple organizations.
- Organization membership is properly enforced.
- Invitations are securely validated.
- Only authorized users can manage members.

## MODULE 4: PROJECT MANAGEMENT

Features:

- Create project.
- Update project.
- Archive project.
- Restore project.
- Delete project.
- Assign project manager.
- Add project members.
- Set project deadline.
- Set project priority.
- Track project progress.
- Project activity history.
- Project overview dashboard.

Project fields should include:

- ID.
- Organization.
- Name.
- Description.
- Project key.
- Status.
- Priority.
- Start date.
- Deadline.
- Project manager.
- Created by.
- Created at.
- Updated at.
- Archived status.

Acceptance criteria:

- Projects are organization-scoped.
- Only authorized members can manage projects.
- Project progress is calculated consistently.
- Project history is maintained.

## MODULE 5: TASK MANAGEMENT

Features:

- Create task.
- Update task.
- Delete task.
- Assign tasks.
- Multiple assignees where appropriate.
- Task description.
- Task priority.
- Task status.
- Due date.
- Start date.
- Labels and categories.
- Task comments.
- Task attachments.
- Subtasks.
- Task dependencies.
- Task activity history.
- Task filtering.
- Task search.
- Task sorting.

Task statuses:

- To Do.
- In Progress.
- In Review.
- Completed.

Priorities:

- Low.
- Medium.
- High.
- Urgent.

Acceptance criteria:

- Tasks belong to valid projects.
- Task assignments are validated.
- Task statuses can be changed.
- Task dependencies cannot create invalid cycles.
- Task activity is recorded.
- Users cannot access unauthorized tasks.

## MODULE 6: KANBAN BOARD

Features:

- Kanban board.
- Status columns.
- Task cards.
- Drag-and-drop.
- Move tasks between columns.
- Reorder tasks.
- Filter by assignee.
- Filter by priority.
- Filter by labels.
- Search tasks.
- Responsive board.

Use a maintained drag-and-drop library compatible with React.

Persist task status and ordering in the backend.

Ensure drag-and-drop changes are synchronized with the database.

Acceptance criteria:

- Tasks can be moved between statuses.
- Task order is persisted.
- Unauthorized task changes are rejected.
- Board works on different screen sizes.

## MODULE 7: FILE MANAGEMENT SYSTEM

Build a dedicated file management and attachment system.

This feature is especially important.

### Supported functionality

- Upload files.
- Download files.
- Preview supported files.
- Rename files.
- Delete files.
- File metadata.
- File validation.
- Profile picture uploads.
- Organization logo uploads.
- Project attachments.
- Task attachments.
- Comment attachments.
- File permissions.
- Storage quotas.
- File activity tracking.

### Storage architecture

Use local storage during development.

Use Cloudflare R2 for production object storage.

Store actual file objects outside PostgreSQL.

Store file metadata in PostgreSQL.

### Database models

Create a `StoredFile` model containing:

- UUID.
- Organization.
- Uploaded by.
- Original filename.
- Display filename.
- Storage key.
- File size.
- MIME type.
- Extension.
- Created at.
- Updated at.
- Deletion status.

Create separate relationship models:

- TaskAttachment.
- ProjectAttachment.
- CommentAttachment.

Use appropriate relationships to existing Django models.

### File validation

Initially support:

- PNG.
- JPG.
- JPEG.
- WEBP.
- PDF.
- DOCX.
- XLSX.
- CSV.
- TXT.
- ZIP.

Use configurable file size limits.

Suggested initial limits:

- Images: 5 MB.
- Documents: 15 MB.
- General attachments: 25 MB.

Validate actual content, not only filenames and browser-provided MIME types.

Implement:

- File signature detection.
- File size validation.
- Extension validation.
- Malware scanning before production.
- Secure storage keys.
- Private buckets.
- Signed download URLs.

Never expose storage credentials to React.

### File lifecycle

Implement safe deletion.

If a file is attached to multiple resources, removing one attachment must not automatically destroy the shared file.

Use soft deletion and background cleanup where appropriate.

### API endpoints

Implement endpoints similar to:

POST `/api/v1/files/upload/`

GET `/api/v1/files/`

GET `/api/v1/files/{id}/`

GET `/api/v1/files/{id}/download/`

GET `/api/v1/files/{id}/preview/`

PATCH `/api/v1/files/{id}/`

DELETE `/api/v1/files/{id}/`

POST `/api/v1/tasks/{id}/attachments/`

GET `/api/v1/tasks/{id}/attachments/`

DELETE `/api/v1/tasks/{id}/attachments/{attachment_id}/`

Also provide project and comment attachment endpoints.

### Frontend components

Create:

- FileUpload.
- FileDropzone.
- FileList.
- FileCard.
- FilePreview.
- FileActions.
- AttachmentList.
- AttachmentUploader.
- FileDetailsModal.

Support upload progress, retry handling, file previews, loading states, and error messages.

Acceptance criteria:

- Users can upload supported files.
- Files are stored correctly.
- Metadata is saved in PostgreSQL.
- Files can be downloaded securely.
- Unauthorized file access is rejected.
- Organization boundaries are enforced.
- Shared attachments are handled correctly.

## MODULE 8: COLLABORATION

Features:

- Real-time notifications.
- Task comments.
- Project discussions.
- User mentions.
- Activity feeds.
- Team discussions.
- Email notifications.
- Comment attachments.
- Notification preferences.

Use Django Channels and Redis for WebSocket communication.

Use Celery for background email delivery and other asynchronous tasks.

Acceptance criteria:

- Users receive relevant notifications.
- Comments are associated with correct resources.
- Mentions identify the correct users.
- WebSocket access is authorized.
- Notifications respect organization boundaries.

## MODULE 9: ADMINISTRATION

Features:

- Organization analytics.
- Member management.
- Project statistics.
- Audit logs.
- Role management.
- Permission management.
- Storage usage.
- Organization settings.

Only authorized administrators should access administrative functionality.

Audit important operations, including:

- Login events.
- Member invitations.
- Role changes.
- Project creation and deletion.
- Task changes.
- File uploads and deletions.
- Organization settings changes.

## MODULE 10: ANALYTICS AND REPORTING

Features:

- Total projects.
- Active projects.
- Completed projects.
- Overdue projects.
- Total tasks.
- Completed tasks.
- Pending tasks.
- Overdue tasks.
- Team productivity.
- Task completion trends.
- Project progress.
- Member activity.

Use efficient database queries and appropriate indexes.

Do not expose information belonging to another organization.

## MODULE 11: NOTIFICATIONS

Features:

- In-app notifications.
- Real-time notifications.
- Email notifications.
- Mark as read.
- Mark all as read.
- Notification preferences.
- Notification history.

Trigger notifications for:

- Task assignments.
- Task status changes.
- Task mentions.
- New comments.
- Project invitations.
- Organization invitations.
- Upcoming deadlines.
- Overdue tasks.

## MODULE 12: ACCOUNT AND WORKSPACE SETTINGS

Features:

- Update profile.
- Change password.
- Change profile picture.
- Manage email preferences.
- Manage notification preferences.
- Workspace settings.
- Organization branding.
- Member roles.
- Security settings.
- Session management.

## MODULE 13: TESTING AND QUALITY ASSURANCE

Implement:

- Django unit tests.
- Django API tests.
- React component tests.
- Frontend integration tests.
- End-to-end tests.
- Permission tests.
- Multi-tenant isolation tests.
- File upload tests.
- Authentication tests.
- Error handling tests.

Recommended testing tools:

Backend:
- pytest.
- pytest-django.
- pytest-cov.
- Factory Boy.

Frontend:
- Vitest.
- React Testing Library.
- Playwright.

Do not proceed to production deployment with failing critical tests.

## MODULE 14: DEPLOYMENT

Prepare the application for production.

Backend:

- Production Django settings.
- PostgreSQL production database.
- Secure environment variables.
- HTTPS.
- CORS restrictions.
- CSRF configuration.
- Static file handling.
- Database migrations.
- Logging.
- Error monitoring.

Frontend:

- Production build.
- Environment configuration.
- API URL configuration.
- Error handling.
- Responsive verification.

Infrastructure:

- Redis.
- Celery workers.
- Cloudflare R2.
- Sentry.
- Domain configuration.
- HTTPS certificates.
- Database backups.

Prepare deployment documentation.

Never expose `.env` files or private credentials in the GitHub repository.

---

# 8. ENVIRONMENT VARIABLES

Use separate environment files for the frontend and backend.

## Backend `.env`

Create a backend `.env.example` with:

```dotenv
# Django
SECRET_KEY=
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DATABASE_URL=

# Frontend
FRONTEND_URL=http://localhost:5173
CORS_ALLOWED_ORIGINS=http://localhost:5173

# Email
EMAIL_HOST=
EMAIL_PORT=587
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=

# Redis
REDIS_URL=redis://127.0.0.1:6379/0

# Cloudflare R2
AWS_ACCESS_KEY_ID=
AWS_SECRET_ACCESS_KEY=
AWS_STORAGE_BUCKET_NAME=
AWS_S3_ENDPOINT_URL=
AWS_S3_REGION_NAME=auto

# Monitoring
SENTRY_DSN=
```

Add additional configuration only when its feature is implemented.

Do not generate fake credentials.

Do not commit the actual `.env`.

## Frontend `.env.example`

```dotenv
VITE_API_URL=http://localhost:8000/api/v1
VITE_WS_URL=ws://localhost:8000
```

Never put private API keys, database passwords, signing secrets, or cloud storage credentials in frontend environment variables.

---

# 9. BACKEND CODING STANDARDS

Follow these rules:

1. Use Django models for database entities.
2. Use serializers for validation and representation.
3. Use API views or viewsets for HTTP handling.
4. Use permission classes for authorization.
5. Use service modules for complex business logic.
6. Use selectors or dedicated query modules when useful.
7. Use database transactions for multi-step operations.
8. Use appropriate indexes and constraints.
9. Avoid unnecessary database queries.
10. Use pagination for large datasets.
11. Use consistent API responses.
12. Use meaningful HTTP status codes.
13. Validate every user-controlled input.
14. Never trust frontend permissions.
15. Never expose sensitive information in API responses.

Do not create extremely large views or serializers containing unrelated functionality.

Avoid unnecessary abstractions and excessive dependencies.

---

# 10. FRONTEND CODING STANDARDS

Follow these rules:

1. Use functional React components.
2. Use reusable components.
3. Separate pages from reusable UI components.
4. Separate API services from presentation.
5. Use TanStack Query for server-state management.
6. Use Zustand only for suitable shared client state.
7. Use React Hook Form for complex forms.
8. Use Zod for frontend form validation.
9. Use Axios for API communication.
10. Implement loading, error, empty and success states.
11. Implement proper authentication guards.
12. Maintain consistent UI design.
13. Ensure mobile responsiveness.
14. Use accessible HTML and ARIA attributes.
15. Avoid unnecessary component re-renders.

Do not put all application logic inside `App.jsx`.

Keep components focused and maintainable.

---

# 11. API DESIGN STANDARDS

Use API versioning:

`/api/v1/`

Use consistent resource naming.

Examples:

```text
/api/v1/auth/register/
/api/v1/auth/login/
/api/v1/auth/logout/

/api/v1/users/me/

/api/v1/organizations/
/api/v1/organizations/{id}/members/

/api/v1/projects/
/api/v1/projects/{id}/

/api/v1/tasks/
/api/v1/tasks/{id}/

/api/v1/files/
/api/v1/files/upload/

/api/v1/notifications/
/api/v1/analytics/
```

Use consistent pagination, filtering, sorting, and error response formats.

Generate and maintain API documentation using an appropriate OpenAPI integration such as drf-spectacular.

---

# 12. DATABASE DESIGN RULES

Before implementing each module:

1. Identify the entities.
2. Define their relationships.
3. Identify ownership.
4. Identify tenant boundaries.
5. Define required and optional fields.
6. Define constraints.
7. Define indexes.
8. Define deletion behavior.
9. Explain the schema before implementation.

Use UUIDs where appropriate.

Use `created_at` and `updated_at` fields for relevant records.

Use appropriate `PROTECT`, `CASCADE`, and `SET_NULL` behavior.

Avoid duplicating data unnecessarily.

Do not make schema changes that silently break existing modules.

For every schema change:

- Explain the change.
- Generate migrations.
- Review migration operations.
- Apply migrations.
- Run relevant tests.

---

# 13. SECURITY REQUIREMENTS

Security must be considered throughout development, not added only at the end.

Implement:

- Secure authentication.
- Authorization.
- Multi-tenant isolation.
- CSRF protection.
- CORS restrictions.
- Input validation.
- SQL injection protection.
- XSS protection.
- Secure cookies.
- Rate limiting.
- Password security.
- Secure file uploads.
- Private cloud storage.
- Signed download URLs.
- Audit logs.
- Sensitive data protection.

Never:

- Commit secrets.
- Expose private storage credentials.
- Trust user-provided organization IDs.
- Allow unauthorized file downloads.
- Expose another organization's records.
- Disable authentication to simplify development.
- Return sensitive exception details to clients.

Use HTTPS in production.

---

# 14. ERROR HANDLING

Implement consistent error handling.

Frontend:

- Display understandable error messages.
- Handle expired authentication.
- Handle network errors.
- Handle failed uploads.
- Handle empty results.
- Prevent duplicate submissions where appropriate.

Backend:

- Validate requests.
- Return correct status codes.
- Log unexpected exceptions.
- Avoid leaking sensitive information.
- Handle missing records.
- Handle permission failures.
- Handle database transaction failures.

Do not silently ignore errors.

---

# 15. PERFORMANCE REQUIREMENTS

Consider performance from the beginning.

Backend:

- Use `select_related`.
- Use `prefetch_related`.
- Add database indexes.
- Use pagination.
- Use caching where appropriate.
- Avoid N+1 queries.
- Process expensive tasks asynchronously.

Frontend:

- Use lazy loading where appropriate.
- Avoid unnecessary API requests.
- Optimize images.
- Use reusable query caching.
- Avoid unnecessary re-renders.
- Implement loading skeletons.

File management:

- Do not load entire files into memory unnecessarily.
- Use signed URLs for large downloads.
- Consider multipart uploads for large files.
- Enforce organization storage limits.
- Clean up orphaned storage objects.

---

# 16. GIT AND VERSION CONTROL

Use Git throughout development.

Create meaningful commits after approved implementation milestones.

Suggested commit naming:

```text
feat: initialize project foundation
feat: implement user authentication
feat: add organization management
feat: implement project management
feat: implement task management
feat: add kanban board
feat: implement file management
feat: add real-time notifications
fix: resolve organization permission issue
test: add file upload tests
refactor: improve project service architecture
```

Do not overwrite existing work.

Do not delete files or restructure major directories without explaining the reason.

Do not commit without my approval if I have not explicitly authorized automatic commits.

---

# 17. DEVELOPMENT PHASES AND APPROVAL GATES

The entire application must be implemented in the following sequence.

Each numbered feature is an independent approval gate.

| Gate | Feature |
|---|---|
| 1 | Project initialization and configuration |
| 2 | Database and Django architecture |
| 3 | Custom user model |
| 4 | User registration and login |
| 5 | JWT refresh and logout |
| 6 | Email verification |
| 7 | Password reset |
| 8 | User profiles and account settings |
| 9 | Organization creation |
| 10 | Organization membership and roles |
| 11 | Organization invitations |
| 12 | Organization settings |
| 13 | Project management |
| 14 | Project membership |
| 15 | Task management |
| 16 | Task assignments and priorities |
| 17 | Task subtasks and dependencies |
| 18 | Kanban board |
| 19 | File management database models |
| 20 | Local file storage and validation |
| 21 | File upload API |
| 22 | File listing and metadata |
| 23 | File download and preview |
| 24 | File rename and deletion |
| 25 | Project and task attachments |
| 26 | Comment attachments |
| 27 | Cloudflare R2 integration |
| 28 | Comments and mentions |
| 29 | Activity feeds |
| 30 | Real-time notifications |
| 31 | Email notifications |
| 32 | Administration |
| 33 | Audit logs |
| 34 | Analytics and reporting |
| 35 | Testing and security review |
| 36 | Production deployment |

You may split a gate into smaller tasks when needed, but each independently approved feature must still follow the approval protocol.

Do not combine several major gates into one implementation without my permission.

---

# 18. REQUIRED DOCUMENTATION

Maintain the following documentation throughout the project:

## README.md

Include:

- Project description.
- Technology stack.
- Features.
- Installation instructions.
- Environment setup.
- Running the frontend.
- Running the backend.
- Testing instructions.
- Deployment overview.

## docs/architecture.md

Explain:

- Application architecture.
- Frontend structure.
- Backend structure.
- Service responsibilities.
- Authentication flow.
- Multi-tenant architecture.
- File storage architecture.

## docs/database-schema.md

Document:

- Database models.
- Fields.
- Relationships.
- Constraints.
- Indexes.
- Tenant ownership.

## docs/api-documentation.md

Document:

- API endpoints.
- HTTP methods.
- Request parameters.
- Request bodies.
- Responses.
- Authentication requirements.
- Permission requirements.

## docs/deployment.md

Document:

- Production setup.
- Environment variables.
- Database configuration.
- Redis.
- Cloud storage.
- Background workers.
- Deployment procedures.

Update documentation when the relevant feature is approved.

---

# 19. HOW TO BEGIN

When you first receive this document, DO NOT start implementing all features.

Your first responsibility is to inspect the existing repository.

Determine:

1. Whether the backend already exists.
2. Whether the frontend already exists.
3. Whether Django is installed.
4. Whether React is installed.
5. Whether PostgreSQL is configured.
6. Whether the environment files exist.
7. Whether any existing code should be preserved.
8. Whether the existing project structure follows the proposed architecture.

Do not delete or replace existing work.

Present your repository inspection findings.

Then propose the first implementation gate:

**Gate 1: Project initialization and configuration.**

Explain:

- What needs to be created.
- Which packages are needed.
- Which directories are needed.
- Which configuration files are needed.
- How the frontend and backend will communicate.
- How the first implementation will be tested.

Wait for my approval before implementing Gate 1.

---

# 20. FINAL NON-NEGOTIABLE INSTRUCTIONS

1. Work on one approved feature at a time.
2. Wait for my approval after every feature.
3. Never implement future features without permission.
4. Explain code in detail because I want to understand the implementation.
5. Do not assume I understand unfamiliar technical decisions.
6. Do not skip database design.
7. Do not skip security.
8. Do not skip testing.
9. Do not introduce unnecessary dependencies.
10. Do not change the approved technology stack without permission.
11. Preserve existing working code.
12. Follow the official ProjectFlow color palette.
13. Maintain the frosted glass visual identity.
14. Build responsive interfaces.
15. Write maintainable, reusable code.
16. Keep documentation updated.
17. Report errors honestly.
18. Never claim that an untested feature works.
19. Never expose credentials or secrets.
20. Do not move to the next feature until I approve it.

## DEFINITION OF DONE

A feature is complete only when:

- Its requirements are implemented.
- Its backend works where applicable.
- Its frontend works where applicable.
- Its database relationships are correct.
- Its permissions are enforced.
- Its validation works.
- Relevant tests have been executed.
- No known critical errors remain.
- Documentation has been updated.
- Manual testing instructions have been provided.
- The implementation has been presented to the user.

**After satisfying these conditions, STOP. Wait for explicit user approval before continuing.**

---

# PROJECTFLOW DEVELOPMENT PRINCIPLE

Build ProjectFlow like a professional SaaS product, not a tutorial application.

Prioritize architecture, security, usability, maintainability, and scalability.

The goal is to produce a complete, production-oriented, portfolio-worthy full-stack project that demonstrates advanced Django, React, PostgreSQL, API development, authentication, multi-tenant architecture, real-time communication, and cloud storage engineering.

**Most importantly: I am the product owner. You are the development agent. I approve every feature before you move to the next one.**