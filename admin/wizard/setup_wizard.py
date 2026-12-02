"""
First-run setup wizard with email verification.
Flow:
1. Master password
2. Admin + SMTP settings
3. Email verification (code sent to email)
4. Success → enter admin panel
"""

from __future__ import annotations

import logging
import secrets
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QSpinBox, QStackedWidget, QWidget,
)

logger = logging.getLogger(__name__)

STYLES = {
    "dark": {
        "bg": "#0B0F17", "surface": "#131A26", "input": "#0F1520",
        "text": "#E6EDF7", "muted": "#9AA8BD", "accent": "#3B82F6", "border": "#1E293B",
    },
    "light": {
        "bg": "#F4F6FA", "surface": "#FFFFFF", "input": "#FFFFFF",
        "text": "#0F172A", "muted": "#64748B", "accent": "#3B82F6", "border": "#E2E8F0",
    },
}


class SetupWizard(QDialog):
    """
    Setup wizard with email verification.
    
    Steps:
    0. Master password
    1. Admin + SMTP settings
    2. Email verification code
    """

    def __init__(self, db_path: Path, theme: str = "light", parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.theme = theme
        self.colors = STYLES.get(theme, STYLES["light"])
        self._data = {}
        self._verification_code = ""
        self.success = False

        self.setWindowTitle("QuizForge — Початкове налаштування")
        self.setMinimumWidth(480)
        self.setMinimumHeight(450)
        self._apply_style()
        self._build_ui()

    def _apply_style(self):
        c = self.colors
        self.setStyleSheet(f"""
            QDialog {{ background-color: {c['bg']}; color: {c['text']}; }}
            QLabel {{ color: {c['text']}; background: transparent; }}
            QLabel#title {{ font-size: 18px; font-weight: bold; }}
            QLabel#desc {{ color: {c['muted']}; font-size: 13px; }}
            QLineEdit, QSpinBox {{
                background-color: {c['input']}; color: {c['text']};
                border: 1px solid {c['border']}; border-radius: 8px;
                padding: 10px 12px; font-size: 14px;
            }}
            QLineEdit:focus {{ border-color: {c['accent']}; }}
            QPushButton {{
                background-color: {c['surface']}; color: {c['text']};
                border: 1px solid {c['border']}; border-radius: 8px;
                padding: 10px 16px;
            }}
            QPushButton:hover {{ background-color: {c['border']}; }}
            QPushButton#primary {{
                background-color: {c['accent']}; color: #FFFFFF; border: none;
            }}
            QPushButton#danger {{
                background-color: #DC2626; color: #FFFFFF; border: none;
            }}
            QPushButton#link {{
                background: transparent; border: none; color: {c['accent']};
            }}
        """)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(24, 24, 24, 24)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        self._build_step0_master()
        self._build_step1_admin()
        self._build_step2_verify()

    def _build_step0_master(self):
        """Step 0: Master password."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        title = QLabel("Майстер-пароль")
        title.setObjectName("title")
        layout.addWidget(title)

        desc = QLabel("Майстер-пароль використовується для відновлення доступу та скидання налаштувань.")
        desc.setObjectName("desc")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        self.master_pwd = QLineEdit()
        self.master_pwd.setPlaceholderText("Майстер-пароль (мін. 8 символів)")
        self.master_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.master_pwd)

        self.master_pwd2 = QLineEdit()
        self.master_pwd2.setPlaceholderText("Підтвердіть майстер-пароль")
        self.master_pwd2.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.master_pwd2)

        layout.addStretch()

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn = QPushButton("Далі")
        btn.setObjectName("primary")
        btn.clicked.connect(self._validate_master)
        btn_row.addWidget(btn)
        layout.addLayout(btn_row)

        self.stack.addWidget(page)

    def _build_step1_admin(self):
        """Step 1: Admin + SMTP settings."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(10)

        title = QLabel("Адміністратор та розсилка")
        title.setObjectName("title")
        layout.addWidget(title)

        desc = QLabel("Налаштуйте адміна та SMTP. На пошту буде надіслано код підтвердження.")
        desc.setObjectName("desc")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        self.admin_email = QLineEdit()
        self.admin_email.setPlaceholderText("Email адміністратора")
        layout.addWidget(self.admin_email)

        self.admin_pwd = QLineEdit()
        self.admin_pwd.setPlaceholderText("Пароль адміністратора")
        self.admin_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.admin_pwd)

        self.admin_pwd2 = QLineEdit()
        self.admin_pwd2.setPlaceholderText("Підтвердіть пароль")
        self.admin_pwd2.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.admin_pwd2)

        self.smtp_host = QLineEdit()
        self.smtp_host.setPlaceholderText("SMTP сервер (smtp.gmail.com)")
        layout.addWidget(self.smtp_host)

        smtp_row = QHBoxLayout()
        self.smtp_port = QSpinBox()
        self.smtp_port.setRange(1, 65535)
        self.smtp_port.setValue(587)
        smtp_row.addWidget(self.smtp_port)
        self.smtp_pwd = QLineEdit()
        self.smtp_pwd.setPlaceholderText("SMTP пароль")
        self.smtp_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        smtp_row.addWidget(self.smtp_pwd, 1)
        layout.addLayout(smtp_row)

        layout.addStretch()

        btn_row = QHBoxLayout()
        btn_back = QPushButton("← Назад")
        btn_back.clicked.connect(lambda: self.stack.setCurrentIndex(0))
        btn_row.addWidget(btn_back)
        btn_row.addStretch()
        btn_next = QPushButton("Надіслати код")
        btn_next.setObjectName("primary")
        btn_next.clicked.connect(self._send_verification)
        btn_row.addWidget(btn_next)
        layout.addLayout(btn_row)

        self.stack.addWidget(page)

    def _build_step2_verify(self):
        """Step 2: Email verification."""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        title = QLabel("Підтвердження email")
        title.setObjectName("title")
        layout.addWidget(title)

        self.verify_desc = QLabel("Код надіслано на вашу пошту.")
        self.verify_desc.setObjectName("desc")
        self.verify_desc.setWordWrap(True)
        layout.addWidget(self.verify_desc)

        self.verify_code = QLineEdit()
        self.verify_code.setPlaceholderText("6-значний код")
        self.verify_code.setMaxLength(6)
        layout.addWidget(self.verify_code)

        layout.addStretch()

        btn_row = QHBoxLayout()
        btn_back = QPushButton("← Змінити налаштування")
        btn_back.clicked.connect(lambda: self.stack.setCurrentIndex(1))
        btn_row.addWidget(btn_back)
        btn_row.addStretch()
        btn_verify = QPushButton("Підтвердити")
        btn_verify.setObjectName("primary")
        btn_verify.clicked.connect(self._verify_code)
        btn_row.addWidget(btn_verify)
        layout.addLayout(btn_row)

        # Reset button
        btn_reset = QPushButton("Почати спочатку")
        btn_reset.setObjectName("link")
        btn_reset.clicked.connect(self._reset_wizard)
        layout.addWidget(btn_reset)

        self.stack.addWidget(page)

    def _validate_master(self):
        p1, p2 = self.master_pwd.text(), self.master_pwd2.text()
        if len(p1) < 8:
            QMessageBox.warning(self, "Помилка", "Мінімум 8 символів")
            return
        if p1 != p2:
            QMessageBox.warning(self, "Помилка", "Паролі не співпадають")
            return
        self._data["master"] = p1
        self.stack.setCurrentIndex(1)

    def _send_verification(self):
        email = self.admin_email.text().strip()
        p1, p2 = self.admin_pwd.text(), self.admin_pwd2.text()
        smtp_host = self.smtp_host.text().strip()
        smtp_pwd = self.smtp_pwd.text()

        if "@" not in email:
            QMessageBox.warning(self, "Помилка", "Введіть коректний email")
            return
        if len(p1) < 6:
            QMessageBox.warning(self, "Помилка", "Пароль мінімум 6 символів")
            return
        if p1 != p2:
            QMessageBox.warning(self, "Помилка", "Паролі не співпадають")
            return
        if not smtp_host:
            QMessageBox.warning(self, "Помилка", "Введіть SMTP сервер")
            return
        if not smtp_pwd:
            QMessageBox.warning(self, "Помилка", "Введіть SMTP пароль")
            return

        self._data.update({
            "email": email,
            "password": p1,
            "smtp_host": smtp_host,
            "smtp_port": self.smtp_port.value(),
            "smtp_pwd": smtp_pwd,
        })

        # Generate and send verification code
        self._verification_code = f"{secrets.randbelow(1000000):06d}"
        
        try:
            from core.mailer import send_email
            send_email(
                smtp_host=smtp_host,
                smtp_port=self.smtp_port.value(),
                smtp_user=email,
                smtp_password=smtp_pwd,
                to_address=email,
                subject="[QuizForge] Код підтвердження",
                body=f"Ваш код підтвердження: {self._verification_code}\n\nВведіть його в додатку для завершення налаштування.",
            )
            self.verify_desc.setText(f"✅ Код надіслано на {email}")
            self.stack.setCurrentIndex(2)
        except Exception as e:
            QMessageBox.critical(self, "Помилка відправки", f"Не вдалося надіслати код:\n{e}\n\nПеревірте налаштування SMTP.")

    def _verify_code(self):
        entered = self.verify_code.text().strip()
        if entered != self._verification_code:
            QMessageBox.warning(self, "Помилка", "Невірний код. Спробуйте ще раз або змініть налаштування.")
            return

        # Code correct — save and finish
        try:
            from core.auth_flow import AuthFlow
            auth = AuthFlow(self.db_path)
            auth.initialize(
                master_password=self._data["master"],
                admin_email=self._data["email"],
                admin_password=self._data["password"],
                smtp_host=self._data["smtp_host"],
                smtp_port=self._data["smtp_port"],
                smtp_password=self._data["smtp_pwd"],
            )
            self.success = True
            QMessageBox.information(self, "Успіх", "Налаштування збережено! Вхід в адмінку.")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Помилка", f"Не вдалося зберегти:\n{e}")

    def _reset_wizard(self):
        """Reset to beginning."""
        self._data = {}
        self._verification_code = ""
        self.master_pwd.clear()
        self.master_pwd2.clear()
        self.admin_email.clear()
        self.admin_pwd.clear()
        self.admin_pwd2.clear()
        self.smtp_host.clear()
        self.smtp_pwd.clear()
        self.verify_code.clear()
        self.stack.setCurrentIndex(0)
