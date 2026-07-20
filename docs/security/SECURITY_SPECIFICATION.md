# Security Specification

- Deny by default. Every API operation declares authentication, permission, and record-scope policy.
- First-party web authentication uses secure, HttpOnly, SameSite cookies and Django CSRF protection; rotate sessions on authentication and privilege changes.
- Passwords use Django's supported strong hasher policy. Rate-limit sign-in/reset and lock or slow suspicious attempts without enabling account enumeration.
- Enforce least privilege through configurable groups/permissions and server-side object scope. Sensitive exports/downloads require explicit permission and audit.
- Validate type, length, range, state, file type/size, and business invariants. Treat filenames and uploaded content as untrusted; malware/storage policy must be approved before production uploads.
- Use TLS, security headers, trusted-host/origin restrictions, secret injection, dependency scanning, and separate production configuration.
- Append-only audit records capture actor, action, entity, timestamp, correlation/request ID, outcome, and sanitized change metadata. Do not log passwords, tokens, session IDs, or unnecessary personal/document content.
- Backups are encrypted and restoration tested. Retention and legal disposition are configurable after policy approval.
- Security acceptance includes authorization bypass, CSRF, session fixation, injection, upload, IDOR, mass-assignment, throttling, and sensitive-data exposure tests.

