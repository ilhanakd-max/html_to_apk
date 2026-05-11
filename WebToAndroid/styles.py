# PyQt6 Dark Theme Styles for Web to Android Application

DARK_THEME_QSS = """
QMainWindow, QDialog {
    background-color: #121212;
    color: #FFFFFF;
}

QWidget {
    background-color: #121212;
    color: #FFFFFF;
}

QLabel {
    color: #FFFFFF;
    font-size: 13px;
}

QLineEdit {
    background-color: #1E1E1E;
    border: 1px solid #333333;
    border-radius: 4px;
    padding: 8px;
    color: #FFFFFF;
    font-size: 13px;
}

QLineEdit:focus {
    border: 1px solid #BB86FC;
}

QLineEdit:disabled {
    background-color: #2A2A2A;
    color: #888888;
}

QPushButton {
    background-color: #03DAC6;
    color: #000000;
    border: none;
    border-radius: 4px;
    padding: 10px 20px;
    font-weight: bold;
    font-size: 14px;
}

QPushButton:hover {
    background-color: #0BA89C;
}

QPushButton:pressed {
    background-color: #039B8F;
}

QPushButton:disabled {
    background-color: #3A3A3A;
    color: #888888;
}

QPushButton#primaryButton {
    background-color: #03DAC6;
    min-height: 50px;
    font-size: 16px;
}

QPushButton#primaryButton:hover {
    background-color: #0BA89C;
}

QPushButton#secondaryButton {
    background-color: #333333;
    color: #BB86FC;
}

QPushButton#secondaryButton:hover {
    background-color: #444444;
}

QComboBox {
    background-color: #1E1E1E;
    border: 1px solid #333333;
    border-radius: 4px;
    padding: 8px;
    color: #FFFFFF;
    font-size: 13px;
}

QComboBox:focus {
    border: 1px solid #BB86FC;
}

QComboBox::drop-down {
    border: none;
    width: 20px;
}

QComboBox::down-arrow {
    image: none;
    border-left: 5px solid transparent;
    border-right: 5px solid transparent;
    border-top: 8px solid #BB86FC;
    margin-right: 10px;
}

QComboBox QAbstractItemView {
    background-color: #1E1E1E;
    border: 1px solid #333333;
    selection-background-color: #BB86FC;
    selection-color: #000000;
    color: #FFFFFF;
}

QProgressBar {
    background-color: #2A2A2A;
    border: none;
    border-radius: 4px;
    height: 10px;
}

QProgressBar::chunk {
    background-color: #BB86FC;
    border-radius: 4px;
}

QTextEdit {
    background-color: #1E1E1E;
    border: 1px solid #333333;
    border-radius: 4px;
    padding: 8px;
    color: #FFFFFF;
    font-family: monospace;
    font-size: 12px;
}

QTextEdit:focus {
    border: 1px solid #BB86FC;
}

QGroupBox {
    border: 1px solid #333333;
    border-radius: 4px;
    margin-top: 10px;
    padding-top: 10px;
    font-weight: bold;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 5px;
    color: #BB86FC;
}

QMessageBox {
    background-color: #121212;
}

QMessageBox QLabel {
    color: #FFFFFF;
}

QMessageBox QPushButton {
    min-width: 80px;
}

QFileDialog {
    background-color: #121212;
}

QToolTip {
    background-color: #333333;
    color: #FFFFFF;
    border: 1px solid #555555;
    border-radius: 4px;
    padding: 4px;
}

QScrollBar:vertical {
    background-color: #1E1E1E;
    width: 12px;
    border-radius: 6px;
}

QScrollBar::handle:vertical {
    background-color: #555555;
    border-radius: 6px;
    min-height: 20px;
}

QScrollBar::handle:vertical:hover {
    background-color: #777777;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    background-color: #1E1E1E;
    height: 12px;
    border-radius: 6px;
}

QScrollBar::handle:horizontal {
    background-color: #555555;
    border-radius: 6px;
    min-width: 20px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #777777;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}
"""
