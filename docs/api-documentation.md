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

## Health check

`GET /api/v1/health/`

Success response: `200 OK`

```json
{
  "status": "ok",
  "service": "projectflow"
}
```
