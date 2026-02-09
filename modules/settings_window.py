"""
Settings Window - UI for user preferences
"""
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
    QPushButton, QComboBox, QLineEdit, QFileDialog, QMessageBox
)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
from config import SUPPORTED_LANGUAGES
import os


class SettingsWindow(QWidget):
    settings_saved = pyqtSignal()
    
    def __init__(self, settings_manager):
        super().__init__()
        self.settings_manager = settings_manager
        self.setup_ui()
    
    def setup_ui(self):
        """Setup the settings window UI"""
        self.setWindowTitle("Screen Translator - Settings")
        self.setMinimumWidth(500)
        self.setMinimumHeight(400)
        
        # Main layout
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        # Title
        title = QLabel("Settings")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        layout.addWidget(title)
        
        # Target Language
        lang_layout = QVBoxLayout()
        lang_label = QLabel("Target Language:")
        lang_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        lang_layout.addWidget(lang_label)
        
        self.language_combo = QComboBox()
        for code, name in SUPPORTED_LANGUAGES.items():
            self.language_combo.addItem(name, code)
        
        # Set current language
        current_lang = self.settings_manager.get_target_language()
        index = self.language_combo.findData(current_lang)
        if index >= 0:
            self.language_combo.setCurrentIndex(index)
        
        lang_layout.addWidget(self.language_combo)
        layout.addLayout(lang_layout)
        
        # Hotkey
        hotkey_layout = QVBoxLayout()
        hotkey_label = QLabel("Keyboard Shortcut:")
        hotkey_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        hotkey_layout.addWidget(hotkey_label)
        
        self.hotkey_input = QLineEdit()
        self.hotkey_input.setText(self.settings_manager.get_hotkey())
        self.hotkey_input.setPlaceholderText("e.g., ctrl+shift+t")
        hotkey_layout.addWidget(self.hotkey_input)
        
        help_label = QLabel("Format: ctrl+shift+t or ctrl+alt+t")
        help_label.setStyleSheet("color: gray; font-size: 9pt;")
        hotkey_layout.addWidget(help_label)
        layout.addLayout(hotkey_layout)
        
        # Tesseract Path
        tesseract_layout = QVBoxLayout()
        tesseract_label = QLabel("Tesseract OCR Path:")
        tesseract_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        tesseract_layout.addWidget(tesseract_label)
        
        path_layout = QHBoxLayout()
        self.tesseract_path_input = QLineEdit()
        self.tesseract_path_input.setText(self.settings_manager.get_tesseract_path())
        self.tesseract_path_input.setPlaceholderText("C:\\Program Files\\Tesseract-OCR\\tesseract.exe")
        path_layout.addWidget(self.tesseract_path_input)
        
        browse_btn = QPushButton("Browse...")
        browse_btn.clicked.connect(self.browse_tesseract)
        path_layout.addWidget(browse_btn)
        
        tesseract_layout.addLayout(path_layout)
        
        install_label = QLabel(
            "Download Tesseract from: "
            '<a href="https://github.com/UB-Mannheim/tesseract/wiki">GitHub</a>'
        )
        install_label.setOpenExternalLinks(True)
        install_label.setStyleSheet("color: #3daee9; font-size: 9pt;")
        tesseract_layout.addWidget(install_label)
        layout.addLayout(tesseract_layout)
        
        # Whisper Model Selection (for video translation accuracy)
        whisper_layout = QVBoxLayout()
        whisper_label = QLabel("Whisper Model (Video Translation Accuracy):")
        whisper_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        whisper_layout.addWidget(whisper_label)
        
        self.whisper_model_combo = QComboBox()
        
        # Import model info from config
        from config import WHISPER_MODELS
        
        # Add models with detailed descriptions
        for model_key, model_info in WHISPER_MODELS.items():
            display_text = f"{model_info['name']} - {model_info['accuracy']} | {model_info['speed']} | {model_info['size']}"
            self.whisper_model_combo.addItem(display_text, model_key)
        
        # Set current model
        current_model = self.settings_manager.get('whisper_model_size', 'small')
        model_index = self.whisper_model_combo.findData(current_model)
        if model_index >= 0:
            self.whisper_model_combo.setCurrentIndex(model_index)
        
        # Connect to show description
        self.whisper_model_combo.currentIndexChanged.connect(self.update_whisper_description)
        
        whisper_layout.addWidget(self.whisper_model_combo)
        
        # Description label
        self.whisper_description = QLabel()
        self.whisper_description.setStyleSheet("color: #aaaaaa; font-size: 9pt;")
        self.whisper_description.setWordWrap(True)
        self.update_whisper_description()  # Set initial description
        whisper_layout.addWidget(self.whisper_description)
        
        layout.addLayout(whisper_layout)
        
        # Spacer
        layout.addStretch()
        
        # Buttons
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        save_btn = QPushButton("Save")
        save_btn.setMinimumWidth(100)
        save_btn.clicked.connect(self.save_settings)
        button_layout.addWidget(save_btn)
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setMinimumWidth(100)
        cancel_btn.clicked.connect(self.close)
        button_layout.addWidget(cancel_btn)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # Apply styling
        self.apply_dark_theme()
    
    def apply_dark_theme(self):
        """Apply dark theme styling"""
        self.setStyleSheet("""
            QWidget {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QLabel {
                color: #ffffff;
            }
            QComboBox, QLineEdit {
                background-color: #1e1e1e;
                border: 1px solid #3daee9;
                border-radius: 4px;
                padding: 8px;
                color: #ffffff;
            }
            QComboBox:hover, QLineEdit:hover {
                border: 1px solid #45b8f5;
            }
            QComboBox::drop-down {
                border: none;
                padding: 5px;
            }
            QPushButton {
                background-color: #3daee9;
                color: white;
                border: none;
                border-radius: 4px;
                padding: 10px 20px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45b8f5;
            }
            QPushButton:pressed {
                background-color: #2a8ec4;
            }
        """)
    
    def update_whisper_description(self):
        """Update the Whisper model description based on selected model"""
        from config import WHISPER_MODELS
        
        selected_key = self.whisper_model_combo.currentData()
        if selected_key and selected_key in WHISPER_MODELS:
            model_info = WHISPER_MODELS[selected_key]
            self.whisper_description.setText(
                f"ℹ️ {model_info['description']}"
            )
    
    def browse_tesseract(self):
        """Browse for Tesseract executable"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Tesseract Executable",
            "C:\\Program Files",
            "Executable Files (*.exe)"
        )
        
        if file_path:
            self.tesseract_path_input.setText(file_path)
    
    def save_settings(self):
        """Save settings and close"""
        # Get values
        target_lang = self.language_combo.currentData()
        hotkey = self.hotkey_input.text().strip()
        tesseract_path = self.tesseract_path_input.text().strip()
        whisper_model = self.whisper_model_combo.currentData()
        
        # Validate
        if not hotkey:
            QMessageBox.warning(self, "Invalid Input", "Please enter a hotkey.")
            return
        
        if not tesseract_path or not os.path.exists(tesseract_path):
            result = QMessageBox.question(
                self,
                "Tesseract Not Found",
                "Tesseract path is invalid or not found. Save anyway?",
                QMessageBox.Yes | QMessageBox.No
            )
            if result == QMessageBox.No:
                return
        
        # Save settings
        self.settings_manager.set_target_language(target_lang)
        self.settings_manager.set_hotkey(hotkey)
        self.settings_manager.set_tesseract_path(tesseract_path)
        self.settings_manager.set('whisper_model_size', whisper_model)
        
        # Emit signal
        self.settings_saved.emit()
        
        # Show confirmation with model info
        from config import WHISPER_MODELS
        model_name = WHISPER_MODELS.get(whisper_model, {}).get('name', whisper_model)
        
        QMessageBox.information(
            self,
            "Settings Saved",
            f"Settings have been saved successfully!\n\n"
            f"Whisper Model: {model_name}\n"
            f"Note: Model will download on first use if not cached.\n\n"
            f"Restart live captions for changes to take effect."
        )
        
        self.close()
