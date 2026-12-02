"""
QuizForge Security Mod — Main entry point.
Integrates wizard, login, and recovery flows.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox

# Add parent to path for imports
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.auth_flow import AuthFlow
from admin.wizard.setup_wizard import SetupWizard
from admin.wizard.login_dialog import LoginDialog
from admin.wizard.recovery_dialog import RecoveryDialog

logger = logging.getLogger(__name__)

# Default database path
DB_PATH = Path(__file__).resolve().parent.parent / "quizforge_secure.db"


def main(theme: str = "light") -> int:
    """
    Main entry point.
    
    Flow:
    1. If not initialized → Setup Wizard
    2. If initialized → Login Dialog
    3. Recovery available from login
    """
    app = QApplication(sys.argv)
    app.setApplicationName("QuizForge Secure")

    auth = AuthFlow(DB_PATH)

    if not auth.is_initialized():
        # First run — setup wizard
        wizard = SetupWizard(DB_PATH, theme=theme)
        if wizard.exec() != QDialog.DialogCode.Accepted:
            return 0
        QMessageBox.information(
            None, "Готово",
            "Налаштування завершено!\nЗбережіть коди відновлення."
        )

    # Login
    login = LoginDialog(DB_PATH, theme=theme)
    if login.exec() != QDialog.DialogCode.Accepted:
        return 0

    # Success — show role-based message
    role = login.role or "unknown"
    email = login.email or ""

    if role == "admin":
        QMessageBox.information(
            None, "Адмінка",
            f"Вітаємо, адміністраторе!\nEmail: {email}\n\n"
            "Тут буде адмін-панель."
        )
    elif role == "user":
        QMessageBox.information(
            None, "Тест",
            f"Вітаємо!\nEmail: {email}\n\n"
            "Тут буде проходження тесту."
        )
    else:
        QMessageBox.warning(None, "Помилка", "Невідома роль")
        return 1

    return 0


def recovery(theme: str = "light") -> int:
    """Launch recovery dialog directly."""
    app = QApplication(sys.argv)
    auth = AuthFlow(DB_PATH)

    if not auth.is_initialized():
        QMessageBox.warning(None, "Помилка", "Система не ініціалізована")
        return 1

    dlg = RecoveryDialog(DB_PATH, theme=theme)
    dlg.exec()
    return 0


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="QuizForge Security Mod")
    parser.add_argument("--theme", choices=["light", "dark"], default="light")
    parser.add_argument("--recovery", action="store_true", help="Launch recovery dialog")
    args = parser.parse_args()

    if args.recovery:
        sys.exit(recovery(args.theme))
    else:
        sys.exit(main(args.theme))
