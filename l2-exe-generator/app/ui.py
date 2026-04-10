# app/ui.py
from PyQt5.QtWidgets import QLabel
from PyQt5.QtCore import Qt

class TransparentLabel(QLabel):
    """
    Exemplo de QLabel translúcido.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setStyleSheet("background: transparent;")
