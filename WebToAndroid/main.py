#!/usr/bin/env python3
"""
Web to Android - Main Application
Converts HTML websites or web URLs into installable Android APK files.
"""

import os
import sys
import json
import re
import shutil
import threading
from pathlib import Path
from datetime import datetime

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QComboBox, QProgressBar,
    QTextEdit, QFileDialog, QMessageBox, QGroupBox, QFormLayout
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QSize
from PyQt6.QtGui import QPixmap, QDragEnterEvent, QDropEvent

from styles import DARK_THEME_QSS
from templates import (
    ANDROID_MANIFEST_XML, MAIN_ACTIVITY_KT, SPLASH_ACTIVITY_KT,
    ACTIVITY_MAIN_XML, ACTIVITY_SPLASH_XML, STRINGS_XML, STYLES_XML,
    COLORS_XML, BUILD_GRADLE_PROJECT, BUILD_GRADLE_APP, SETTINGS_GRADLE,
    GRADLE_PROPERTIES
)
from html_processor import process_html
from icon_utils import generate_launcher_icons, create_default_icon
from gradle_manager import ensure_gradle, get_gradle_executable
from builder import build_android_project


class BuildWorker(QThread):
    """Background worker for building Android project."""
    progress = pyqtSignal(int, str)  # percentage, message
    log = pyqtSignal(str)
    finished = pyqtSignal(bool, str)  # success, result
    
    def __init__(self, config: dict):
        super().__init__()
        self.config = config
    
    def log_message(self, msg: str):
        """Send log message with timestamp."""
        timestamp = datetime.now().strftime('%H:%M:%S')
        self.log.emit(f"[{timestamp}] {msg}")
    
    def run(self):
        try:
            self.progress.emit(5, "Proje yapısı oluşturuluyor...")
            self.log_message("Android proje dizini oluşturuluyor...")
            
            # Create Android project
            success, message = self.create_android_project()
            if not success:
                self.finished.emit(False, message)
                return
            
            self.log_message("Proje dosyaları yazıldı.")
            self.progress.emit(20, "Gradle hazırlanıyor...")
            self.log_message("Gradle kurulumu kontrol ediliyor...")
            
            # Ensure Gradle is available
            success, gradle_path = ensure_gradle(
                lambda msg, pct: (
                    self.progress.emit(pct, msg) if isinstance(msg, str) else None,
                    self.log_message(msg) if isinstance(msg, str) else None
                )[1]
            )
            if not success:
                self.finished.emit(False, gradle_path)
                return
            
            self.log_message(f"Gradle hazır: {gradle_path}")
            self.progress.emit(40, "APK derleniyor...")
            self.log_message("Build başlatılıyor...")
            self.log_message("Gradle assembleDebug çalıştırılıyor...")
            
            # Build project
            success, result = build_android_project(
                project_dir=self.config['project_dir'],
                output_dir=self.config['output_dir'],
                app_name=self.config['sanitized_name'],
                gradle_exe=gradle_path,
                log_callback=lambda msg: self.log.emit(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")
            )
            
            if success:
                self.log_message(f"APK başarıyla oluşturuldu: {result}")
                self.progress.emit(100, "Tamamlandı!")
                self.finished.emit(True, result)
            else:
                self.log_message(f"Build hatası: {result}")
                self.finished.emit(False, result)
                
        except Exception as e:
            self.log_message(f"Beklenmeyen hata: {str(e)}")
            self.finished.emit(False, str(e))
    
    def create_android_project(self) -> tuple:
        """Create Android project structure."""
        config = self.config
        project_dir = config['project_dir']
        
        try:
            # Clean and create directories
            if os.path.exists(project_dir):
                shutil.rmtree(project_dir)
            
            os.makedirs(project_dir, exist_ok=True)
            os.makedirs(os.path.join(project_dir, 'app', 'src', 'main', 'assets'), exist_ok=True)
            os.makedirs(os.path.join(project_dir, 'app', 'src', 'main', 'java', config['package_dir']), exist_ok=True)
            os.makedirs(os.path.join(project_dir, 'app', 'src', 'main', 'res', 'layout'), exist_ok=True)
            os.makedirs(os.path.join(project_dir, 'app', 'src', 'main', 'res', 'values'), exist_ok=True)
            
            # Create mipmap directories
            for density in ['mdpi', 'hdpi', 'xhdpi', 'xxhdpi', 'xxxhdpi']:
                os.makedirs(os.path.join(project_dir, 'app', 'src', 'main', 'res', f'mipmap-{density}'), exist_ok=True)
            
            # Write build files
            with open(os.path.join(project_dir, 'build.gradle'), 'w') as f:
                f.write(BUILD_GRADLE_PROJECT)
            
            with open(os.path.join(project_dir, 'settings.gradle'), 'w') as f:
                f.write(SETTINGS_GRADLE.format(app_name=config['app_name']))
            
            with open(os.path.join(project_dir, 'gradle.properties'), 'w') as f:
                f.write(GRADLE_PROPERTIES)
            
            # App-level build.gradle
            with open(os.path.join(project_dir, 'app', 'build.gradle'), 'w') as f:
                f.write(BUILD_GRADLE_APP.format(
                    package_name=config['package_name'],
                    version_name=config['version_name']
                ))
            
            # AndroidManifest.xml
            with open(os.path.join(project_dir, 'app', 'src', 'main', 'AndroidManifest.xml'), 'w') as f:
                f.write(ANDROID_MANIFEST_XML.format(
                    package_name=config['package_name'],
                    app_name=config['app_name'],
                    orientation=config['orientation']
                ))
            
            # Kotlin source files
            with open(os.path.join(project_dir, 'app', 'src', 'main', 'java', config['package_dir'], 'MainActivity.kt'), 'w') as f:
                f.write(MAIN_ACTIVITY_KT.format(
                    package_name=config['package_name'],
                    start_url=config['start_url']
                ))
            
            with open(os.path.join(project_dir, 'app', 'src', 'main', 'java', config['package_dir'], 'SplashActivity.kt'), 'w') as f:
                f.write(SPLASH_ACTIVITY_KT.format(package_name=config['package_name']))
            
            # Layout files
            with open(os.path.join(project_dir, 'app', 'src', 'main', 'res', 'layout', 'activity_main.xml'), 'w') as f:
                f.write(ACTIVITY_MAIN_XML)
            
            with open(os.path.join(project_dir, 'app', 'src', 'main', 'res', 'layout', 'activity_splash.xml'), 'w') as f:
                f.write(ACTIVITY_SPLASH_XML)
            
            # Resource files
            with open(os.path.join(project_dir, 'app', 'src', 'main', 'res', 'values', 'strings.xml'), 'w') as f:
                f.write(STRINGS_XML.format(app_name=config['app_name']))
            
            with open(os.path.join(project_dir, 'app', 'src', 'main', 'res', 'values', 'styles.xml'), 'w') as f:
                f.write(STYLES_XML)
            
            with open(os.path.join(project_dir, 'app', 'src', 'main', 'res', 'values', 'colors.xml'), 'w') as f:
                f.write(COLORS_XML)
            
            # Process HTML files
            self.log_message("HTML dosyaları kopyalanıyor...")
            if config['html_file']:
                source_dir = os.path.dirname(config['html_file'])
                assets_dir = os.path.join(project_dir, 'app', 'src', 'main', 'assets')
                process_html(source_dir, assets_dir, config['html_file'])
                self.log_message(f"HTML dosyaları assets klasörüne kopyalandı: {assets_dir}")
            
            # Generate icons
            self.log_message("İkonlar oluşturuluyor...")
            res_dir = os.path.join(project_dir, 'app', 'src', 'main', 'res')
            generate_launcher_icons(config['icon_path'], res_dir)
            self.log_message("Launcher ikonları tüm yoğunluklar için oluşturuldu.")
            
            return True, "Proje oluşturuldu"
            
        except Exception as e:
            return False, f"Proje oluşturma hatası: {str(e)}"


class WebToAndroidApp(QMainWindow):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        self.settings_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'settings.json')
        self.build_worker = None
        self.output_dir = ""
        
        self.init_ui()
        self.load_settings()
        self.apply_styles()
    
    def init_ui(self):
        """Initialize user interface."""
        self.setWindowTitle("Web to Android")
        self.setMinimumSize(650, 850)
        self.setMinimumWidth(500)
        
        # Enable drag and drop
        self.setAcceptDrops(True)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Create a form layout for input fields
        form_widget = QWidget()
        self.form_layout = QFormLayout(form_widget)
        self.form_layout.setSpacing(10)
        main_layout.addWidget(form_widget)
        
        # Website URL
        url_group = self.create_input_row(
            "Web Sitesi URL (Opsiyonel)",
            "Örn: https://www.google.com  (Doluysa yerel HTML atlanır)",
            "url_line"
        )
        self.url_line = url_group
        
        # HTML File
        html_group = self.create_file_input_row(
            "Ana HTML Dosyasını Seç (Tüm klasör kopyalanacaktır)",
            "Giriş sayfasını (index.html) seçin...",
            "html_line",
            "html_browse"
        )
        self.html_line = html_group[0]
        self.html_browse = html_group[1]
        self.html_browse.clicked.connect(self.browse_html)
        
        # App Name
        name_group = self.create_input_row(
            "Uygulama Adı",
            "Örnek Uygulama",
            "name_line"
        )
        self.name_line = name_group
        
        # App Version
        version_group = self.create_input_row(
            "Uygulama Versiyonu",
            "Örnek: 1.0 (Boş bırakılırsa 1.0 olur)",
            "version_line"
        )
        self.version_line = version_group
        
        # Screen Orientation
        orient_label = QLabel("Ekran Yönelimi")
        self.orientation_combo = QComboBox()
        self.orientation_combo.addItems([
            "Dikey (Portrait)",
            "Yatay (Landscape)",
            "Otomatik (Sensor)"
        ])
        self.form_layout.addRow(orient_label, self.orientation_combo)
        
        # PNG Icon
        icon_group = self.create_file_input_row(
            "PNG İkon Seç",
            "Uygulama ikonunu (.png) seçin...",
            "icon_line",
            "icon_browse"
        )
        self.icon_line = icon_group[0]
        self.icon_browse = icon_group[1]
        self.icon_browse.clicked.connect(self.browse_icon)
        
        # Icon Preview
        preview_layout = QHBoxLayout()
        preview_label = QLabel("İkon Önizleme:")
        self.icon_preview = QLabel()
        self.icon_preview.setFixedSize(64, 64)
        self.icon_preview.setStyleSheet("border: 1px solid #333333; background-color: #1E1E1E;")
        self.icon_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        preview_layout.addWidget(preview_label)
        preview_layout.addWidget(self.icon_preview)
        preview_layout.addStretch()
        main_layout.addLayout(preview_layout)
        
        # Output Folder
        output_group = self.create_file_input_row(
            "Çıktı Klasörü",
            "APK'nın kaydedileceği klasörü seçin...",
            "output_line",
            "output_browse"
        )
        self.output_line = output_group[0]
        self.output_browse = output_group[1]
        self.output_browse.clicked.connect(self.browse_output)
        
        # Buttons
        button_layout = QHBoxLayout()
        self.start_button = QPushButton("Başlat")
        self.start_button.setObjectName("primaryButton")
        self.start_button.clicked.connect(self.start_build)
        
        self.open_folder_button = QPushButton("APK Klasörünü Aç")
        self.open_folder_button.setObjectName("secondaryButton")
        self.open_folder_button.setEnabled(False)
        self.open_folder_button.clicked.connect(self.open_output_folder)
        
        button_layout.addWidget(self.start_button)
        button_layout.addWidget(self.open_folder_button)
        main_layout.addLayout(button_layout)
        
        # Progress section
        progress_group = QGroupBox("Derleme Durumu")
        progress_layout = QVBoxLayout(progress_group)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar)
        
        self.log_console = QTextEdit()
        self.log_console.setReadOnly(True)
        self.log_console.setPlaceholderText("İşlem günlüğü burada görünecek...")
        self.log_console.setMaximumHeight(200)
        progress_layout.addWidget(self.log_console)
        
        main_layout.addWidget(progress_group)
        
        # Log label
        log_label = QLabel("İşlem Günlüğü")
        main_layout.addWidget(log_label)
    
    def create_input_row(self, label_text, placeholder, object_name):
        """Create a form row with a label and line edit."""
        label = QLabel(label_text)
        line_edit = QLineEdit()
        line_edit.setPlaceholderText(placeholder)
        line_edit.setObjectName(object_name)
        self.form_layout.addRow(label, line_edit)
        return line_edit
    
    def create_file_input_row(self, label_text, placeholder, line_object_name, button_object_name):
        """Create a form row with label, line edit, and browse button."""
        container = QWidget()
        row_layout = QHBoxLayout(container)
        row_layout.setContentsMargins(0, 0, 0, 0)
        
        line_edit = QLineEdit()
        line_edit.setPlaceholderText(placeholder)
        line_edit.setObjectName(line_object_name)
        
        browse_button = QPushButton("Gözat")
        browse_button.setObjectName(button_object_name)
        browse_button.setFixedWidth(80)
        
        row_layout.addWidget(line_edit)
        row_layout.addWidget(browse_button)
        
        label = QLabel(label_text)
        self.form_layout.addRow(label, container)
        
        return line_edit, browse_button
    
    def apply_styles(self):
        """Apply dark theme styles."""
        self.setStyleSheet(DARK_THEME_QSS)
    
    def browse_html(self):
        """Open file dialog to select HTML file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "HTML Dosyası Seç",
            "",
            "HTML Files (*.html *.htm);;All Files (*)"
        )
        if file_path:
            self.html_line.setText(file_path)
    
    def browse_icon(self):
        """Open file dialog to select PNG icon."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "PNG İkon Seç",
            "",
            "PNG Files (*.png);;All Files (*)"
        )
        if file_path:
            self.icon_line.setText(file_path)
            self.update_icon_preview(file_path)
    
    def browse_output(self):
        """Open directory dialog to select output folder."""
        dir_path = QFileDialog.getExistingDirectory(
            self,
            "Çıktı Klasörü Seç",
            ""
        )
        if dir_path:
            self.output_line.setText(dir_path)
    
    def update_icon_preview(self, icon_path):
        """Update icon preview label."""
        pixmap = QPixmap(icon_path)
        scaled = pixmap.scaled(60, 60, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.icon_preview.setPixmap(scaled)
    
    def validate_inputs(self) -> tuple:
        """Validate all input fields."""
        url = self.url_line.text().strip()
        html_file = self.html_line.text().strip()
        app_name = self.name_line.text().strip()
        version = self.version_line.text().strip()
        icon_path = self.icon_line.text().strip()
        output_dir = self.output_line.text().strip()
        
        # Determine mode
        url_mode = bool(url)
        
        # Validate required fields
        if url_mode:
            # URL mode: only HTML file is optional
            if not app_name:
                return False, "Uygulama adı gereklidir."
            if not output_dir:
                return False, "Çıktı klasörü gereklidir."
        else:
            # Local HTML mode: all fields required except icon
            if not html_file:
                return False, "HTML dosyası gereklidir."
            if not app_name:
                return False, "Uygulama adı gereklidir."
            if not output_dir:
                return False, "Çıktı klasörü gereklidir."
        
        # Validate HTML file exists
        if html_file and not os.path.exists(html_file):
            return False, "HTML dosyası bulunamadı."
        
        # Validate icon is PNG (if provided)
        if icon_path and not icon_path.lower().endswith('.png'):
            return False, "İkon PNG formatında olmalıdır."
        
        # Validate icon exists (if provided)
        if icon_path and not os.path.exists(icon_path):
            return False, "İkon dosyası bulunamadı."
        
        return True, ""
    
    def sanitize_package_name(self, name: str) -> str:
        """Sanitize app name for use in package name."""
        # Remove non-alphanumeric chars
        sanitized = re.sub(r'[^a-zA-Z0-9]', '', name)
        # Lowercase
        sanitized = sanitized.lower()
        # Prefix with 'a' if starts with digit
        if sanitized and sanitized[0].isdigit():
            sanitized = 'a' + sanitized
        # Default if empty
        if not sanitized:
            sanitized = 'app'
        return sanitized
    
    def get_orientation_value(self) -> str:
        """Get Android orientation value from combo box selection."""
        index = self.orientation_combo.currentIndex()
        orientations = ['portrait', 'landscape', 'sensor']
        return orientations[index]
    
    def start_build(self):
        """Start the build process."""
        # Validate inputs
        valid, error = self.validate_inputs()
        if not valid:
            QMessageBox.warning(self, "Eksik Bilgi", error)
            return
        
        # Get values
        url = self.url_line.text().strip()
        html_file = self.html_line.text().strip()
        app_name = self.name_line.text().strip()
        version = self.version_line.text().strip() or "1.0"
        icon_path = self.icon_line.text().strip()
        output_dir = self.output_line.text().strip()
        
        # Clear log and start logging
        self.log_console.clear()
        self.log_console.append(f"[{datetime.now().strftime('%H:%M:%S')}] Build işlemi başlatıldı...")
        self.log_console.append(f"[{datetime.now().strftime('%H:%M:%S')}] Uygulama adı: {app_name}")
        self.log_console.append(f"[{datetime.now().strftime('%H:%M:%S')}] Versiyon: {version}")
        if url:
            self.log_console.append(f"[{datetime.now().strftime('%H:%M:%S')}] URL modu: {url}")
        else:
            self.log_console.append(f"[{datetime.now().strftime('%H:%M:%S')}] Yerel HTML modu: {html_file}")
        if icon_path:
            self.log_console.append(f"[{datetime.now().strftime('%H:%M:%S')}] İkon: {icon_path}")
        else:
            self.log_console.append(f"[{datetime.now().strftime('%H:%M:%S')}] İkon: Varsayılan ikon kullanılacak")
        self.log_console.append(f"[{datetime.now().strftime('%H:%M:%S')}] Çıktı klasörü: {output_dir}")
        self.log_console.append("-" * 50)
        
        # If no icon provided, create a default one
        use_default_icon = False
        temp_icon_dir = None
        if not icon_path:
            use_default_icon = True
            # Create temporary default icon
            temp_icon_dir = os.path.join(output_dir, '.temp_icon')
            os.makedirs(temp_icon_dir, exist_ok=True)
            icon_path = os.path.join(temp_icon_dir, 'default_icon.png')
            create_default_icon(icon_path)
            self.log_console.append(f"[{datetime.now().strftime('%H:%M:%S')}] Varsayılan ikon oluşturuldu.")
        
        # Determine start URL
        if url:
            start_url = url
            if not start_url.startswith('http://') and not start_url.startswith('https://'):
                start_url = 'https://' + start_url
        else:
            start_url = 'file:///android_asset/index.html'
        
        # Sanitize package name
        sanitized_name = self.sanitize_package_name(app_name)
        package_name = f"com.example.{sanitized_name}"
        package_dir = package_name.replace('.', '/')
        
        # Get orientation
        orientation = self.get_orientation_value()
        
        # Create project directory
        project_dir = os.path.join(output_dir, 'android_project')
        
        # Prepare config
        config = {
            'url': url,
            'html_file': html_file,
            'app_name': app_name,
            'version_name': version,
            'icon_path': icon_path,
            'output_dir': output_dir,
            'start_url': start_url,
            'sanitized_name': sanitized_name,
            'package_name': package_name,
            'package_dir': package_dir,
            'orientation': orientation,
            'project_dir': project_dir,
            'use_default_icon': use_default_icon,
            'temp_icon_dir': temp_icon_dir,
        }
        
        # Disable UI during build
        self.start_button.setEnabled(False)
        self.open_folder_button.setEnabled(False)
        self.progress_bar.setValue(0)
        
        # Store output dir for later
        self.output_dir = output_dir
        
        # Start build worker
        self.build_worker = BuildWorker(config)
        self.build_worker.progress.connect(self.on_progress)
        self.build_worker.log.connect(self.on_log)
        self.build_worker.finished.connect(self.on_finished)
        self.build_worker.start()
    
    def on_progress(self, value: int, message: str):
        """Handle progress updates."""
        self.progress_bar.setValue(value)
        if message:
            self.log_console.append(message)
    
    def on_log(self, message: str):
        """Handle log messages."""
        self.log_console.append(message)
        # Auto-scroll to bottom
        scrollbar = self.log_console.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def on_finished(self, success: bool, result: str):
        """Handle build completion."""
        self.start_button.setEnabled(True)
        
        # Clean up temporary icon directory if used
        if self.build_worker and self.build_worker.config.get('use_default_icon'):
            temp_dir = self.build_worker.config.get('temp_icon_dir')
            if temp_dir and os.path.exists(temp_dir):
                try:
                    shutil.rmtree(temp_dir)
                    self.log_console.append(f"[{datetime.now().strftime('%H:%M:%S')}] Geçici ikon klasörü temizlendi.")
                except Exception as e:
                    print(f"Temp cleanup error: {e}")
        
        if success:
            self.progress_bar.setValue(100)
            self.open_folder_button.setEnabled(True)
            QMessageBox.information(self, "Başarılı", "APK başarıyla oluşturuldu!")
            self.log_console.append(f"\n✓ APK oluşturuldu: {result}")
        else:
            QMessageBox.critical(self, "Hata", result)
            self.log_console.append(f"\n✗ Hata: {result}")
    
    def open_output_folder(self):
        """Open output folder using xdg-open."""
        if self.output_dir and os.path.exists(self.output_dir):
            import subprocess
            subprocess.Popen(['xdg-open', self.output_dir])
    
    def save_settings(self):
        """Save current settings to JSON file."""
        settings = {
            'url': self.url_line.text(),
            'html_file': self.html_line.text(),
            'app_name': self.name_line.text(),
            'version': self.version_line.text(),
            'orientation_index': self.orientation_combo.currentIndex(),
            'icon_path': self.icon_line.text(),
            'output_dir': self.output_line.text(),
        }
        
        try:
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Settings save error: {e}")
    
    def load_settings(self):
        """Load settings from JSON file."""
        if not os.path.exists(self.settings_file):
            return
        
        try:
            with open(self.settings_file, 'r', encoding='utf-8') as f:
                settings = json.load(f)
            
            self.url_line.setText(settings.get('url', ''))
            self.html_line.setText(settings.get('html_file', ''))
            self.name_line.setText(settings.get('app_name', ''))
            self.version_line.setText(settings.get('version', ''))
            
            orientation_index = settings.get('orientation_index', 0)
            if 0 <= orientation_index < self.orientation_combo.count():
                self.orientation_combo.setCurrentIndex(orientation_index)
            
            icon_path = settings.get('icon_path', '')
            self.icon_line.setText(icon_path)
            if icon_path and os.path.exists(icon_path):
                self.update_icon_preview(icon_path)
            
            self.output_line.setText(settings.get('output_dir', ''))
            
        except Exception as e:
            print(f"Settings load error: {e}")
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """Handle drag enter event."""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dropEvent(self, event: QDropEvent):
        """Handle drop event."""
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if file_path.lower().endswith(('.html', '.htm')):
                self.html_line.setText(file_path)
            elif file_path.lower().endswith('.png'):
                self.icon_line.setText(file_path)
                self.update_icon_preview(file_path)
        
        event.acceptProposedAction()
    
    def closeEvent(self, event):
        """Handle window close event."""
        self.save_settings()
        event.accept()


def main():
    """Main entry point."""
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    window = WebToAndroidApp()
    window.show()
    
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
