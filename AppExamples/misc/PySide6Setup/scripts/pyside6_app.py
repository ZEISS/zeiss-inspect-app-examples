#
# pyside6_app.py
#
# Demonstrates a PySide6 greeting GUI in a ZEISS INSPECT App.
#
# Carl Zeiss GOM Metrology GmbH, 2026
#
# This App is part of the ZEISS INSPECT Python API Examples:
# https://zeiss.github.io/zeiss-inspect-app-api/2027/python_examples/examples_overview.html
# ---

import sys

#---------------------------------------------------------------------
# Workaround for PySide6 setup in ZEISS INSPECT Python environment
from pyside6_setup import setup_pyside6

setup_pyside6()
#---------------------------------------------------------------------

#---------------------------------------------------------------------
# Replace the remaining script with your own PySide6 application code
# ...

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class MainWindow(QMainWindow):
    """Main window for the PySide6 greeting example."""

    def __init__(self):
        """Initialize the window and connect the greeting controls."""
        super().__init__()
        self.setWindowTitle("PySide6 Demo")
        self.setMinimumSize(300, 200)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        self.label = QLabel("Enter your name:", alignment=Qt.AlignmentFlag.AlignCenter)
        self.input = QLineEdit(placeholderText="Name...")
        self.button = QPushButton("Greet")
        self.result = QLabel("", alignment=Qt.AlignmentFlag.AlignCenter)

        layout.addWidget(self.label)
        layout.addWidget(self.input)
        layout.addWidget(self.button)
        layout.addWidget(self.result)

        self.button.clicked.connect(self.greet)

    def greet(self):
        """Display a greeting for the entered name, or "World" if it is empty."""
        name = self.input.text().strip() or "World"
        self.result.setText(f"Hello, {name}!")


application = QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(application.exec())
