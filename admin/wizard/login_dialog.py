"""
Login dialog with email lookup and role-based flow.
"""

from __future__ import annotations

import logging
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QStackedWidget, QWidget,
)

from admin.wizard.setup_wizard import STYLES

logger = logging.getLogger(__name__)


class LoginDialog(QDialog):
    """
    Login flow:
    1. Enter email
    2. If admin → password
    3. If user → OTP
    """

    def __init__(self, db_path: Path, theme: str = "light", parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.theme = theme
        self.colors = STYLES.get(theme, STYLES["light"])
        self.role: str | None = None
        self.email: str = ""

        self.setWindowTitle("QuizForge — Вхід")
        self.setMinimumWidth(400)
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
            }}
            QLabel#desc {{
                color: {c['muted']};
            }}
            QLineEdit {{
                background-color: {c['input']};
                color: {c['text']};
                border: 1px solid {c['border']};
                border-radius: 8px;
                padding: 10px 12px;
                font-size: 14px;
            }}
            QLineEdit:focus {{
                border-color: {c['accent']};
            }}
            QPushButton {{
                background-color: {c['surface']};
                color: {c['text']};
                border: 1px solid {c['border']};
                border-radius: 8px;
                padding: 10px 20px;
            }}
            QPushButton#primary {{
                background-color: {c['accent']};
                color: #FFFFFF;
                border: none;
            }}
            QPushButton#link {{
                background: transparent;
                border: none;
                color: {c['accent']};
            }}
        """)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        # Page 1: Email
        page1 = QWidget()
        p1_layout = QVBoxLayout(page1)
        p1_layout.setSpacing(12)

        title = QLabel("Вхід")
        title.setObjectName("title")
        p1_layout.addWidget(title)

        desc = QLabel("Введіть email для входу")
        desc.setObjectName("desc")
        p1_layout.addWidget(desc)

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("Email")
        p1_layout.addWidget(self.email_input)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn = QPushButton("Продовжити")
        btn.setObjectName("primary")
        btn.clicked.connect(self._check_email)
        btn_row.addWidget(btn)
        p1_layout.addLayout(btn_row)

        recovery_btn = QPushButton("Забули пароль?")
        recovery_btn.setObjectName("link")
        recovery_btn.clicked.connect(self._recovery)
        p1_layout.addWidget(recovery_btn)

        self.stack.addWidget(page1)

        # Page 2: Admin password
        page2 = QWidget()
        p2_layout = QVBoxLayout(page2)
        p2_layout.setSpacing(12)

        title2 = QLabel("Пароль адміністратора")
        title2.setObjectName("title")
        p2_layout.addWidget(title2)

        self.pwd_input = QLineEdit()
        self.pwd_input.setPlaceholderText("Пароль")
        self.pwd_input.setEchoMode(QLineEdit.EchoMode.Password)
        p2_layout.addWidget(self.pwd_input)

        btn_row2 = QHBoxLayout()
        btn_row2.addStretch()
        btn2 = QPushButton("Увійти")
        btn2.setObjectName("primary")
        btn2.clicked.connect(self._verify_admin)
        btn_row2.addWidget(btn2)
        p2_layout.addLayout(btn_row2)

        self.stack.addWidget(page2)

        # Page 3: OTP
        page3 = QWidget()
        p3_layout = QVBoxLayout(page3)
        p3_layout.setSpacing(12)

        title3 = QLabel("Код підтвердження")
        title3.setObjectName("title")
        p3_layout.addWidget(title3)

        self.otp_desc = QLabel("Код надіслано на вашу пошту")
        self.otp_desc.setObjectName("desc")
        p3_layout.addWidget(self.otp_desc)

        self.otp_input = QLineEdit()
        self.otp_input.setPlaceholderText("6-значний код")
        self.otp_input.setMaxLength(6)
        p3_layout.addWidget(self.otp_input)

        btn_row3 = QHBoxLayout()
        btn_row3.addStretch()
        btn3 = QPushButton("Підтвердити")
        btn3.setObjectName("primary")
        btn3.clicked.connect(self._verify_otp)
        btn_row3.addWidget(btn3)
        p3_layout.addLayout(btn_row3)

        self.stack.addWidget(page3)

    def _check_email(self):
        from core.auth_flow import AuthFlow
        email = self.email_input.text().strip().lower()
        if "@" not in email:
            QMessageBox.warning(self, "Помилка", "Введіть коректний email")
            return

        auth = AuthFlow(self.db_path)
        role = auth.lookup_email(email)
        self.email = email

        if role == "admin":
            self.role = "admin"
            self.stack.setCurrentIndex(1)
        elif role == "user":
            self.role = "user"
            # Send OTP
            code = auth.send_otp(email)
            # TODO: Actually send email
            logger.info("OTP for %s: %s", email, code)
            self.otp_desc.setText(f"Код надіслано на {email}")
            self.stack.setCurrentIndex(2)
        else:
            QMessageBox.warning(self, "Помилка", "Email не знайдено")

    def _verify_admin(self):
        from core.auth_flow import AuthFlow
        auth = AuthFlow(self.db_path)
        if auth.verify_admin(self.pwd_input.text()):
            self.accept()
        else:
            QMessageBox.warning(self, "Помилка", "Невірний пароль")

    def _verify_otp(self):
        from core.auth_flow import AuthFlow
        auth = AuthFlow(self.db_path)
        if auth.verify_otp(self.email, self.otp_input.text()):
            self.accept()
        else:
            QMessageBox.warning(self, "Помилка", "Невірний або прострочений код")

    def _recovery(self):
        from PyQt6.QtWidgets import QInputDialog
        from core.auth_flow import AuthFlow

        code, ok = QInputDialog.getText(
            self, "Відновлення",
            "Введіть майстер-пароль або код відновлення:"
        )
        if not ok or not code:
            return

        auth = AuthFlow(self.db_path)
        if auth.verify_master(code) or auth.use_recovery_code(code):
            # Show recovery options
            QMessageBox.information(
                self, "Відновлення",
                "Доступ підтверджено. Функція зміни пароля буде додана."
            )
        else:
            QMessageBox.warning(self, "Помилка", "Невірний код")
