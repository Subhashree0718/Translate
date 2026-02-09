"""
Live Caption Window - Modern overlay for displaying translated captions
Enhanced with smooth animations and better styling
"""
from PyQt5.QtWidgets import QWidget, QLabel, QVBoxLayout, QGraphicsOpacityEffect
from PyQt5.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QFont


class LiveCaptionWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setup_ui()
        self.auto_hide_timer = QTimer()
        self.auto_hide_timer.timeout.connect(self.hide_caption)
        
        # Animation properties
        self.opacity_effect = None
        self.fade_animation = None
        
        # Caption history
        self.caption_history = []
        self.max_history = 5
        
        # Display modes
        self.show_original = True
        self.show_history = False
        
    def setup_ui(self):
        """Setup the modern caption window UI"""
        # Window flags - always on top, frameless, transparent
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        
        # Make background transparent
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        # Layout
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)
        
        # Processing indicator (hidden by default)
        self.processing_label = QLabel("🤖 Understanding...")
        self.processing_label.setAlignment(Qt.AlignCenter)
        self.processing_label.setFont(QFont("Segoe UI", 12))
        self.processing_label.setStyleSheet("""
            QLabel {
                background: rgba(64, 64, 255, 180);
                color: white;
                padding: 8px 16px;
                border-radius: 8px;
                font-weight: normal;
            }
        """)
        self.processing_label.hide()
        layout.addWidget(self.processing_label)
        
        # Original text label (optional, shown above translation)
        self.original_label = QLabel()
        self.original_label.setAlignment(Qt.AlignCenter)
        self.original_label.setWordWrap(True)
        self.original_label.setFont(QFont("Segoe UI", 14))
        self.original_label.setStyleSheet("""
            QLabel {
                background: rgba(80, 80, 80, 160);
                color: #cccccc;
                padding: 10px 20px;
                border-radius: 8px;
                font-weight: normal;
            }
        """)
        self.original_label.hide()
        layout.addWidget(self.original_label)
        
        # Caption label with modern styling (main translation)
        self.caption_label = QLabel()
        self.caption_label.setAlignment(Qt.AlignCenter)
        self.caption_label.setWordWrap(True)
        self.caption_label.setFont(QFont("Segoe UI", 18, QFont.Bold))
        
        # Modern subtitle styling with gradient and shadow effect
        self.caption_label.setStyleSheet("""
            QLabel {
                background: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(20, 20, 20, 220),
                    stop:1 rgba(10, 10, 10, 220)
                );
                color: white;
                padding: 20px 30px;
                border-radius: 12px;
                border: 2px solid rgba(255, 255, 255, 30);
                font-weight: bold;
            }
        """)
        
        layout.addWidget(self.caption_label)
        self.setLayout(layout)
        
        # Add opacity effect for fade animations (after label is added to layout)
        self.opacity_effect = QGraphicsOpacityEffect()
        self.opacity_effect.setOpacity(1.0)
        self.caption_label.setGraphicsEffect(self.opacity_effect)
        
        # Position at bottom center of screen
        self.position_window()
    
    def show_processing(self):
        """Show processing indicator while AI is thinking"""
        self.processing_label.show()
        self.adjustSize()
        if not self.isVisible():
            self.show()
    
    def hide_processing(self):
        """Hide processing indicator"""
        self.processing_label.hide()
        self.adjustSize()
        
    def position_window(self):
        """Position the window at bottom center of screen"""
        from PyQt5.QtWidgets import QApplication
        screen = QApplication.primaryScreen().geometry()
        
        # Set size (70% of screen width for better readability)
        width = int(screen.width() * 0.7)
        self.setMaximumWidth(width)
        
        # Position at bottom center (80% down, higher to avoid taskbar)
        x = (screen.width() - width) // 2
        y = int(screen.height() * 0.80)  # Changed from 0.88 to 0.80 to be more visible
        
        self.move(x, y)
    
    def show_caption(self, text, duration=5000, fade_in=True, original_text=None):
        """
        Show caption text with optional fade-in animation
        
        Args:
            text: Caption text to display (translated)
            duration: How long to show caption in milliseconds (0 = indefinite)
            fade_in: Enable fade-in animation
            original_text: Optional original text to show above translation
        """
        # Hide processing indicator
        self.hide_processing()
        
        # Show original text if provided and enabled
        if original_text and self.show_original:
            self.original_label.setText(original_text)
            self.original_label.show()
        else:
            self.original_label.hide()
        
        # Show main translated caption
        self.caption_label.setText(text)
        self.caption_label.adjustSize()
        
        # Add to history
        self._add_to_history(text, original_text)
        
        self.adjustSize()
        
        # Ensure opacity effect exists
        if not self.opacity_effect:
            self.opacity_effect = QGraphicsOpacityEffect()
            self.caption_label.setGraphicsEffect(self.opacity_effect)
        
        if fade_in:
            # Start with opacity 0 for fade-in effect
            self.opacity_effect.setOpacity(0.0)
            self.show()
            self.fade_in()
        else:
            self.opacity_effect.setOpacity(1.0)
            self.show()
        
        # Auto-hide after duration
        if duration > 0:
            self.auto_hide_timer.start(duration)
    
    def hide_caption(self, fade_out=True):
        """
        Hide the caption with optional fade-out animation
        
        Args:
            fade_out: Enable fade-out animation
        """
        self.auto_hide_timer.stop()
        
        if fade_out:
            self.fade_out()
        else:
            self.hide()
    
    def update_caption(self, text):
        """
        Update caption text without hiding
        
        Args:
            text: New caption text
        """
        # Only update if text has changed
        if self.caption_label.text() != text:
            self.caption_label.setText(text)
            self.caption_label.adjustSize()
            self.adjustSize()
            
            # Reset auto-hide timer if active
            if self.auto_hide_timer.isActive():
                self.auto_hide_timer.stop()
                self.auto_hide_timer.start(5000)
            
            # Ensure visible with fade-in if not already shown
            if not self.isVisible():
                self.show_caption(text, duration=0, fade_in=True)
    
    def fade_in(self):
        """Animate fade-in effect"""
        # Ensure opacity effect exists
        if not self.opacity_effect:
            self.opacity_effect = QGraphicsOpacityEffect()
            self.caption_label.setGraphicsEffect(self.opacity_effect)
        
        if self.fade_animation:
            self.fade_animation.stop()
        
        self.fade_animation = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.fade_animation.setDuration(300)  # 300ms fade
        self.fade_animation.setStartValue(0.0)
        self.fade_animation.setEndValue(1.0)
        self.fade_animation.setEasingCurve(QEasingCurve.InOutQuad)
        self.fade_animation.start()
    
    def fade_out(self):
        """Animate fade-out effect"""
        # Ensure opacity effect exists
        if not self.opacity_effect:
            # If no opacity effect, just hide directly
            self.hide()
            return
        
        if self.fade_animation:
            self.fade_animation.stop()
        
        self.fade_animation = QPropertyAnimation(self.opacity_effect, b"opacity")
        self.fade_animation.setDuration(300)  # 300ms fade
        self.fade_animation.setStartValue(1.0)
        self.fade_animation.setEndValue(0.0)
        self.fade_animation.setEasingCurve(QEasingCurve.InOutQuad)
        self.fade_animation.finished.connect(self.hide)
        self.fade_animation.start()
    
    def set_font_size(self, size):
        """
        Change caption font size
        
        Args:
            size: Font size in points
        """
        font = self.caption_label.font()
        font.setPointSize(size)
        self.caption_label.setFont(font)
    
    def set_background_opacity(self, opacity):
        """
        Change background opacity (0-255)
        
        Args:
            opacity: Background opacity level
        """
        # Update stylesheet with new opacity
        self.caption_label.setStyleSheet(f"""
            QLabel {{
                background: qlineargradient(
                    x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(20, 20, 20, {opacity}),
                    stop:1 rgba(10, 10, 10, {opacity})
                );
                color: white;
                padding: 20px 30px;
                border-radius: 12px;
                border: 2px solid rgba(255, 255, 255, 30);
                font-weight: bold;
            }}
        """)
    
    def set_show_original(self, show):
        """Toggle display of original text above translation"""
        self.show_original = show
    
    def _add_to_history(self, translated, original=None):
        """Add caption to history"""
        entry = {'translated': translated, 'original': original}
        self.caption_history.append(entry)
        
        # Keep only recent items
        if len(self.caption_history) > self.max_history:
            self.caption_history.pop(0)
