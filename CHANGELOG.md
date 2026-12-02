# Changelog

## v0.2.0 (2026-12-02)

### Features
- Master password with recovery codes
- Role-based access (admin/user)
- OTP for users with rate limiting (5/hour)
- SMTP with Fernet encryption
- Test email on initialization
- Async support for future web deployment
- Adapter for QuizForge integration
- Setup wizard with dark/light themes
- Recovery dialog

### Security
- PBKDF2-SHA256 (200k iterations) for passwords
- Fernet encryption for SMTP password
- Rate limiting on OTP
- Login attempt logging
- Explicit timeout handling

### Tests
- 22 tests passing
