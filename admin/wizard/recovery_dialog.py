"""
Recovery dialog for master password operations.
- Change admin password
- Change admin email
- Change SMTP settings
- Delete admin (reset to first-run)
"""

from __future__ import annotations

import logging
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QMessageBox, QStackedWidget, QWidget, QSpinBox,
)

from admin.wizard.setup_wizard import STYLES

logger = logging.getLogger(__name__)


class RecoveryDialog(QDialog):
    """Recovery operations with master password."""

    def __init__(self, db_path: Path, theme: str = "light", parent=None):
        super().__init__(parent)
        self.db_path = db_path
        self.theme = theme
        self.colors = STYLES.get(theme, STYLES["light"])
        self._verified = False

        self.setWindowTitle("QuizForge — Відновлення")
        self.setMinimumWidth(420)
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
            QLineEdit, QSpinBox {{
                background-color: {c['input']};
                color: {c['text']};
                border: 1px solid {c['border']};
                border-radius: 8px;
                padding: 10px 12px;
            }}
            QLineEdit:focus {{
                border-color: {c['accent']};
            }}
            QPushButton {{
                background-color: {c['surface']};
                color: {c['text']};
                border: 1px solid {c['border']};
                border-radius: 8px;
                padding: 10px 16px;
                text-align: left;
            }}
            QPushButton:hover {{
                background-color: {c['border']};
            }}
            QPushButton#primary {{
                background-color: {c['accent']};
                color: #FFFFFF;
                border: none;
            }}
            QPushButton#danger {{
                background-color: #DC2626;
                color: #FFFFFF;
                border: none;
            }}
            QPushButton#danger:hover {{
                background-color: #B91C1C;
            }}
        """)

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(24, 24, 24, 24)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        # Page 0: Master password verification
        self._build_verify_page()
        # Page 1: Main menu
        self._build_menu_page()
        # Page 2: Change password
        self._build_password_page()
        # Page 3: Change email
        self._build_email_page()
        # Page 4: Delete confirmation
        self._build_delete_page()

    def _build_verify_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        title = QLabel("Підтвердження")
        title.setObjectName("title")
        layout.addWidget(title)

        desc = QLabel("Введіть майстер-пароль для доступу")
        desc.setObjectName("desc")
        layout.addWidget(desc)

        self.master_input = QLineEdit()
        self.master_input.setPlaceholderText("Майстер-пароль")
        self.master_input.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.master_input)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn = QPushButton("Підтвердити")
        btn.setObjectName("primary")
        btn.clicked.connect(self._verify_master)
        btn_row.addWidget(btn)
        layout.addLayout(btn_row)

        self.stack.addWidget(page)

    def _build_menu_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        title = QLabel("Управління")
        title.setObjectName("title")
        layout.addWidget(title)

        desc = QLabel("Оберіть дію")
        desc.setObjectName("desc")
        layout.addWidget(desc)

        btn_pwd = QPushButton("🔑  Змінити пароль адміна")
        btn_pwd.clicked.connect(lambda: self.stack.setCurrentIndex(2))
        layout.addWidget(btn_pwd)

        btn_email = QPushButton("📧  Змінити email адміна")
        btn_email.clicked.connect(lambda: self.stack.setCurrentIndex(3))
        layout.addWidget(btn_email)

        btn_delete = QPushButton("🗑️  Видалити адміна")
        btn_delete.setObjectName("danger")
        btn_delete.clicked.connect(lambda: self.stack.setCurrentIndex(4))
        layout.addWidget(btn_delete)

        layout.addStretch()

        btn_close = QPushButton("Закрити")
        btn_close.clicked.connect(self.accept)
        layout.addWidget(btn_close)

        self.stack.addWidget(page)

    def _build_password_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        title = QLabel("Новий пароль")
        title.setObjectName("title")
        layout.addWidget(title)

        self.new_pwd = QLineEdit()
        self.new_pwd.setPlaceholderText("Новий пароль (мін. 6)")
        self.new_pwd.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.new_pwd)

        self.new_pwd2 = QLineEdit()
        self.new_pwd2.setPlaceholderText("Підтвердіть пароль")
        self.new_pwd2.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.new_pwd2)

        btn_row = QHBoxLayout()
        btn_back = QPushButton("← Назад")
        btn_back.clicked.connect(lambda: self.stack.setCurrentIndex(1))
        btn_row.addWidget(btn_back)
        btn_row.addStretch()
        btn_save = QPushButton("Зберегти")
        btn_save.setObjectName("primary")
        btn_save.clicked.connect(self._change_password)
        btn_row.addWidget(btn_save)
        layout.addLayout(btn_row)

        self.stack.addWidget(page)

    def _build_email_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        title = QLabel("Новий email")
        title.setObjectName("title")
        layout.addWidget(title)

        self.new_email = QLineEdit()
        self.new_email.setPlaceholderText("Новий email адміна")
        layout.addWidget(self.new_email)

        btn_row = QHBoxLayout()
        btn_back = QPushButton("← Назад")
        btn_back.clicked.connect(lambda: self.stack.setCurrentIndex(1))
        btn_row.addWidget(btn_back)
        btn_row.addStretch()
        btn_save = QPushButton("Зберегти")
        btn_save.setObjectName("primary")
        btn_save.clicked.connect(self._change_email)
        btn_row.addWidget(btn_save)
        layout.addLayout(btn_row)

        self.stack.addWidget(page)

    def _build_delete_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setSpacing(12)

        title = QLabel("⚠️ Видалення адміна")
        title.setObjectName("title")
        layout.addWidget(title)

        desc = QLabel(
            "Це видалить всі налаштування та поверне до першого запуску.\n"
            "Цю дію не можна скасувати!"
        )
        desc.setObjectName("desc")
        desc.setWordWrap(True)
        layout.addWidget(desc)

        self.confirm_input = QLineEdit()
        self.confirm_input.setPlaceholderText("Введіть DELETE для підтвердження")
        layout.addWidget(self.confirm_input)

        btn_row = QHBoxLayout()
        btn_back = QPushButton("← Назад")
        btn_back.clicked.connect(lambda: self.stack.setCurrentIndex(1))
        btn_row.addWidget(btn_back)
        btn_row.addStretch()
        btn_delete = QPushButton("Видалити")
        btn_delete.setObjectName("danger")
        btn_delete.clicked.connect(self._delete_admin)
        btn_row.addWidget(btn_delete)
        layout.addLayout(btn_row)

        self.stack.addWidget(page)

    def _verify_master(self):
        from core.auth_flow import AuthFlow
        auth = AuthFlow(self.db_path)
        if auth.verify_master(self.master_input.text()):
            self._verified = True
            self.stack.setCurrentIndex(1)
        else:
            QMessageBox.warning(self, "Помилка", "Невірний майстер-пароль")

    def _change_password(self):
        p1, p2 = self.new_pwd.text(), self.new_pwd2.text()
        if len(p1) < 6:
            QMessageBox.warning(self, "Помилка", "Мінімум 6 символів")
            return
        if p1 != p2:
            QMessageBox.warning(self, "Помилка", "Паролі не співпадають")
            return

        from core.auth_flow import AuthFlow
        auth = AuthFlow(self.db_path)
        auth.change_admin_password(p1)
        QMessageBox.information(self, "Успіх", "Пароль змінено")
        self.stack.setCurrentIndex(1)

    def _change_email(self):
        email = self.new_email.text().strip()
        if "@" not in email:
            QMessageBox.warning(self, "Помилка", "Введіть коректний email")
            return

        from core.auth_flow import AuthFlow
        auth = AuthFlow(self.db_path)
        auth.change_admin_email(email)
        QMessageBox.information(self, "Успіх", f"Email змінено на {email}")
        self.stack.setCurrentIndex(1)

    def _delete_admin(self):
        if self.confirm_input.text() != "DELETE":
            QMessageBox.warning(self, "Помилка", "Введіть DELETE для підтвердження")
            return

        from core.auth_flow import AuthFlow
        auth = AuthFlow(self.db_path)
        auth.reset_all()
        QMessageBox.information(self, "Видалено", "Адміна видалено. Перезапустіть додаток.")
        self.accept()
