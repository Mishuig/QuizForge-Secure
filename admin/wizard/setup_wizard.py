"""
First-run setup wizard.
Styled to match QuizForge theme (dark/light).
"""

from __future__ import annotations

import logging
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QTextEdit, QSpinBox, QWidget,
)

logger = logging.getLogger(__name__)

# Theme-aware styles
STYLES = {
    "dark": {
        "bg": "#0B0F17",
        "surface": "#131A26",
        "input": "#0F1520",
        "text": "#E6EDF7",
        "muted": "#9AA8BD",
        "accent": "#3B82F6",
        "border": "#1E293B",
    },
    "light": {
        "bg": "#F4F6FA",
        "surface": "#FFFFFF",
        "input": "#FFFFFF",
        "text": "#0F172A",
        "muted": "#64748B",
        "accent": "#3B82F6",
        "border": "#E2E8F0",
    },
}


class SetupWizard(QDialog):
    """
    First-run wizard:
    1. Master password
    2. Admin + SMTP
    3. Test email + recovery codes
    """

    def __init__(self, db_path: Path, theme: str = "light", parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.theme = theme
        self.colors = STYLES.get(theme, STYLES["light"])
        self.recovery_codes: list[str] = []
        self._step = 0
        self._data = {}

        self.setWindowTitle("QuizForge — Початкове налаштування")
        self.setMinimumWidth(450)
        self.setMinimumHeight(400)
        self._apply_style()
        self._build_ui()

    def _apply_style(self):
        c = self.colors
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {c['bg']};
                color: {c['text']};
            }}
            QLabel {{
                color: {c['text']};
                background: transparent;
            }}
            QLabel#title {{
                font-size: 18px;
                font-weight: bold;
                color: {c['text']};
            }}
            QLabel#desc {{
                color: {c['muted']};
                font-size: 13px;
            }}
            QLineEdit, QSpinBox {{
                background-color: {c['input']};
                color: {c['text']};
                border: 1px solid {c['border']};
                border-radius: 8px;
                padding: 10px 12px;
                font-size: 14px;
            }}
            QLineEdit:focus, QSpinBox:focus {{
                border-color: {c['accent']};
            }}
            QPushButton {{
                background-color: {c['surface']};
                color: {c['text']};
                border: 1px solid {c['border']};
                border-radius: 8px;
                padding: 10px 20px;
                font-weight: 500;
            }}
            QPushButton:hover {{
                background-color: {c['border']};
            }}
            QPushButton#primary {{
                background-color: {c['accent']};
                color: #FFFFFF;
                border: none;
            }}
            QPushButton#primary:hover {{
                background-color: #2563EB;
            }}
            QTextEdit {{
                background-color: {c['input']};
                color: {c['text']};
                border: 1px solid {c['border']};
                border-radius: 8px;
                padding: 12px;
                font-family: monospace;
                font-size: 14px;
            }}
        """)

    def _build_ui(self):
        self.layout = QVBoxLayout(self)
        self.layout.setSpacing(16)
        self.layout.setContentsMargins(24, 24, 24, 24)

        self.title = QLabel("Майстер-пароль")
        self.title.setObjectName("title")
        self.layout.addWidget(self.title)

        self.desc = QLabel("Майстер-пароль використовується для відновлення доступу.")
        self.desc.setObjectName("desc")
        self.desc.setWordWrap(True)
        self.layout.addWidget(self.desc)

        self.layout.addSpacing(8)

        # Step 1 fields
        self.input1 = QLineEdit()
        self.input1.setPlaceholderText("Майстер-пароль (мін. 8 символів)")
        self.input1.setEchoMode(QLineEdit.EchoMode.Password)
        self.layout.addWidget(self.input1)

        self.input2 = QLineEdit()
        self.input2.setPlaceholderText("Підтвердіть майстер-пароль")
        self.input2.setEchoMode(QLineEdit.EchoMode.Password)
        self.layout.addWidget(self.input2)

        # Step 2 fields (hidden initially)
        self.admin_email = QLineEdit()
        self.admin_email.setPlaceholderText("Email адміністратора")
        self.admin_email.hide()
        self.layout.addWidget(self.admin_email)

        self.admin_pwd = QLineEdit()
        self.admin_pwd.setPlaceholderText("Пароль адміністратора")
        self.admin_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        self.admin_pwd.hide()
        self.layout.addWidget(self.admin_pwd)

        self.admin_pwd2 = QLineEdit()
        self.admin_pwd2.setPlaceholderText("Підтвердіть пароль")
        self.admin_pwd2.setEchoMode(QLineEdit.EchoMode.Password)
        self.admin_pwd2.hide()
        self.layout.addWidget(self.admin_pwd2)

        self.smtp_host = QLineEdit()
        self.smtp_host.setPlaceholderText("SMTP сервер (smtp.gmail.com)")
        self.smtp_host.hide()
        self.layout.addWidget(self.smtp_host)

        smtp_row = QHBoxLayout()
        self.smtp_port = QSpinBox()
        self.smtp_port.setRange(1, 65535)
        self.smtp_port.setValue(587)
        self.smtp_port.hide()
        smtp_row.addWidget(self.smtp_port)

        self.smtp_pwd = QLineEdit()
        self.smtp_pwd.setPlaceholderText("SMTP пароль")
        self.smtp_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        self.smtp_pwd.hide()
        smtp_row.addWidget(self.smtp_pwd, 1)
        self.layout.addLayout(smtp_row)

        # Step 3: codes
        self.codes_view = QTextEdit()
        self.codes_view.setReadOnly(True)
        self.codes_view.hide()
        self.layout.addWidget(self.codes_view)

        self.layout.addStretch()

        # Buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn = QPushButton("Далі")
        self.btn.setObjectName("primary")
        self.btn.clicked.connect(self._next)
        btn_row.addWidget(self.btn)
        self.layout.addLayout(btn_row)

    def _next(self):
        if self._step == 0:
            self._validate_master()
        elif self._step == 1:
            self._validate_admin()
        else:
            self.accept()

    def _validate_master(self):
        p1, p2 = self.input1.text(), self.input2.text()
        if len(p1) < 8:
            QMessageBox.warning(self, "Помилка", "Мінімум 8 символів")
            return
        if p1 != p2:
            QMessageBox.warning(self, "Помилка", "Паролі не співпадають")
            return
        self._data["master"] = p1
        self._show_step2()

    def _show_step2(self):
        self._step = 1
        self.title.setText("Адміністратор та розсилка")
        self.desc.setText("Налаштуйте адміна та SMTP для відправки листів.")
        self.input1.hide()
        self.input2.hide()
        self.admin_email.show()
        self.admin_pwd.show()
        self.admin_pwd2.show()
        self.smtp_host.show()
        self.smtp_port.show()
        self.smtp_pwd.show()

    def _validate_admin(self):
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
        self._initialize()

    def _initialize(self):
        from core.auth_flow import AuthFlow
        try:
            auth = AuthFlow(self.db_path)
            self.recovery_codes = auth.initialize(
                master_password=self._data["master"],
                admin_email=self._data["email"],
                admin_password=self._data["password"],
                smtp_host=self._data["smtp_host"],
                smtp_port=self._data["smtp_port"],
                smtp_password=self._data["smtp_pwd"],
            )
            # Send test email
            try:
                auth.send_test_email(self._data["master"])
                self._email_sent = True
            except Exception as e:
                self._email_sent = False
                self._email_error = str(e)
            self._show_step3()
        except Exception as e:
            QMessageBox.critical(self, "Помилка", str(e))

    def _show_step3(self):
        self._step = 2
        self.title.setText("Коди відновлення")
        if getattr(self, "_email_sent", False):
            self.desc.setText("✅ Тестовий лист надіслано! Збережіть коди відновлення.")
        else:
            err = getattr(self, "_email_error", "невідома помилка")
            self.desc.setText(f"⚠️ Лист не надіслано: {err}\nЗбережіть коди відновлення.")
        self.admin_email.hide()
        self.admin_pwd.hide()
        self.admin_pwd2.hide()
        self.smtp_host.hide()
        self.smtp_port.hide()
        self.smtp_pwd.hide()
        self.codes_view.setText("\n".join(self.recovery_codes))
        self.codes_view.show()
        self.btn.setText("Завершити")
