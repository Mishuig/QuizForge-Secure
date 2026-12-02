# Changelog

## v0.3.0 (2026-12-02)

### Features
- Normalized schema v2 (3NF compliant)
- Migration from v1 to v2
- Async database layer (aiosqlite)
- Database indexes for query optimization
- Audit log table

### Improvements
- Test coverage increased to 89%
- pytest-asyncio integration
- 52 tests passing

### Schema v2
- Separated auth_config from settings
- Users table with roles (master_admin, admin, user)
- OTP with user_id foreign key
- Audit log for tracking changes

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
