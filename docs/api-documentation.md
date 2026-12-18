# ProjectFlow API Documentation

## Authentication

All authentication endpoints are public and use JSON request/response bodies.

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
    "last_name": ""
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
    "last_name": ""
  }
}
```

Invalid credentials return `401 Unauthorized`.

## Health check

`GET /api/v1/health/`

Success response: `200 OK`

```json
{
  "status": "ok",
  "service": "projectflow"
}
```
