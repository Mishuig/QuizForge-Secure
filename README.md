# QuizForge Security Mod

Secure authentication module for QuizForge with:

- **Master password** — recovery access
- **Recovery codes** — 8 one-time codes
- **SQLite storage** — passwords not in config.json
- **PBKDF2-SHA256** — 200k iterations

## Flow

```
First run:
  1. Create master password (8+ chars)
  2. Create admin password (6+ chars)
  3. Save recovery codes (shown once)

Login:
  - Enter admin password
  - Or use recovery code / master password to reset
```

## Usage

```python
from pathlib import Path
from core.secure_auth import SecureAuth

auth = SecureAuth(Path("quizforge.db"))

if not auth.is_initialized():
    codes = auth.initialize("admin_password", "master_password")
    print("Recovery codes:", codes)

if auth.verify_password("admin_password"):
    print("Access granted")
```

## Files

| File | Description |
|------|-------------|
| `core/secure_auth.py` | Auth logic |
| `admin/setup_wizard.py` | First-run UI |

## Security

- Passwords hashed with PBKDF2-SHA256 (200k iterations)
- Recovery codes hashed with SHA256
- All stored in SQLite, not config.json
- Constant-time comparison (hmac.compare_digest)
