# Інтеграція з QuizForge

## Швидкий старт

```python
from pathlib import Path
from core.adapter import QuizForgeAdapter

adapter = QuizForgeAdapter(Path("quizforge.db"))

if adapter.is_secure_mode():
    # Нова система
    if adapter.verify_password(password):
        print("OK")
else:
    # Стара система (config.json)
    from core.admin_auth import verify_password
    if verify_password(password, config):
        print("OK")
```

## Міграція

### Крок 1: Додати залежність

```bash
pip install -e /path/to/QuizForge-Secure
```

### Крок 2: Оновити admin/main.py

```python
# Було
from core.admin_auth import is_password_set, verify_password

# Стало
from core.adapter import QuizForgeAdapter

adapter = QuizForgeAdapter(db_path)

if not adapter.is_secure_mode():
    # Показати wizard для міграції
    from admin.wizard.setup_wizard import SetupWizard
    wizard = SetupWizard(db_path)
    wizard.exec()
else:
    # Звичайний вхід
    if adapter.verify_password(password):
        ...
```

### Крок 3: Видалити з config.json

```json
{
  "admin_password_hash": "..."  // Видалити після міграції
}
```

## API

| Метод | Опис |
|-------|------|
| `is_secure_mode()` | Чи ініціалізовано |
| `verify_password(pwd)` | Перевірка пароля |
| `lookup_role(email)` | Визначення ролі |
| `get_admin_email()` | Email адміна |
| `export_config()` | Експорт налаштувань |

## Майбутні покращення

- [ ] JWT токени для веб
- [ ] Native async DB (asyncpg)
- [ ] OAuth2 провайдери
- [ ] 2FA (TOTP)
