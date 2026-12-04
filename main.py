import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLabel, QPushButton, QFileDialog, QMessageBox, QProgressBar,
                             QTextEdit, QLineEdit, QRadioButton, QButtonGroup, QGroupBox, QCheckBox,
                             QGridLayout, QFrame, QComboBox, QScrollArea, QDialog, QSizePolicy,
                             QMenuBar, QMenu, QAction, QTabWidget, QSystemTrayIcon, QDialogButtonBox,
                             QTableWidget, QTableWidgetItem, QHeaderView, QTreeWidget, QTreeWidgetItem,
                             QSplitter, QTextBrowser)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer, QByteArray, QMetaObject, Q_ARG, pyqtSlot, QUrl, QPoint
from PyQt5.QtGui import QFont, QPixmap, QClipboard, QImage, QIcon
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
import threading
import os
import time
from PIL import Image
import io
import platform
import re
import json

try:
    if platform.system() == "Windows":
        import winsound
        SOUND_AVAILABLE = True
        try:
            import win32com.client
            TTS_AVAILABLE = True
        except ImportError:
            TTS_AVAILABLE = False
    else:
        SOUND_AVAILABLE = False
        TTS_AVAILABLE = False
except:
    SOUND_AVAILABLE = False
    TTS_AVAILABLE = False

from cracker import zip_cracker, rar_cracker, sevenz_cracker, office_cracker, pdf_cracker, hashcat_engine, john_engine, ai_predictor
from utils import password_analyzer, progress_manager, file_utils, config_manager, batch_manager
from utils.batch_manager import BatchFileManager
from cracker.advanced_engine import AdvancedCracker
from crack_window import CrackWindow, CrackWindowManager
from utils.guide_manager import GuideManager, GuideStep
from personalization_dialog import PersonalizationDialog



class SuperCrackerApp(QMainWindow):
    log_signal = pyqtSignal(str, str)

    def wheelEvent(self, event):
        try:
            if event.modifiers() & Qt.ControlModifier:
                delta = event.angleDelta().y()
                if delta > 0:
                    self._change_ui_scale(0.05)
                elif delta < 0:
                    self._change_ui_scale(-0.05)
                event.accept()
                return
        except Exception:
            pass

        super().wheelEvent(event)
    
    def keyPressEvent(self, event):
        if event.modifiers() & Qt.ControlModifier:
            key = event.key()
            
            if key == Qt.Key_O:
                if hasattr(self, 'select_file_btn') and self.select_file_btn.isEnabled():
                    self.select_file()
                    event.accept()
                    return
            
            elif key == Qt.Key_S:
                if hasattr(self, 'save_btn') and self.save_btn.isEnabled():
                    self.save_progress()
                    event.accept()
                    return
            
            elif key == Qt.Key_L:
                if hasattr(self, 'load_btn') and self.load_btn.isEnabled():
                    self.load_progress()
                    event.accept()
                    return
            
            elif key == Qt.Key_R:
                if hasattr(self, 'start_btn') and self.start_btn.isEnabled():
                    self.start_crack()
                    event.accept()
                    return
            
            elif key == Qt.Key_P:
                if hasattr(self, 'pause_btn') and self.pause_btn.isEnabled():
                    if hasattr(self, 'is_running') and self.is_running:
                        if hasattr(self, 'toggle_pause'):
                            self.toggle_pause()
                        event.accept()
                        return
            
            elif key == Qt.Key_Q:
                if hasattr(self, 'stop_btn') and self.stop_btn.isEnabled():
                    if hasattr(self, 'stop_crack'):
                        self.stop_crack()
                    event.accept()
                    return
            
            elif key == Qt.Key_E:
                if hasattr(self, 'export_btn') and self.export_btn.isEnabled():
                    self.export_result()
                    event.accept()
                    return
            
            elif key == Qt.Key_H:
                self.show_documentation()
                event.accept()
                return
            
            elif key == Qt.Key_N:
                self.file_path = None
                if hasattr(self, 'file_label'):
                    self.file_label.setText("未选择文件")
                if hasattr(self, 'result_text'):
                    self.result_text.clear()
                self.log("已重置文件选择", "INFO")
                event.accept()
                return

            elif key in (Qt.Key_Equal, Qt.Key_Plus):
                self._change_ui_scale(0.05)
                event.accept()
                return

            elif key in (Qt.Key_Minus, Qt.Key_Underscore):
                self._change_ui_scale(-0.05)
                event.accept()
                return

            elif key in (Qt.Key_0, Qt.Key_ParenRight):
                self._animate_ui_scale_to(1.0, duration_ms=140)
                event.accept()
                return

        elif event.key() == Qt.Key_Escape:
            if hasattr(self, 'is_running') and self.is_running:
                reply = QMessageBox.question(
                    self, "确认", "破解正在进行中，确定要停止吗？",
                    QMessageBox.Yes | QMessageBox.No
                )
                if reply == QMessageBox.Yes:
                    if hasattr(self, 'stop_crack'):
                        self.stop_crack()
            event.accept()
            return
        
        super().keyPressEvent(event)

    def update_scroll_hint(self):
        if not hasattr(self, 'main_scroll_area') or self.main_scroll_area is None:
            return
        if not hasattr(self, 'scroll_hint_label') or self.scroll_hint_label is None:
            return

        vbar = self.main_scroll_area.verticalScrollBar()
        hbar = self.main_scroll_area.horizontalScrollBar()

        self.scroll_hint_label.setVisible(False)

    def _apply_ui_scale(self):
        try:
            scale = float(self.ui_scale)

            def px(v, min_v=1):
                return max(min_v, int(round(v * scale)))

            base_size = 10.0
            scaled_size = max(8.0, min(15.0, base_size * scale))
            app_font = QFont('Microsoft YaHei')
            app_font.setPointSizeF(scaled_size)
            QApplication.instance().setFont(app_font)

            for layout in self.findChildren(QVBoxLayout) + self.findChildren(QHBoxLayout) + self.findChildren(QGridLayout):
                try:
                    if not layout.property('_base_spacing_set'):
                        layout.setProperty('_base_spacing', max(0, layout.spacing()))
                        layout.setProperty('_base_spacing_set', True)
                    base_spacing = int(layout.property('_base_spacing') or 0)
                    layout.setSpacing(px(base_spacing, 0))

                    if not layout.property('_base_margins_set'):
                        m = layout.contentsMargins()
                        layout.setProperty('_base_left', m.left())
                        layout.setProperty('_base_top', m.top())
                        layout.setProperty('_base_right', m.right())
                        layout.setProperty('_base_bottom', m.bottom())
                        layout.setProperty('_base_margins_set', True)

                    l = int(layout.property('_base_left') or 0)
                    t = int(layout.property('_base_top') or 0)
                    r = int(layout.property('_base_right') or 0)
                    b = int(layout.property('_base_bottom') or 0)
                    layout.setContentsMargins(px(l, 0), px(t, 0), px(r, 0), px(b, 0))
                except Exception:
                    pass

            for widget in self.findChildren(QWidget):
                try:
                    if widget.minimumHeight() > 0 and widget.minimumHeight() == widget.maximumHeight():
                        if not widget.property('_base_fixed_h_set'):
                            widget.setProperty('_base_fixed_h', int(widget.minimumHeight()))
                            widget.setProperty('_base_fixed_h_set', True)
                        base_h = int(widget.property('_base_fixed_h') or 0)
                        if base_h > 0:
                            widget.setFixedHeight(px(base_h, 16))

                    if widget.minimumWidth() > 0 and widget.minimumWidth() == widget.maximumWidth():
                        if not widget.property('_base_fixed_w_set'):
                            widget.setProperty('_base_fixed_w', int(widget.minimumWidth()))
                            widget.setProperty('_base_fixed_w_set', True)
                        base_w = int(widget.property('_base_fixed_w') or 0)
                        if base_w > 0:
                            widget.setFixedWidth(px(base_w, 24))
                except Exception:
                    pass

            if hasattr(self, 'result_text') and self.result_text:
                if not self.result_text.property('_base_min_h_set'):
                    self.result_text.setProperty('_base_min_h', max(120, self.result_text.minimumHeight()))
                    self.result_text.setProperty('_base_min_h_set', True)
                self.result_text.setMinimumHeight(px(int(self.result_text.property('_base_min_h') or 200), 120))

            if hasattr(self, 'log_text') and self.log_text:
                if not self.log_text.property('_base_min_h_set'):
                    self.log_text.setProperty('_base_min_h', max(120, self.log_text.minimumHeight()))
                    self.log_text.setProperty('_base_min_h_set', True)
                self.log_text.setMinimumHeight(px(int(self.log_text.property('_base_min_h') or 200), 120))

            if hasattr(self, 'main_vertical_splitter') and self.main_vertical_splitter:
                self.main_vertical_splitter.setHandleWidth(px(8, 4))

            self.updateGeometry()
            self.update_scroll_hint()
        except Exception:
            pass

    def _save_ui_scale(self):
        try:
            if isinstance(self.config, dict):
                self.config['ui_scale'] = round(float(self.ui_scale), 2)
                config_manager.save_config(self.config)
        except Exception:
            pass

    def _animate_ui_scale_to(self, target_scale: float, duration_ms: int = 120):
        try:
            target = max(0.8, min(2.5, float(target_scale)))
            start = float(self.ui_scale)
            if abs(target - start) < 1e-6:
                return

            steps = max(4, min(12, int(duration_ms / 15)))
            delta = (target - start) / steps

            if hasattr(self, '_scale_anim_timer') and self._scale_anim_timer:
                self._scale_anim_timer.stop()

            self._scale_anim_current_step = 0
            self._scale_anim_steps = steps
            self._scale_anim_target = target

            self._scale_anim_timer = QTimer(self)
            self._scale_anim_timer.setInterval(max(10, int(duration_ms / steps)))

            def _tick():
                try:
                    self._scale_anim_current_step += 1
                    if self._scale_anim_current_step >= self._scale_anim_steps:
                        self.ui_scale = self._scale_anim_target
                        self._apply_ui_scale()
                        self._save_ui_scale()
                        self.statusBar().showMessage(f"界面缩放：{int(self.ui_scale * 100)}%", 1200)
                        self._scale_anim_timer.stop()
                        return

                    self.ui_scale = float(self.ui_scale) + delta
                    self._apply_ui_scale()
                except Exception:
                    try:
                        self._scale_anim_timer.stop()
                    except Exception:
                        pass

            self._scale_anim_timer.timeout.connect(_tick)
            self._scale_anim_timer.start()
        except Exception:
            pass

    def _change_ui_scale(self, delta: float):
        try:
            new_scale = max(0.8, min(2.5, float(self.ui_scale) + float(delta)))
            if abs(new_scale - float(self.ui_scale)) < 1e-6:
                return
            self._animate_ui_scale_to(new_scale, duration_ms=130)
        except Exception:
            pass

    def __init__(self):
        super().__init__()
        self.log_signal.connect(self._append_log_safe)
        self.language = 'zh'
        self.texts = {
            'title': {'zh': '压缩包密码恢复工具 v1.1.3', 'en': 'Super Password Cracker v1.1.3'},
            'author': {'zh': '愿你在平凡生活里，也能找到自己的光', 'en': 'A time will come to ride the wind and cleave the waves; I\'ll set my cloud-like sail to cross the sea which raves.'},
            'copyright': {'zh': '© 2026 压缩包密码恢复工具. All rights reserved.',
                          'en': '© 2025 Super Password Cracker. All rights reserved.\nFor study and research only. Do not use for illegal purposes.'},
            'select_file': {'zh': '选择加密文件', 'en': 'Select File'},
            'analyze_file': {'zh': '分析文件', 'en': 'Analyze'},
            'mode': {'zh': '破解模式', 'en': 'Crack Mode'},
            'brute': {'zh': '暴力破解', 'en': 'Brute-force'},
            'dict': {'zh': '字典破解', 'en': 'Dictionary'},
            'ai': {'zh': 'AI智能破解', 'en': 'AI Smart Crack'},
            'hybrid': {'zh': '混合破解', 'en': 'Hybrid Crack'},
            'gpu': {'zh': 'GPU加速破解', 'en': 'GPU Accelerated'},
            'min_len': {'zh': '最小密码长度:', 'en': 'Min Length:'},
            'max_len': {'zh': '最大密码长度:', 'en': 'Max Length:'},
            'charset': {'zh': '字符集:', 'en': 'Charset:'},
            'dict_file': {'zh': '字典文件:', 'en': 'Dictionary File:'},
            'import_dict': {'zh': '导入字典', 'en': 'Import'},
            'progress': {'zh': '进度与状态', 'en': 'Progress & Status'},
            'start_crack': {'zh': '开始破解', 'en': 'Start'},
            'pause': {'zh': '暂停', 'en': 'Pause'},
            'stop': {'zh': '停止', 'en': 'Stop'},
            'save': {'zh': '保存进度', 'en': 'Save'},
            'load': {'zh': '加载进度', 'en': 'Load'},
            'export': {'zh': '导出结果', 'en': 'Export'},
            'result': {'zh': '破解结果与分析', 'en': 'Result & Analysis'},
            'copy_pwd': {'zh': '复制密码', 'en': 'Copy'},
            'analyze_pwd': {'zh': '分析密码', 'en': 'Analyze'},
            'log': {'zh': '日志', 'en': 'Log'},
            'log_search': {'zh': '日志搜索:', 'en': 'Log Search:'},
            'search': {'zh': '搜索', 'en': 'Search'},
            'reset': {'zh': '重置', 'en': 'Reset'},
            'waiting': {'zh': '等待开始...', 'en': 'Waiting...'},
            'about': {'zh': '关于', 'en': 'About'},
            'announcement': {'zh': '公告', 'en': 'Announcement'},
            'help': {'zh': '帮助', 'en': 'Help'},
        }
        
        self.setWindowTitle("压缩包密码恢复工具")
        
        if os.path.exists("icon.ico"):
            self.setWindowIcon(QIcon("icon.ico"))
        elif os.path.exists("assets/icon.ico"):
            self.setWindowIcon(QIcon("assets/icon.ico"))
        
        self.apply_modern_style()

        self.file_path = None
        self.selected_files = []
        self.volume_mode_enabled = False
        self.volume_files = []
        self.volume_entry_file = None
        self.file_type = None
        self.progress = 0
        self.found_password = None
        self.cracker_thread = None
        self.is_running = False
        self.is_paused = False
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.progress_data = None
        self.resume_from_loaded_progress = False

        self.config = config_manager.load_config()

        try:
            has_saved_scale = isinstance(self.config, dict) and ('ui_scale' in self.config)
            if has_saved_scale:
                saved_scale = self.config.get('ui_scale', 1.0)
                self.ui_scale = max(0.8, min(2.5, float(saved_scale)))
            else:
                self.ui_scale = self._get_recommended_ui_scale()
        except Exception:
            self.ui_scale = 1.0

        self.load_personalization_config()
        
        self._auto_resize_window()

        self.advanced_cracker = AdvancedCracker()
        
        self.crack_window_manager = CrackWindowManager(self)

        self.batch_manager = BatchFileManager()
        
        
        self.log_history = []
        self.log_filtered = False
        
        self.auto_save_timer = QTimer()
        self.auto_save_timer.timeout.connect(self._auto_save_progress)
        self.last_auto_save_time = 0

        self._pending_window_creation = None
        
        self.gpu_accelerator = None
        
        self.tray_icon = None

        self.setAcceptDrops(True)

        self.init_ui()
        self.init_menu_bar()

        self._apply_ui_scale()
        
                
        self.resizeEvent = self._on_window_resize
        
        self.init_system_tray()
        
        
        if not TTS_AVAILABLE:
            print("[提示] 语音提示功能不可用，请安装 pywin32: pip install pywin32")
        else:
            print("[提示] 语音提示功能已启用")
            self.log("语音提示功能已启用", "SUCCESS")
        status_bar = self.statusBar()
        status_bar.setStyleSheet("""
            QStatusBar {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1e1b2e, stop:1 #0f1a2d);
                border-top: 2px solid #23466f;
                color: #e9f2ff;
                font-size: 10pt;
                padding: 4px;
                font-weight: bold;
            }
        """)
        self.default_status_message = "就绪 | v1.1.3 | 稳定高效，专注每一次密码恢复任务。"
        self._status_restore_timer = QTimer(self)
        self._status_restore_timer.setSingleShot(True)
        self._status_restore_timer.timeout.connect(self._restore_default_status)

        self.status_left_label = QLabel("状态")
        self.status_left_label.setObjectName("status_left_label")
        self.status_left_label.setStyleSheet("""
            QLabel {
                color: #9be7ff;
                padding: 0 8px;
                font-weight: bold;
            }
        """)
        status_bar.addPermanentWidget(self.status_left_label, 0)

        self.status_message_label = QLabel(self.default_status_message)
        self.status_message_label.setObjectName("status_message_label")
        self.status_message_label.setStyleSheet("""
            QLabel {
                color: #dcecff;
                padding: 0 10px;
                font-weight: bold;
            }
        """)
        status_bar.addPermanentWidget(self.status_message_label, 1)

        self.status_right_label = QLabel("v1.1.3 ")
        self.status_right_label.setObjectName("status_right_label")
        self.status_right_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.status_right_label.setStyleSheet("""
            QLabel {
                color: #c4b5fd;
                padding: 0 8px;
                font-weight: 600;
            }
        """)
        status_bar.addPermanentWidget(self.status_right_label, 0)
        self._status_message = self.default_status_message
    
    def _restore_default_status(self):
        try:
            self._status_message = self.default_status_message
            if hasattr(self, 'status_left_label'):
                self.status_left_label.setText('状态')
            if hasattr(self, 'status_message_label'):
                self.status_message_label.setText(self.default_status_message)
            if hasattr(self, 'status_right_label'):
                self.status_right_label.setText('v1.1.3 ')
        except Exception:
            pass

    def _refresh_status_right_label(self):
        try:
            if hasattr(self, 'status_right_label'):
                self.status_right_label.setText('v1.1.3')
        except Exception:
            pass

    def update_status(self, message, duration=4000, return_to_default=True):
        try:
            self._status_message = message
            if hasattr(self, 'status_left_label'):
                self.status_left_label.setText('提示')
            if hasattr(self, 'status_message_label'):
                self.status_message_label.setText(message)
            self._refresh_status_right_label()
            self.statusBar().showMessage(message, 0)
            if return_to_default:
                self._status_restore_timer.start(max(200, int(duration)))
        except Exception:
            pass
        
    def set_status_message(self, message):
        try:
            self._status_message = message
            if hasattr(self, 'status_message_label'):
                self.status_message_label.setText(message)
        except Exception:
            pass
    
    def _get_recommended_ui_scale(self):
        try:
            from PyQt5.QtWidgets import QApplication
            screen = QApplication.primaryScreen()
            if not screen:
                return 1.0

            geo = screen.availableGeometry()
            w = int(geo.width())
            h = int(geo.height())
            dpi = float(screen.logicalDotsPerInch() or 96.0)

            if w >= 3000 or h >= 1800:
                return 1.20
            if w >= 2560 or h >= 1440:
                return 1.15 if dpi >= 110 else 1.12
            if dpi >= 120:
                return 1.10
            return 1.0
        except Exception:
            return 1.0

    def _auto_resize_window(self):
        from PyQt5.QtWidgets import QApplication

        screen = QApplication.primaryScreen()
        if not screen:
            self.resize(1200, 860)
            return

        screen_geometry = screen.availableGeometry()
        screen_width = screen_geometry.width()
        screen_height = screen_geometry.height()

        custom_width = self.config.get('window_width') if isinstance(self.config, dict) else None
        custom_height = self.config.get('window_height') if isinstance(self.config, dict) else None

        if custom_width and custom_height:
            safe_w = int(custom_width)
            safe_h = int(custom_height)
            if safe_w <= 0 or safe_h <= 0 or safe_w > screen_width * 2 or safe_h > screen_height * 2:
                custom_width = None
                custom_height = None
            else:
                window_width = min(safe_w, screen_width - 40)
                window_height = min(safe_h, screen_height - 60)
        if not (custom_width and custom_height):
            if screen_width >= 3000 or screen_height >= 1800:
                window_width = 1360
                window_height = 900
            elif screen_width >= 2560 or screen_height >= 1440:
                window_width = 1240
                window_height = 860
            else:
                window_width = 980
                window_height = 760

        window_width = max(900, min(window_width, screen_width - 20))
        window_height = max(620, min(window_height, screen_height - 40))

        self.resize(window_width, window_height)

        try:
            if hasattr(self, 'main_vertical_splitter') and self.main_vertical_splitter:
                self.main_vertical_splitter.setSizes([int(window_height * 0.55), int(window_height * 0.45)])
        except Exception:
            pass

        frame_geometry = self.frameGeometry()
        center_point = screen_geometry.center()
        frame_geometry.moveCenter(center_point)
        self.move(frame_geometry.topLeft())

        if isinstance(self.config, dict):
            self.config['window_width'] = window_width
            self.config['window_height'] = window_height
            self.config['ui_scale'] = round(float(self.ui_scale), 2)
            config_manager.save_config(self.config)
    
    def _on_window_resize(self, event):
        super().resizeEvent(event)

        try:
            self.update_scroll_hint()
        except Exception:
            pass
        
        size = self.size()
        self.config['window_width'] = size.width()
        self.config['window_height'] = size.height()
        if not hasattr(self, '_resize_timer'):
            self._resize_timer = QTimer(self)
            self._resize_timer.setSingleShot(True)
            self._resize_timer.timeout.connect(lambda: config_manager.save_config(self.config))
        self._resize_timer.stop()
        self._resize_timer.start(500)
    
    def _save_main_splitter_sizes(self, pos=None, index=None):
        try:
            if not hasattr(self, 'main_vertical_splitter') or self.main_vertical_splitter is None:
                return
            sizes = self.main_vertical_splitter.sizes()
            if isinstance(sizes, list) and len(sizes) == 2:
                self.config['main_splitter_sizes'] = [int(sizes[0]), int(sizes[1])]
                config_manager.save_config(self.config)
        except Exception:
            pass

    def apply_modern_style(self):
        self.theme_palette = {
            'bg_top': '#07111f',
            'bg_bottom': '#0d1a2f',
            'card': 'rgba(10, 18, 34, 0.94)',
            'border': '#23466f',
            'title': '#d7e6ff',
            'text': '#eef5ff',
            'muted': '#93b4da',
            'accent': '#4b8bff',
            'accent2': '#7c5cff',
        }
        self.ui_card_css = "background: rgba(10, 18, 34, 0.94); border: 1px solid #23466f; border-radius: 12px;"
        self.ui_card_css_alt = "background: rgba(12, 22, 40, 0.96); border: 1px solid #2a4f82; border-radius: 12px;"
        self.ui_title_css = "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #2b63c8, stop:1 #5d6cff); color: #f5faff; border-radius: 6px;"
        self.ui_title_css_alt = "background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #3b82f6, stop:1 #7c5cff); color: #f5faff; border-radius: 6px;"
        self.ui_subtitle_css = "color: #d7e6ff; font-weight: bold;"
        self.ui_text_css = "color: #eef5ff;"
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #07111f, stop:1 #0d1a2f);
            }
            
            QGroupBox {
                font-weight: bold;
                font-size: 10pt;
                color: #d7e6ff;
                border: 1px solid #23466f;
                border-radius: 12px;
                margin-top: 8px;
                padding-top: 14px;
                background: rgba(10, 18, 34, 0.94);
            }
            
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 18px;
                padding: 0 12px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #2b63c8, stop:1 #5d6cff);
                color: #f5faff;
                border-radius: 6px;
                font-weight: bold;
            }
            
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2b63c8, stop:1 #1f4e8f);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 20px;
                font-weight: bold;
                font-size: 10pt;
                min-height: 36px;
            }
            
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #4b8bff, stop:1 #2b63c8);
                border: 1px solid #7fb1ff;
            }
            
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1f4e8f, stop:1 #17345f);
            }
            
            QPushButton:disabled {
                background-color: #20314f;
                color: #7a8ca8;
                border: 1px solid #2b4064;
            }
            
            QLineEdit, QComboBox {
                border: 1px solid #23466f;
                border-radius: 6px;
                padding: 3px 8px;
                background-color: #0b1627;
                color: #eef5ff;
                font-size: 10pt;
                font-weight: 500;
                selection-background-color: #2b63c8;
                selection-color: white;
            }
            
            QLineEdit:focus, QComboBox:focus {
                border: 1px solid #7fb1ff;
                background-color: #13243d;
                color: #ffffff;
            }
            
            QLineEdit::placeholder {
                color: #8aa4c8;
            }
            
            QComboBox::drop-down {
                border: none;
                width: 32px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2b63c8, stop:1 #1f4e8f);
                border-radius: 0 8px 8px 0;
            }
            
            QComboBox::drop-down:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #4b8bff, stop:1 #2b63c8);
            }
            
            QComboBox QAbstractItemView {
                border: 1px solid #2a4f82;
                border-radius: 8px;
                background: #0f1a2d;
                selection-background-color: #2f6fd6;
                selection-color: white;
                padding: 4px;
                outline: none;
            }
            QComboBox QAbstractItemView::item {
                padding: 10px 14px;
                min-height: 32px;
                border: none;
                color: #eef5ff;
                border-radius: 4px;
            }
            QComboBox QAbstractItemView::item:hover {
                background-color: #183055;
            }
            QComboBox QAbstractItemView::item:selected {
                background-color: #2f6fd6;
                color: white;
            }
            
            QRadioButton {
                font-size: 10pt;
                color: #e9f2ff;
                spacing: 10px;
            }
            
            QRadioButton::indicator {
                width: 20px;
                height: 20px;
                border-radius: 10px;
                border: 2px solid #2f6fd6;
                background: #0f1a2d;
            }
            
            QRadioButton::indicator:checked {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #5ca0ff, stop:1 #2f6fd6);
                border: 2px solid #8cbcff;
            }
            
            QProgressBar {
                border: 1px solid #2a4f82;
                border-radius: 10px;
                text-align: center;
                font-weight: bold;
                color: #eef5ff;
                background: #0f1a2d;
                height: 32px;
            }
            
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #2f6fd6, stop:0.5 #4a88ff, stop:1 #78aaff);
                border-radius: 8px;
            }
            
            QTextEdit {
                border: 1px solid #2a4f82;
                border-radius: 10px;
                background: #0f1a2d;
                color: #eef5ff;
                padding: 12px;
                font-family: 'Consolas', 'Courier New', monospace;
                selection-background-color: #2f6fd6;
                selection-color: white;
            }
            
            QTextEdit:focus {
                border: 1px solid #6aa2ff;
                background: #13243d;
            }
            
            QLabel {
                color: #e9f2ff;
                font-size: 10pt;
            }
            
            QMessageBox {
                background-color: #1a2332;
            }
            QMessageBox QLabel {
                color: #e9f2ff;
                font-size: 10pt;
            }
            QMessageBox QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2b63c8, stop:1 #1f4e8f);
                color: white;
                border: none;
                border-radius: 6px;
                padding: 6px 16px;
                font-weight: bold;
                font-size: 10pt;
                min-height: 28px;
            }
            QMessageBox QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #4b8bff, stop:1 #2b63c8);
            }
        """)

    def init_ui(self):
        central_widget = QWidget()
        central_widget.setStyleSheet("""
            QWidget {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #0f1419, stop:1 #1a1f2e);
            }
        """)
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        
        main_layout.setContentsMargins(4, 2, 4, 3)
        
        center_widget = QWidget()
        center_widget.setStyleSheet("""
            QWidget {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #0e1622, stop:1 #131d2d);
            }
        """)
        center_widget.setMaximumWidth(16777215)
        center_layout = QVBoxLayout()
        center_layout.setSpacing(3)
        center_layout.setContentsMargins(3, 3, 3, 4)
        center_layout.setSizeConstraint(QVBoxLayout.SetMinimumSize)
        center_widget.setLayout(center_layout)
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setStyleSheet("""
            QScrollArea {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #0f1419, stop:1 #1a1f2e);
                border: none;
            }
            QScrollBar:vertical {
                background: #1a1f2e;
                width: 12px;
                border-radius: 6px;
                margin: 0;
            }
            QScrollBar::handle:vertical {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #2f6fd6, stop:1 #4b8bff);
                border-radius: 6px;
                min-height: 30px;
            }
            QScrollBar::handle:vertical:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #4b8bff, stop:1 #6aa2ff);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar:horizontal {
                background: #1a1f2e;
                height: 12px;
                border-radius: 6px;
                margin: 0;
            }
            QScrollBar::handle:horizontal {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2f6fd6, stop:1 #8b5cf6);
                border-radius: 6px;
                min-width: 30px;
            }
            QScrollBar::handle:horizontal:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #8b5cf6, stop:1 #6aa2ff);
            }
            QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
                width: 0px;
            }
        """)
        self.scalable_wrapper = None
        scroll_area.setWidget(center_widget)

        QTimer.singleShot(0, lambda: self.update_scroll_hint())
        
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        
        self.main_scroll_area = scroll_area
        
        self.scroll_hint_label = QLabel("提示：内容超出显示范围，请使用鼠标滚轮或拖动滚动条查看完整内容。")
        self.scroll_hint_label.setStyleSheet("""
            QLabel {
                background-color: rgba(47, 111, 214, 0.12);
                color: #d7e6ff;
                border: 1px solid #2f6fd6;
                border-radius: 4px;
                padding: 3px 8px;
                margin: 2px 0;
                font-size: 8pt;
                text-align: center;
            }
        """)
        self.scroll_hint_label.setAlignment(Qt.AlignCenter)
        self.scroll_hint_label.setVisible(False)
        
        scroll_container = QWidget()
        scroll_container.setStyleSheet("""
            QWidget {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #0f1419, stop:1 #1a1f2e);
            }
        """)
        scroll_layout = QVBoxLayout(scroll_container)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.setSpacing(0)
        scroll_layout.addWidget(self.scroll_hint_label, 0, Qt.AlignHCenter)
        scroll_layout.addWidget(scroll_area, 1)
        
        main_layout.addWidget(scroll_container)
        
        header_widget = QWidget()
        header_widget.setStyleSheet(f"""
            QWidget {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #16243a, stop:0.5 #1b2d49, stop:1 #16243a);
                border: 1px solid #274162;
                border-radius: 14px;
            }}
        """)
        header_layout = QVBoxLayout()
        header_layout.setSpacing(1)
        header_layout.setContentsMargins(10, 4, 10, 3)
        header_widget.setLayout(header_layout)
        
        title_label = QLabel(self.texts['title'][self.language])
        title_label.setObjectName("title_label")
        title_label.setFont(QFont('Microsoft YaHei', 18, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("""
            QLabel {
                color: #eff6ff;
                padding: 6px 10px;
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1d4ed8, stop:1 #2563eb);
                border-radius: 10px;
                font-weight: bold;
                letter-spacing: 1px;
            }
        """)
        header_layout.addWidget(title_label)
        self.title_label = title_label
        
        personalized_slogan = self.get_personalized_slogan()
        author_label = QLabel(personalized_slogan)
        author_label.setObjectName("author_label")
        author_label.setFont(QFont('Microsoft YaHei', 10, QFont.Medium))
        author_label.setAlignment(Qt.AlignCenter)
        author_label.setStyleSheet("""
            color: #b9d6ff;
            background-color: transparent;
            padding: 2px;
            font-weight: 500;
            font-style: italic;
        """)
        header_layout.addWidget(author_label)
        self.author_label = author_label
        
        copyright_widget = QWidget()
        copyright_widget.setStyleSheet("""
            QWidget {
                background: rgba(30, 64, 175, 0.12);
                border: 1px solid rgba(59, 130, 246, 0.25);
                border-radius: 8px;
                padding: 3px 10px;
            }
        """)
        copyright_layout = QVBoxLayout()
        copyright_layout.setContentsMargins(0, 0, 0, 0)
        copyright_layout.setSpacing(4)
        copyright_widget.setLayout(copyright_layout)
        
        copyright_label = QLabel(self.texts['copyright'][self.language])
        copyright_label.setObjectName("copyright_label")
        copyright_label.setFont(QFont('Microsoft YaHei', 9))
        copyright_label.setAlignment(Qt.AlignCenter)
        copyright_label.setWordWrap(True)
        copyright_label.setStyleSheet("""
            QLabel {
                color: #b9d6ff;
                background-color: transparent;
                padding: 1px;
                font-weight: 400;
                line-height: 1.5;
            }
        """)
        copyright_layout.addWidget(copyright_label)
        self.copyright_label = copyright_label
        
        separator = QLabel()
        separator.setFixedHeight(1)
        separator.setStyleSheet("""
            QLabel {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 transparent,
                    stop:0.5 rgba(47, 111, 214, 0.5),
                    stop:1 transparent);
                border: none;
            }
        """)
        copyright_layout.addWidget(separator)
        
        
        header_layout.addWidget(copyright_widget)
        
        center_layout.addWidget(header_widget)
        center_layout.addSpacing(0)
        
        file_card = QGroupBox("📁 文件选择")
        file_card.setStyleSheet(f"""
            QGroupBox {{
                background: {self.ui_card_css};
                border: 1px solid {self.theme_palette['border']};
                border-radius: 12px;
                margin-top: 8px;
                padding-top: 14px;
            }}
            QGroupBox::title {{
                color: {self.theme_palette['title']};
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 8px;
                font-weight: bold;
            }}
        """)
        file_layout = QVBoxLayout()
        file_layout.setContentsMargins(4, 1, 4, 0)
        file_layout.setSpacing(3)
        file_card.setLayout(file_layout)
        
        top_frame = QHBoxLayout()
        top_frame.setSpacing(4)
        
        self.select_file_btn = QPushButton("📂 " + self.texts['select_file'][self.language])
        self.select_file_btn.clicked.connect(self.select_file)
        self.select_file_btn.setFixedHeight(28)
        self.select_file_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #7c3aed, stop:1 #1f4e8f);
                font-size: 11pt;
                padding: 4px 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #8b5cf6, stop:1 #7c3aed);
                border: 1px solid #a855f7;
            }
        """)
        top_frame.addWidget(self.select_file_btn)
        
        self.file_label = QLabel("未选择文件")
        self.file_label.setObjectName("file_label")
        self.file_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.file_label.setMinimumHeight(22)
        self.file_label.setStyleSheet("""
            QLabel {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1e1b2e, stop:1 #2a1f3d);
                border: 2px solid #1f4e8f;
                border-radius: 8px;
                padding: 6px 10px;
                font-family: 'Consolas', monospace;
                color: #e9d5ff;
                font-size: 10pt;
            }
        """)
        top_frame.addWidget(self.file_label, stretch=1)
        
        
        self.analyze_file_btn = QPushButton("🔍 " + self.texts['analyze_file'][self.language])
        self.analyze_file_btn.clicked.connect(self.analyze_file)
        self.analyze_file_btn.setFixedHeight(24)
        self.analyze_file_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #06b6d4, stop:1 #0891b2);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 6px 14px;
                font-weight: bold;
                font-size: 10pt;
                min-width: 102px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #22d3ee, stop:1 #06b6d4);
                border: 1px solid #67e8f9;
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #0891b2, stop:1 #0e7490);
            }
        """)
        top_frame.addWidget(self.analyze_file_btn)
        
        file_layout.addLayout(top_frame)

        volume_row = QHBoxLayout()
        volume_row.setSpacing(10)
        self.volume_mode_checkbox = QCheckBox("启用分卷模式（支持多选，优先7z分卷）")
        self.volume_mode_checkbox.stateChanged.connect(self._on_volume_mode_toggled)
        self.volume_mode_checkbox.setToolTip("开启后可一次选择多个分卷文件（如 .7z.001/.002/...），程序将自动识别入口卷")
        self.volume_mode_checkbox.setStyleSheet("""
            QCheckBox {
                color: #e9d5ff;
                font-size: 10pt;
                font-weight: 600;
                spacing: 8px;
                padding: 2px 0;
            }
            QCheckBox::indicator {
                width: 16px;
                height: 16px;
                border: 1px solid #7fb1ff;
                border-radius: 3px;
                background-color: #1e1b2e;
            }
            QCheckBox::indicator:checked {
                background-color: #7c3aed;
                border: 1px solid #c4b5fd;
            }
        """)
        volume_row.addWidget(self.volume_mode_checkbox)
        volume_row.addStretch()
        file_layout.addLayout(volume_row)

        center_layout.addWidget(file_card)
        
        self.mode_group = QGroupBox("⚙️ " + self.texts['mode'][self.language])
        self.mode_group.setStyleSheet(f"""
            QGroupBox {{
                background: {self.ui_card_css_alt};
                border: 1px solid {self.theme_palette['border']};
                border-radius: 12px;
                margin-top: 8px;
                padding-top: 14px;
            }}
            QGroupBox::title {{
                color: {self.theme_palette['title']};
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 8px;
                font-weight: bold;
            }}
        """)
        mode_layout = QVBoxLayout()
        mode_layout.setContentsMargins(10, 6, 10, 4)
        mode_layout.setSpacing(8)
        mode_row = QHBoxLayout()
        mode_row.setSpacing(12)
        
        self.mode_var = "brute"
        self.brute_radio = QRadioButton("🔨 " + self.texts['brute'][self.language])
        self.brute_radio.setChecked(True)
        self.brute_radio.setFont(QFont('Microsoft YaHei', 9))
        self.brute_radio.toggled.connect(lambda: self.set_mode('brute') if self.brute_radio.isChecked() else None)
        mode_row.addWidget(self.brute_radio)
        
        self.dict_radio = QRadioButton("📚 " + self.texts['dict'][self.language])
        self.dict_radio.setFont(QFont('Microsoft YaHei', 9))
        self.dict_radio.toggled.connect(lambda: self.set_mode('dict') if self.dict_radio.isChecked() else None)
        mode_row.addWidget(self.dict_radio)
        
        self.ai_radio = QRadioButton("🤖 " + self.texts['ai'][self.language])
        self.ai_radio.setFont(QFont('Microsoft YaHei', 9))
        self.ai_radio.toggled.connect(lambda: self.set_mode('ai') if self.ai_radio.isChecked() else None)
        mode_row.addWidget(self.ai_radio)

        self.hybrid_radio = QRadioButton("🧩 混合破解")
        self.hybrid_radio.setFont(QFont('Microsoft YaHei', 9))
        self.hybrid_radio.toggled.connect(lambda: self.set_mode('hybrid') if self.hybrid_radio.isChecked() else None)
        mode_row.addWidget(self.hybrid_radio)
        
        self.gpu_radio = QRadioButton("🚀 GPU加速破解")
        self.gpu_radio.setFont(QFont('Microsoft YaHei', 9))
        self.gpu_radio.toggled.connect(lambda: self.set_mode('gpu') if self.gpu_radio.isChecked() else None)
        mode_row.addWidget(self.gpu_radio)
        
        mode_row.addStretch()
        mode_layout.addLayout(mode_row)
        
        self.gpu_status_label = QLabel("🔍 正在检测GPU...")
        self.gpu_status_label.setStyleSheet(f"""
            QLabel {{
                color: {self.theme_palette['accent']};
                font-size: 8pt;
                padding: 3px;
            }}
        """)
        mode_layout.addWidget(self.gpu_status_label)
        
        self._init_gpu_detection()
        
        mode_info = QLabel("💡 说明: 导入字典文件后将使用字典模式，不导入则使用所选模式")
        mode_info.setStyleSheet(f"""
            QLabel {{
                color: {self.theme_palette['text']};
                font-size: 10pt;
                font-weight: bold;
                padding: 8px 12px;
                background: rgba(37, 99, 235, 0.18);
                border-radius: 6px;
                border: 1px solid rgba(96, 165, 250, 0.45);
                letter-spacing: 0.2px;
            }}
        """)
        mode_info.setWordWrap(True)
        mode_layout.addWidget(mode_info)
        
        self.mode_group.setLayout(mode_layout)
        center_layout.addWidget(self.mode_group)
        
        control_row = QHBoxLayout()
        control_row.setSpacing(8)

        
        self.start_btn = QPushButton("🚀 " + self.texts['start_crack'][self.language])
        self.start_btn.setObjectName("start_btn")
        self.start_btn.clicked.connect(self.start_crack)
        self.start_btn.setFixedHeight(26)
        self.start_btn.setMinimumWidth(90)
        self.start_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #ff5f6d, stop:1 #e11d48);
                color: white;
                border: none;
                border-radius: 6px;
                padding: 4px 12px;
                font-weight: bold;
                font-size: 10pt;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #ff7a86, stop:1 #ff5f6d);
                border: 1px solid #ffb3bb;
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #e11d48, stop:1 #be123c);
            }
        """)
        control_row.addWidget(self.start_btn)

        self.classic_btn = QPushButton("⭐ 经典管理")
        self.classic_btn.clicked.connect(self.show_classic_manager)
        self.classic_btn.setFixedHeight(26)
        self.classic_btn.setMinimumWidth(90)
        self.classic_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #f7b731, stop:1 #d97706);
                color: white;
                border: none;
                border-radius: 6px;
                padding: 4px 12px;
                font-weight: bold;
                font-size: 10pt;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #fcd34d, stop:1 #f7b731);
                border: 1px solid #fde68a;
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #d97706, stop:1 #b45309);
            }
        """)
        control_row.addWidget(self.classic_btn)

        self.gpu_diag_btn = QPushButton("🧪 导出GPU诊断")
        self.gpu_diag_btn.clicked.connect(self.export_gpu_diagnostics)
        self.gpu_diag_btn.setFixedHeight(26)
        self.gpu_diag_btn.setMinimumWidth(110)
        self.gpu_diag_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #8b5cf6, stop:1 #7c3aed);
                color: white;
                border: none;
                border-radius: 6px;
                padding: 4px 12px;
                font-weight: bold;
                font-size: 10pt;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #a78bfa, stop:1 #8b5cf6);
                border: 1px solid #c4b5fd;
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #7c3aed, stop:1 #1d4ed8);
            }
        """)
        control_row.addWidget(self.gpu_diag_btn)

        self.stats_btn = QPushButton("📊 统计")
        self.stats_btn.clicked.connect(self.show_statistics)
        self.stats_btn.setFixedHeight(26)
        self.stats_btn.setMinimumWidth(76)
        self.stats_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #f59e0b, stop:1 #d97706);
                color: white;
                border: none;
                border-radius: 6px;
                padding: 4px 12px;
                font-weight: bold;
                font-size: 10pt;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #fbbf24, stop:1 #f59e0b);
                border: 1px solid #fcd34d;
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #d97706, stop:1 #b45309);
            }
        """)
        control_row.addWidget(self.stats_btn)

        control_row.addStretch(1)
        
        self.save_btn = QPushButton("💾 " + self.texts['save'][self.language])
        self.save_btn.clicked.connect(self.save_progress)
        self.save_btn.setEnabled(False)
        self.save_btn.setFixedHeight(24)
        self.save_btn.setMinimumWidth(80)
        self.save_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #22c55e, stop:1 #15803d);
                color: white;
                border: none;
                border-radius: 6px;
                padding: 4px 12px;
                font-weight: bold;
                font-size: 9pt;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #4ade80, stop:1 #22c55e);
                border: 1px solid #86efac;
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #15803d, stop:1 #166534);
            }
            QPushButton:disabled {
                background-color: #20314f;
                color: #7a8ca8;
                border: 1px solid #2b4064;
            }
        """)
        control_row.addWidget(self.save_btn)
        
        self.load_btn = QPushButton("📂 " + self.texts['load'][self.language])
        self.load_btn.clicked.connect(self.load_progress)
        self.load_btn.setFixedHeight(24)
        self.load_btn.setMinimumWidth(80)
        self.load_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #4b8bff, stop:1 #2563eb);
                color: white;
                border: none;
                border-radius: 6px;
                padding: 4px 12px;
                font-weight: bold;
                font-size: 9pt;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #6aa2ff, stop:1 #4b8bff);
                border: 1px solid #93c5fd;
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2563eb, stop:1 #1d4ed8);
            }
        """)
        control_row.addWidget(self.load_btn)
        
        self.export_btn = QPushButton("📤 " + self.texts['export'][self.language])
        self.export_btn.clicked.connect(self.export_result)
        self.export_btn.setEnabled(False)
        self.export_btn.setFixedHeight(24)
        self.export_btn.setMinimumWidth(90)
        self.export_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #8b5cf6, stop:1 #6d28d9);
                color: white;
                border: none;
                border-radius: 6px;
                padding: 4px 12px;
                font-weight: bold;
                font-size: 9pt;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #a78bfa, stop:1 #8b5cf6);
                border: 1px solid #b7d4ff;
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #6d28d9, stop:1 #5b21b6);
            }
            QPushButton:disabled {
                background-color: #20314f;
                color: #7a8ca8;
                border: 1px solid #2b4064;
            }
        """)
        control_row.addWidget(self.export_btn)
        
        control_group = QGroupBox("🎮 控制面板")
        control_group.setStyleSheet(f"""
            QGroupBox {{
                background: {self.ui_card_css};
                border: 1px solid {self.theme_palette['border']};
                border-radius: 10px;
                margin-top: 6px;
                padding: 6px 8px 8px 8px;
            }}
            QGroupBox::title {{
                color: {self.theme_palette['title']};
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 8px;
                font-weight: bold;
            }}
        """)
        control_group_layout = QVBoxLayout()
        control_group_layout.setContentsMargins(6, 0, 6, 0)
        control_group_layout.addLayout(control_row)
        control_group.setLayout(control_group_layout)
        center_layout.addWidget(control_group)
        
        self.param_widget = QWidget()
        self.param_widget.setStyleSheet("""
            QWidget {
                background: transparent;
            }
        """)
        param_layout = QHBoxLayout()
        param_layout.setSpacing(10)
        self.param_widget.setLayout(param_layout)
        
        left_column_widget = QWidget()
        left_column_widget.setStyleSheet("""
            QWidget {
                background: transparent;
            }
        """)
        left_column = QVBoxLayout()
        left_column.setSpacing(10)
        left_column.setContentsMargins(0, 0, 0, 0)
        left_column_widget.setLayout(left_column)
        
        brute_group = QGroupBox("🔢 暴力破解参数")
        brute_group.setStyleSheet(f"""
            QGroupBox {{
                background: {self.ui_card_css};
                border: 1px solid {self.theme_palette['border']};
                border-radius: 10px;
                margin-top: 6px;
                padding: 6px 8px 8px 8px;
            }}
            QGroupBox::title {{
                color: {self.theme_palette['title']};
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 8px;
                font-weight: bold;
            }}
        """)
        brute_layout = QGridLayout()
        brute_layout.setSpacing(8)
        brute_layout.setContentsMargins(8, 6, 8, 6)
        
        brute_layout.addWidget(QLabel(self.texts['min_len'][self.language]), 0, 0)
        self.min_length_edit = QLineEdit("1")
        self.min_length_edit.setFixedWidth(50)
        self.min_length_edit.setFixedHeight(22)
        self.min_length_edit.setStyleSheet("""
            QLineEdit {
                background-color: #2a1f3d;
                color: #ffffff;
                border: 1px solid #4c1d95;
                border-radius: 4px;
                padding: 4px 6px;
                font-size: 10pt;
            }
            QLineEdit:focus {
                border: 2px solid #8b5cf6;
                background-color: #183055;
            }
        """)
        brute_layout.addWidget(self.min_length_edit, 0, 1)
        
        brute_layout.addWidget(QLabel(self.texts['max_len'][self.language]), 0, 2, Qt.AlignRight)
        self.max_length_edit = QLineEdit("11")
        self.max_length_edit.setFixedWidth(50)
        self.max_length_edit.setFixedHeight(22)
        self.max_length_edit.setStyleSheet("""
            QLineEdit {
                background-color: #2a1f3d;
                color: #ffffff;
                border: 1px solid #4c1d95;
                border-radius: 4px;
                padding: 4px 6px;
                font-size: 10pt;
            }
            QLineEdit:focus {
                border: 2px solid #8b5cf6;
                background-color: #3d2b4d;
            }
        """)
        brute_layout.addWidget(self.max_length_edit, 0, 3)
        
        brute_layout.addWidget(QLabel(self.texts['charset'][self.language]), 0, 4, Qt.AlignRight)
        self.charset_combo = QComboBox()
        
        self.charset_combo.addItem("数字")
        self.charset_combo.addItem("小写字母")
        self.charset_combo.addItem("大写字母")
        self.charset_combo.addItem("符号")
        
        self.charset_combo.insertSeparator(4)
        
        self.charset_combo.addItem("小写字母+数字")
        self.charset_combo.addItem("大写字母+数字")
        self.charset_combo.addItem("小写字母+符号")
        self.charset_combo.addItem("大写字母+符号")
        self.charset_combo.addItem("小写字母+大写字母")
        self.charset_combo.addItem("大写字母+小写字母")
        
        self.charset_combo.insertSeparator(11)
        
        self.charset_combo.addItem("小写字母+数字+大写字母")
        self.charset_combo.addItem("大写字母+数字+小写字母")
        self.charset_combo.addItem("小写字母+数字+符号")
        self.charset_combo.addItem("大写字母+数字+符号")
        
        self.charset_combo.insertSeparator(16)
        
        self.charset_combo.addItem("小写字母+数字+符号+大写字母")
        self.charset_combo.addItem("大写字母+数字+符号+小写字母")
        
        self.charset_combo.insertSeparator(19)
        
        self.charset_combo.addItem("全字符集")
        
        self.charset_combo.setCurrentText("全字符集")
        self.charset_combo.setFixedHeight(22)
        self.charset_combo.setMinimumWidth(200)
        self.charset_combo.setMaximumWidth(300)
        
        self.charset_combo.setStyleSheet("""
            QComboBox {
                border: 1px solid #23466f;
                border-radius: 4px;
                padding: 4px 8px;
                background-color: #0b1627;
                color: #eef5ff;
                font-size: 10pt;
                font-weight: 500;
                selection-background-color: #2b63c8;
                min-width: 200px;
            }
            QComboBox:focus {
                border: 2px solid #7fb1ff;
                background-color: #13243d;
            }
            QComboBox::drop-down {
                border: none;
                width: 30px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2b63c8, stop:1 #1f4e8f);
                border-radius: 0 4px 4px 0;
            }
            QComboBox::drop-down:hover {
                background-color: #00b8d4;
            }
            QComboBox QAbstractItemView {
                border: 2px solid #7c3aed;
                border-radius: 8px;
                background-color: #ffffff;
                selection-background-color: #7c3aed;
                selection-color: white;
                padding: 6px;
                outline: none;
                min-width: 280px;
                max-width: 350px;
            }
            QComboBox QAbstractItemView::item {
                padding: 10px 14px;
                min-height: 32px;
                border: none;
                border-radius: 4px;
                color: #1a1a1a;
                font-size: 11pt;
                font-weight: 500;
                margin: 2px 0px;
            }
            QComboBox QAbstractItemView::item:hover {
                background-color: #f0e6ff;
                color: #5b21b6;
            }
            QComboBox QAbstractItemView::item:selected {
                background-color: #7c3aed;
                color: white;
                font-weight: 600;
            }
        """)
        
        self.charset_combo.view().setMinimumWidth(280)
        
        brute_layout.addWidget(self.charset_combo, 0, 5)
        
        brute_layout.setColumnStretch(0, 0)
        brute_layout.setColumnStretch(1, 0)
        brute_layout.setColumnStretch(2, 0)
        brute_layout.setColumnStretch(3, 0)
        brute_layout.setColumnStretch(4, 0)
        brute_layout.setColumnStretch(5, 2)
        
        brute_group.setLayout(brute_layout)
        left_column.addWidget(brute_group)
        
        estimate_group = QGroupBox("📊 密码强度预估")
        estimate_group.setStyleSheet(f"""
            QGroupBox {{
                background: {self.ui_card_css_alt};
                border: 1px solid {self.theme_palette['border']};
                border-radius: 10px;
                margin-top: 6px;
                padding: 6px 8px 8px 8px;
            }}
            QGroupBox::title {{
                color: {self.theme_palette['title']};
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 8px;
                font-weight: bold;
            }}
        """)
        estimate_layout = QGridLayout()
        estimate_layout.setSpacing(4)
        estimate_layout.setContentsMargins(6, 4, 6, 4)
        
        self.charset_sizes = {
            "数字": 10,
            "小写字母": 26,
            "大写字母": 26,
            "符号": 32,
            "小写字母+数字": 36,
            "大写字母+数字": 36,
            "小写字母+符号": 58,
            "大写字母+符号": 58,
            "小写字母+大写字母": 52,
            "大写字母+小写字母": 52,
            "小写字母+数字+大写字母": 62,
            "大写字母+数字+小写字母": 62,
            "小写字母+数字+符号": 68,
            "大写字母+数字+符号": 68,
            "小写字母+数字+符号+大写字母": 94,
            "大写字母+数字+符号+小写字母": 94,
            "全字符集": 94
        }
        
        estimate_layout.addWidget(QLabel("总组合数:"), 0, 0)
        self.total_combinations_label = QLabel("0")
        self.total_combinations_label.setStyleSheet("""
            QLabel {
                color: #22d3ee;
                font-weight: bold;
                font-family: 'Consolas', monospace;
                font-size: 10pt;
            }
        """)
        estimate_layout.addWidget(self.total_combinations_label, 0, 1)
        
        estimate_layout.addWidget(QLabel("预估耗时:"), 1, 0)
        self.estimate_time_label = QLabel("-")
        self.estimate_time_label.setStyleSheet("""
            QLabel {
                color: #34d399;
                font-weight: bold;
                font-size: 10pt;
            }
        """)
        estimate_layout.addWidget(self.estimate_time_label, 1, 1)
        
        estimate_layout.addWidget(QLabel("强度等级:"), 2, 0)
        self.strength_label = QLabel("-")
        self.strength_label.setStyleSheet("""
            QLabel {
                color: #fbbf24;
                font-weight: bold;
                font-size: 10pt;
            }
        """)
        estimate_layout.addWidget(self.strength_label, 2, 1)
        
        estimate_layout.addWidget(QLabel("每秒尝试:"), 3, 0)
        self.speed_label = QLabel("10,000")
        self.speed_label.setStyleSheet("""
            QLabel {
                color: #c4b5fd;
                font-size: 9pt;
            }
        """)
        estimate_layout.addWidget(self.speed_label, 3, 1)
        
        estimate_group.setLayout(estimate_layout)
        
        self.min_length_edit.textChanged.connect(self.calculate_password_strength)
        self.max_length_edit.textChanged.connect(self.calculate_password_strength)
        self.charset_combo.currentIndexChanged.connect(self.calculate_password_strength)
        
        self.calculate_password_strength()
        
        dict_group = QGroupBox("📖 字典文件设置")
        dict_group.setStyleSheet(f"""
            QGroupBox {{
                background: {self.ui_card_css_alt};
                border: 1px solid {self.theme_palette['border']};
                border-radius: 10px;
                margin-top: 6px;
                padding: 6px 8px 8px 8px;
            }}
            QGroupBox::title {{
                color: {self.theme_palette['title']};
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 8px;
                font-weight: bold;
            }}
        """)
        dict_layout = QVBoxLayout()
        dict_layout.setSpacing(4)
        dict_layout.setContentsMargins(6, 4, 6, 4)
        
        dict_row = QHBoxLayout()
        dict_row.setSpacing(8)
        dict_row.addWidget(QLabel("📄 字典文件:"))
        self.dict_file_edit = QLineEdit()
        self.dict_file_edit.setFixedHeight(22)
        self.dict_file_edit.setPlaceholderText("未选择字典文件，将使用内置字典")
        self.dict_file_edit.setStyleSheet("""
            QLineEdit {
                background-color: #2a1f3d;
                color: #ffffff;
                border: 1px solid #4c1d95;
                border-radius: 4px;
                padding: 4px 8px;
                font-size: 10pt;
            }
            QLineEdit:focus {
                border: 2px solid #8b5cf6;
                background-color: #3d2b4d;
            }
            QLineEdit::placeholder {
                color: #a78bfa;
            }
        """)
        dict_row.addWidget(self.dict_file_edit, stretch=1)
        
        self.select_dict_btn = QPushButton("📂 选择字典")
        self.select_dict_btn.clicked.connect(self.select_dict_file)
        self.select_dict_btn.setFixedHeight(24)
        dict_row.addWidget(self.select_dict_btn)
        dict_layout.addLayout(dict_row)
        
        dict_hint = QLabel("💡 提示: 选择字典文件进行字典破解，不选择则使用内置字典")
        dict_hint.setStyleSheet(f"""
            QLabel {{
                color: {self.theme_palette['text']};
                font-size: 11pt;
                font-weight: bold;
                padding: 8px 12px;
                background-color: rgba(75, 139, 255, 0.18);
                border-radius: 6px;
                border: 1px solid rgba(127, 177, 255, 0.45);
            }}
        """)
        dict_layout.addWidget(dict_hint)
        
        dict_warning = QLabel("⚠️ 注意: 选择字典后将自动使用字典模式，不使用其他模式")
        dict_warning.setStyleSheet("""
            QLabel {
                color: #fecaca;
                font-size: 11pt;
                font-weight: bold;
                padding: 8px 12px;
                background-color: rgba(239, 68, 68, 0.12);
                border-radius: 6px;
                border: 1px solid rgba(248, 113, 113, 0.45);
            }
        """)
        dict_warning.setWordWrap(True)
        dict_layout.addWidget(dict_warning)
        
        dict_group.setLayout(dict_layout)
        left_column.addWidget(dict_group)
        
        param_layout.addWidget(left_column_widget, stretch=1)
        
        right_column_widget = QWidget()
        right_column_widget.setStyleSheet("""
            QWidget {
                background: transparent;
            }
        """)
        right_column = QVBoxLayout()
        right_column.setSpacing(8)
        right_column.setContentsMargins(0, 0, 0, 0)
        right_column_widget.setLayout(right_column)
        
        right_column.addWidget(estimate_group)
        
        param_layout.addWidget(right_column_widget, stretch=1)
        
        progress_group = QGroupBox("📊 " + self.texts['progress'][self.language])
        progress_group.setStyleSheet(f"""
            QGroupBox {{
                background: {self.ui_card_css_alt};
                border: 1px solid {self.theme_palette['border']};
                border-radius: 10px;
                margin-top: 6px;
                padding: 6px 8px 8px 8px;
            }}
            QGroupBox::title {{
                color: {self.theme_palette['title']};
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 8px;
                font-weight: bold;
            }}
        """)
        progress_layout = QVBoxLayout()
        progress_layout.setSpacing(4)
        progress_layout.setContentsMargins(6, 4, 6, 4)

        progress_bar_layout = QHBoxLayout()
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(20)
        self.progress_bar.setTextVisible(True)
        progress_bar_layout.addWidget(self.progress_bar, stretch=1)
        progress_layout.addLayout(progress_bar_layout)

        self.progress_label = QLabel(self.texts['waiting'][self.language])
        self.progress_label.setAlignment(Qt.AlignCenter)
        self.progress_label.setStyleSheet(f"""
            QLabel {{
                font-size: 9pt;
                font-weight: bold;
                color: {self.theme_palette['text']};
                padding: 3px;
            }}
        """)
        progress_layout.addWidget(self.progress_label)

        progress_group.setLayout(progress_layout)
        progress_group.setMinimumHeight(85)
        progress_group.setVisible(False)

        result_log_row = QHBoxLayout()
        result_log_row.setSpacing(6)

        result_group = QGroupBox("🎯 " + self.texts['result'][self.language])
        result_group.setStyleSheet(f"""
            QGroupBox {{
                background: {self.ui_card_css};
                border: 1px solid {self.theme_palette['border']};
                border-radius: 10px;
                margin-top: 6px;
                padding-top: 12px;
            }}
            QGroupBox::title {{
                color: {self.theme_palette['title']};
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 8px;
                font-weight: bold;
            }}
        """)
        result_layout = QVBoxLayout()
        result_layout.setSpacing(4)
        result_layout.setContentsMargins(6, 6, 6, 4)
        
        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setFont(QFont('Consolas', 12, QFont.Bold))
        self.result_text.setMinimumHeight(200)
        self.result_text.setMaximumHeight(400)
        self.result_text.setStyleSheet(f"""
            QTextEdit {{
                background-color: #101b31;
                border: 1px solid #254a7a;
                border-radius: 8px;
                padding: 10px;
                color: {self.theme_palette['text']};
            }}
        """)
        result_layout.addWidget(self.result_text)
        
        result_btn_layout = QHBoxLayout()
        result_btn_layout.setSpacing(6)
        
        self.copy_btn = QPushButton("📋 " + self.texts['copy_pwd'][self.language])
        self.copy_btn.clicked.connect(self.copy_password)
        self.copy_btn.setEnabled(False)
        self.copy_btn.setFixedHeight(32)
        self.copy_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #2b63c8, stop:1 #1f4e8f);
                color: white;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #4b8bff, stop:1 #2b63c8);
            }
        """)
        result_btn_layout.addWidget(self.copy_btn)
        
        self.analyze_btn = QPushButton("🔍 " + self.texts['analyze_pwd'][self.language])
        self.analyze_btn.clicked.connect(self.analyze_password)
        self.analyze_btn.setEnabled(False)
        self.analyze_btn.setFixedHeight(32)
        self.analyze_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #4b8bff, stop:1 #2b63c8);
                color: white;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #6aa2ff, stop:1 #4b8bff);
            }
        """)
        result_btn_layout.addWidget(self.analyze_btn)
        
        result_btn_layout.addStretch()
        result_layout.addLayout(result_btn_layout)
        result_group.setLayout(result_layout)
        result_group.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.MinimumExpanding)
        result_log_row.addWidget(result_group, stretch=1)
        
        log_group = QGroupBox("📝 " + self.texts['log'][self.language])
        log_group.setStyleSheet(f"""
            QGroupBox {{
                background: {self.ui_card_css_alt};
                border: 1px solid {self.theme_palette['border']};
                border-radius: 10px;
                margin-top: 6px;
                padding-top: 12px;
            }}
            QGroupBox::title {{
                color: {self.theme_palette['title']};
                subcontrol-origin: margin;
                left: 14px;
                padding: 0 8px;
                font-weight: bold;
            }}
        """)
        log_layout = QVBoxLayout()
        log_layout.setSpacing(4)
        log_layout.setContentsMargins(6, 6, 6, 4)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont('Consolas', 9))
        self.log_text.setMinimumHeight(200)
        self.log_text.setMaximumHeight(400)
        self.log_text.setStyleSheet(f"""
            QTextEdit {{
                background-color: #101b31;
                border: 1px solid #254a7a;
                border-radius: 8px;
                padding: 10px;
                color: {self.theme_palette['muted']};
            }}
        """)
        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        log_group.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.MinimumExpanding)
        result_log_row.addWidget(log_group, stretch=1)
        
        param_container = QWidget()
        param_container_layout = QVBoxLayout(param_container)
        param_container_layout.setContentsMargins(0, 0, 0, 0)
        param_container_layout.setSpacing(0)
        param_container_layout.addWidget(self.param_widget)

        result_container = QWidget()
        result_container_layout = QVBoxLayout(result_container)
        result_container_layout.setContentsMargins(0, 0, 0, 0)
        result_container_layout.setSpacing(4)
        result_container_layout.addWidget(progress_group)
        result_container_layout.addLayout(result_log_row)

        self.main_vertical_splitter = QSplitter(Qt.Vertical)
        self.main_vertical_splitter.setChildrenCollapsible(False)
        self.main_vertical_splitter.setHandleWidth(8)
        self.main_vertical_splitter.setStyleSheet("""
            QSplitter::handle:vertical {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(59, 130, 246, 0.35), stop:1 rgba(37, 99, 235, 0.35));
                border-radius: 4px;
                margin: 2px 6px;
            }
            QSplitter::handle:vertical:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(96, 165, 250, 0.55), stop:1 rgba(59, 130, 246, 0.55));
            }
        """)
        self.main_vertical_splitter.addWidget(param_container)
        self.main_vertical_splitter.addWidget(result_container)

        default_splitter_sizes = [420, 320]
        saved_splitter_sizes = []
        try:
            saved_splitter_sizes = self.config.get('main_splitter_sizes', []) if isinstance(self.config, dict) else []
        except Exception:
            saved_splitter_sizes = []

        if isinstance(saved_splitter_sizes, list) and len(saved_splitter_sizes) == 2:
            try:
                if int(saved_splitter_sizes[0]) > 50 and int(saved_splitter_sizes[1]) > 50:
                    self.main_vertical_splitter.setSizes([int(saved_splitter_sizes[0]), int(saved_splitter_sizes[1])])
                else:
                    self.main_vertical_splitter.setSizes(default_splitter_sizes)
            except Exception:
                self.main_vertical_splitter.setSizes(default_splitter_sizes)
        else:
            self.main_vertical_splitter.setSizes(default_splitter_sizes)

        self.main_vertical_splitter.splitterMoved.connect(self._save_main_splitter_sizes)

        center_layout.addWidget(self.main_vertical_splitter)
        
        
        self._enhance_tooltips()
    
    def _enhance_tooltips(self):
        if hasattr(self, 'select_file_btn'):
            self.select_file_btn.setToolTip(
                "📂 选择加密文件\n\n"
                "点击此按钮选择需要破解的加密文件\n"
                "支持格式：ZIP、RAR、7Z、等等\n\n"
                "💡 提示：也可以直接拖拽文件到窗口"
            )
        
        if hasattr(self, 'file_label'):
            self.file_label.setToolTip(
                "📄 当前选择的文件\n\n"
                "显示已选择的加密文件路径\n"
                "如果未选择文件，将显示'未选择文件'"
            )
        
        if hasattr(self, 'brute_radio'):
            self.brute_radio.setToolTip(
                "🔨 暴力破解模式\n\n"
                "尝试所有可能的密码组合\n"
                "适用于：密码长度较短、字符集较小的情况\n\n"
                "⚠️ 注意：密码越长，破解时间呈指数增长"
            )
        
        if hasattr(self, 'dict_radio'):
            self.dict_radio.setToolTip(
                "📚 字典破解模式\n\n"
                "使用预定义的密码字典进行破解\n"
                "适用于：密码可能是常见密码的情况\n\n"
                "💡 提示：选择字典文件后会自动使用字典模式"
            )
        
        if hasattr(self, 'ai_radio'):
            self.ai_radio.setToolTip(
                "🤖 AI智能破解模式\n\n"
                "使用人工智能预测密码\n"
                "基于机器学习算法分析密码模式\n\n"
                "适用于：密码有规律可循的情况"
            )
        
        if hasattr(self, 'gpu_radio'):
            self.gpu_radio.setToolTip(
                "🚀 GPU加速破解模式\n\n"
                "使用显卡加速密码破解\n"
                "速度提升1-5倍\n\n"
                "要求：需要支持OpenCL的NVIDIA或AMD显卡"
            )
        
        if hasattr(self, 'start_btn'):
            self.start_btn.setToolTip(
                "🚀 开始破解\n\n"
                "点击此按钮开始密码破解\n\n"
                "⚠️ 注意：开始前请确保已选择文件并设置好参数"
            )
        
        if hasattr(self, 'save_btn'):
            self.save_btn.setToolTip(
                "💾 保存进度\n\n"
                "保存当前破解进度，以便稍后继续\n\n"
                "💡 提示：破解过程中可以随时保存进度"
            )
        
        if hasattr(self, 'load_btn'):
            self.load_btn.setToolTip(
                "📂 加载进度\n\n"
                "加载之前保存的破解进度\n\n"
                "💡 提示：可以从上次中断的地方继续破解"
            )
        
        if hasattr(self, 'export_btn'):
            self.export_btn.setToolTip(
                "📤 导出结果\n\n"
                "将破解结果导出到文件\n\n"
                "支持格式：TXT、CSV、JSON"
            )
        
        if hasattr(self, 'min_length_edit'):
            self.min_length_edit.setToolTip(
                "最小密码长度\n\n"
                "设置要尝试的密码的最小长度\n"
                "范围：1-11\n\n"
                "💡 提示：设置较小的值可以加快破解速度"
            )
        
        if hasattr(self, 'max_length_edit'):
            self.max_length_edit.setToolTip(
                "最大密码长度\n\n"
                "设置要尝试的密码的最大长度\n"
                "范围：1-11\n\n"
                "⚠️ 注意：长度越大，破解时间越长"
            )
        
        if hasattr(self, 'charset_combo'):
            self.charset_combo.setToolTip(
                "字符集选择\n\n"
                "选择密码可能包含的字符类型\n\n"
                "选项说明：\n"
                "• 数字：0-9\n"
                "• 小写字母：a-z\n"
                "• 大写字母：A-Z\n"
                "• 符号：!@#$%^&*等\n"
                "• 全字符集：包含所有字符类型"
            )
        
    def init_guide_system(self):
        self.guide_manager = GuideManager(self)
        
        if hasattr(self, 'select_file_btn'):
            self.guide_manager.add_step(GuideStep(
                step_id="select_file",
                title="📂 第一步：选择文件",
                content="点击'选择加密文件'按钮，选择需要破解的加密文件。\n\n支持格式：ZIP、RAR、7Z、等等",
                target_widget=self.select_file_btn,
                position="bottom"
            ))
        
        if hasattr(self, 'mode_group'):
            self.guide_manager.add_step(GuideStep(
                step_id="select_mode",
                title="⚙️ 第二步：选择破解模式",
                content="选择适合的破解模式：\n\n• 暴力破解：尝试所有可能组合\n• 字典破解：使用密码字典\n• AI智能：智能预测密码\n• GPU加速：使用显卡加速",
                target_widget=self.mode_group,
                position="bottom"
            ))
        
        if hasattr(self, 'param_widget'):
            self.guide_manager.add_step(GuideStep(
                step_id="set_params",
                title="🔢 第三步：设置参数",
                content="根据选择的模式设置相应参数：\n\n• 暴力破解：设置密码长度和字符集\n• 字典破解：选择字典文件",
                target_widget=self.param_widget,
                position="top"
            ))
        
        if hasattr(self, 'start_btn'):
            self.guide_manager.add_step(GuideStep(
                step_id="start_crack",
                title="🚀 第四步：开始破解",
                content="设置完成后，点击'开始破解'按钮开始破解。\n\n破解过程中可以暂停、停止或保存进度。",
                target_widget=self.start_btn,
                position="top"
            ))
        
        if hasattr(self, 'result_text'):
            self.guide_manager.add_step(GuideStep(
                step_id="view_result",
                title="🎯 第五步：查看结果",
                content="破解完成后，密码会显示在'破解结果'区域。\n\n可以复制密码或分析密码强度。",
                target_widget=self.result_text,
                position="top"
            ))
        
        if not self.guide_manager.is_guide_completed("main_guide"):
            QTimer.singleShot(1000, lambda: self.guide_manager.start_guide("main_guide"))
    
    def start_new_user_guide(self):
        if "main_guide" in self.guide_manager.completed_guides:
            self.guide_manager.completed_guides.remove("main_guide")
            self.guide_manager._save_completed_guides()
        
        self.guide_manager.start_guide("main_guide")
    
    def _reset_file_selection(self):
        self.file_path = None
        if hasattr(self, 'file_label'):
            self.file_label.setText("未选择文件")
        if hasattr(self, 'result_text'):
            self.result_text.clear()
        self.log("已重置文件选择", "INFO")
    
    def _toggle_pause_if_running(self):
        if hasattr(self, 'is_running') and self.is_running:
            if hasattr(self, 'toggle_pause'):
                self.toggle_pause()
    
    def _stop_if_running(self):
        if hasattr(self, 'is_running') and self.is_running:
            if hasattr(self, 'stop_crack'):
                self.stop_crack()
    
    def show_shortcuts_help(self):
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QTextBrowser, QPushButton
        
        dialog = QDialog(self)
        dialog.setWindowTitle("⌨️ 快捷键帮助")
        dialog.setModal(True)
        dialog.resize(600, 700)
        dialog.setStyleSheet("""
            QDialog {
                background-color: #1e1b2e;
            }
            QTextBrowser {
                background-color: #2a1f3d;
                color: #e9d5ff;
                border: 2px solid #4c1d95;
                border-radius: 8px;
                padding: 15px;
                font-size: 11pt;
                font-family: 'Microsoft YaHei', 'Consolas';
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #7c3aed, stop:1 #6d28d9);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 25px;
                font-weight: bold;
                font-size: 11pt;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #8b5cf6, stop:1 #7c3aed);
            }
        """)
        
        layout = QVBoxLayout()
        dialog.setLayout(layout)
        
        shortcuts_html = """
        <div style="color: #e9d5ff; font-family: 'Microsoft YaHei';">
            <h2 style="color: #a855f7; text-align: center; margin-bottom: 20px;"> 快捷键列表</h2>
            
            <h3 style="color: #8b5cf6; margin-top: 20px; margin-bottom: 10px;">📁 文件操作</h3>
            <table style="width: 100%; border-collapse: collapse; margin-bottom: 15px;">
                <tr style="border-bottom: 1px solid #4c1d95;">
                    <td style="padding: 8px; color: #8cbcff; font-weight: bold; width: 150px;">Ctrl + O</td>
                    <td style="padding: 8px;">选择加密文件</td>
                </tr>
                <tr style="border-bottom: 1px solid #4c1d95;">
                    <td style="padding: 8px; color: #7fb1ff; font-weight: bold;">Ctrl + S</td>
                    <td style="padding: 8px;">保存破解进度</td>
                </tr>
                <tr style="border-bottom: 1px solid #4c1d95;">
                    <td style="padding: 8px; color: #c084fc; font-weight: bold;">Ctrl + L</td>
                    <td style="padding: 8px;">加载破解进度</td>
                </tr>
                <tr style="border-bottom: 1px solid #4c1d95;">
                    <td style="padding: 8px; color: #c084fc; font-weight: bold;">Ctrl + E</td>
                    <td style="padding: 8px;">导出破解结果</td>
                </tr>
                <tr style="border-bottom: 1px solid #4c1d95;">
                    <td style="padding: 8px; color: #c084fc; font-weight: bold;">Ctrl + N</td>
                    <td style="padding: 8px;">新建/重置文件选择</td>
                </tr>
            </table>
            
            <h3 style="color: #8b5cf6; margin-top: 20px; margin-bottom: 10px;">⚙️ 破解控制</h3>
            <table style="width: 100%; border-collapse: collapse; margin-bottom: 15px;">
                <tr style="border-bottom: 1px solid #4c1d95;">
                    <td style="padding: 8px; color: #c084fc; font-weight: bold; width: 150px;">Ctrl + R</td>
                    <td style="padding: 8px;">开始破解</td>
                </tr>
                <tr style="border-bottom: 1px solid #4c1d95;">
                    <td style="padding: 8px; color: #c084fc; font-weight: bold;">Ctrl + P</td>
                    <td style="padding: 8px;">暂停/继续破解</td>
                </tr>
                <tr style="border-bottom: 1px solid #4c1d95;">
                    <td style="padding: 8px; color: #c084fc; font-weight: bold;">Ctrl + Q</td>
                    <td style="padding: 8px;">停止破解</td>
                </tr>
                <tr style="border-bottom: 1px solid #4c1d95;">
                    <td style="padding: 8px; color: #c084fc; font-weight: bold;">Esc</td>
                    <td style="padding: 8px;">停止破解（如果正在运行）</td>
                </tr>
            </table>
            
            <h3 style="color: #8b5cf6; margin-top: 20px; margin-bottom: 10px;">🎛️ 界面与工具</h3>
            <table style="width: 100%; border-collapse: collapse; margin-bottom: 15px;">
                <tr style="border-bottom: 1px solid #4c1d95;">
                    <td style="padding: 8px; color: #c084fc; font-weight: bold; width: 150px;">Ctrl + 滚轮</td>
                    <td style="padding: 8px;">缩放界面（80% ~ 250%）</td>
                </tr>
            </table>
            
            <h3 style="color: #8b5cf6; margin-top: 20px; margin-bottom: 10px;">📚 帮助与信息</h3>
            <table style="width: 100%; border-collapse: collapse; margin-bottom: 15px;">
                <tr style="border-bottom: 1px solid #4c1d95;">
                    <td style="padding: 8px; color: #c084fc; font-weight: bold; width: 150px;">F1</td>
                    <td style="padding: 8px;">打开使用文档</td>
                </tr>
                <tr style="border-bottom: 1px solid #4c1d95;">
                    <td style="padding: 8px; color: #c084fc; font-weight: bold;">Ctrl + H</td>
                    <td style="padding: 8px;">打开使用文档</td>
                </tr>
                <tr style="border-bottom: 1px solid #4c1d95;">
                    <td style="padding: 8px; color: #c084fc; font-weight: bold;">Ctrl + ?</td>
                    <td style="padding: 8px;">显示快捷键帮助（本对话框）</td>
                </tr>
            </table>
            
            <div style="margin-top: 25px; padding: 15px; background-color: rgba(124, 58, 237, 0.2); border-radius: 8px; border-left: 4px solid #8b5cf6;">
                <p style="margin: 5px 0; color: #d8b4fe;">
                    <strong>💡 提示：</strong>快捷键可以在菜单栏中查看，每个菜单项旁边都会显示对应的快捷键。
                </p>
            </div>
        </div>
        """
        
        text_browser = QTextBrowser()
        text_browser.setHtml(shortcuts_html)
        layout.addWidget(text_browser)
        
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dialog.close)
        close_btn.setMinimumHeight(40)
        layout.addWidget(close_btn)
        
        dialog.exec_()
    
    def init_menu_bar(self):
        menubar = self.menuBar()
        
        menubar.setStyleSheet("""
            QMenuBar {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1e1b2e, stop:1 #2a1f3d);
                border-bottom: 2px solid #4c1d95;
                color: #e9d5ff;
                font-size: 10pt;
                padding: 4px;
                font-weight: bold;
            }
            QMenuBar::item {
                background: transparent;
                padding: 6px 12px;
                border-radius: 4px;
            }
            QMenuBar::item:selected {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #7c3aed, stop:1 #6d28d9);
            }
            QMenuBar::item:pressed {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #6d28d9, stop:1 #5b21b6);
            }
            QMenu {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #1e1b2e, stop:1 #2a1f3d);
                border: 2px solid #4c1d95;
                border-radius: 8px;
                color: #e9d5ff;
                padding: 4px;
            }
            QMenu::item {
                padding: 8px 30px 8px 30px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #7c3aed, stop:1 #6d28d9);
            }
            QMenu::separator {
                height: 1px;
                background: #4c1d95;
                margin: 4px 8px;
            }
        """)
        
        about_action = QAction("ℹ️ " + self.texts['about'][self.language], self)
        about_action.triggered.connect(self.show_about)
        menubar.addAction(about_action)
        
        announcement_action = QAction("📢 " + self.texts['announcement'][self.language], self)
        announcement_action.triggered.connect(self.show_announcement)
        menubar.addAction(announcement_action)
        
        help_menu = menubar.addMenu("📚 " + self.texts['help'][self.language])
        
        doc_action = QAction("📖 使用文档", self)
        doc_action.setShortcut("F1")
        doc_action.triggered.connect(self.show_documentation)
        help_menu.addAction(doc_action)
        
        shortcuts_action = QAction("⌨️ 快捷键帮助", self)
        shortcuts_action.setShortcut("Ctrl+?")
        shortcuts_action.triggered.connect(self.show_shortcuts_help)
        help_menu.addAction(shortcuts_action)
        
        help_menu.addSeparator()
        
        personalization_action = QAction("🎨 个性化设置", self)
        personalization_action.triggered.connect(self.show_personalization_dialog)
        help_menu.addAction(personalization_action)
        
        help_menu.addSeparator()
        
        file_menu = menubar.addMenu("📁 文件")
        
        select_file_action = QAction("📂 选择文件", self)
        select_file_action.setShortcut("Ctrl+O")
        select_file_action.triggered.connect(self.select_file)
        file_menu.addAction(select_file_action)
        
        file_menu.addSeparator()
        
        save_action = QAction("💾 保存进度", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.save_progress)
        file_menu.addAction(save_action)
        
        load_action = QAction("📂 加载进度", self)
        load_action.setShortcut("Ctrl+L")
        load_action.triggered.connect(self.load_progress)
        file_menu.addAction(load_action)
        
        file_menu.addSeparator()
        
        export_action = QAction("📤 导出结果", self)
        export_action.setShortcut("Ctrl+E")
        export_action.triggered.connect(self.export_result)
        file_menu.addAction(export_action)
        
        file_menu.addSeparator()
        
        new_action = QAction("🆕 新建/重置", self)
        new_action.setShortcut("Ctrl+N")
        new_action.triggered.connect(lambda: self._reset_file_selection())
        file_menu.addAction(new_action)
        
        action_menu = menubar.addMenu("🎮 操作")
        
        start_action = QAction("🚀 开始破解", self)
        start_action.setShortcut("Ctrl+R")
        start_action.triggered.connect(self.start_crack)
        action_menu.addAction(start_action)
        
        pause_action = QAction("⏸️ 暂停/继续", self)
        pause_action.setShortcut("Ctrl+P")
        pause_action.triggered.connect(lambda: self._toggle_pause_if_running())
        action_menu.addAction(pause_action)
        
        stop_action = QAction("⏹️ 停止破解", self)
        stop_action.setShortcut("Ctrl+Q")
        stop_action.triggered.connect(lambda: self._stop_if_running())
        action_menu.addAction(stop_action)
        
        action_menu.addSeparator()
        
        sys_tools_menu = action_menu.addMenu('🖥️ 系统工具')
        disk_action = QAction('📊 磁盘空间分析', self)
        disk_action.triggered.connect(self.show_disk_analysis_window)
        sys_tools_menu.addAction(disk_action)
        
        process_action = QAction('⚙️ 进程管理', self)
        process_action.triggered.connect(self.show_process_manager_window)
        sys_tools_menu.addAction(process_action)
        
        sysinfo_action = QAction('📋 系统信息查看', self)
        sysinfo_action.triggered.connect(self.show_system_info_window)
        sys_tools_menu.addAction(sysinfo_action)
        
        crypto_tools_menu = action_menu.addMenu("🔒 加密工具")
        base64_action = QAction("Base64编解码", self)
        base64_action.triggered.connect(self.show_base64_tool_window)
        crypto_tools_menu.addAction(base64_action)
        
        aes_action = QAction("AES加解密", self)
        aes_action.triggered.connect(self.show_aes_tool_window)
        crypto_tools_menu.addAction(aes_action)
        
        hash_action = QAction("哈希生成器", self)
        hash_action.triggered.connect(self.show_hash_tool_window)
        crypto_tools_menu.addAction(hash_action)
        
        action_menu.addSeparator()
        
        test_voice_action = QAction("🔊 测试语音", self)
        test_voice_action.triggered.connect(self.test_voice)
        help_menu.addAction(test_voice_action)
        
        custom_voice_action = QAction("🎵 自定义内容播放", self)
        custom_voice_action.triggered.connect(self.show_custom_voice_settings)
        help_menu.addAction(custom_voice_action)
        
        help_menu.addSeparator()
    
    def init_system_tray(self):
        try:
            if not QSystemTrayIcon.isSystemTrayAvailable():
                return
            
            self.tray_icon = QSystemTrayIcon(self)
            
            if os.path.exists("icon.ico"):
                self.tray_icon.setIcon(QIcon("icon.ico"))
            else:
                self.tray_icon.setIcon(self.style().standardIcon(self.style().SP_ComputerIcon))
            
            self.tray_icon.setToolTip("压缩包密码恢复工具")
            
            self.tray_icon.show()
            
        except Exception as e:
            print(f"系统托盘初始化失败: {e}")
            self.tray_icon = None
    
    def play_sound(self, sound_type: str = "success"):
        try:
            if not SOUND_AVAILABLE:
                return
            
            if platform.system() == "Windows":
                sound_names = {
                    "success": "系统成功提示音",
                    "fail": "系统错误提示音",
                    "info": "系统信息提示音"
                }
                sound_name = sound_names.get(sound_type, "系统提示音")
                
                if sound_type == "success":
                    winsound.PlaySound("SystemAsterisk", winsound.SND_ALIAS | winsound.SND_ASYNC)
                elif sound_type == "fail":
                    winsound.PlaySound("SystemHand", winsound.SND_ALIAS | winsound.SND_ASYNC)
                elif sound_type == "info":
                    winsound.PlaySound("SystemQuestion", winsound.SND_ALIAS | winsound.SND_ASYNC)
                
                self.log(f"🔊 播放系统提示音: {sound_name}", "INFO")
        except Exception as e:
            print(f"播放声音失败: {e}")
            self.log(f"❌ 播放系统提示音失败: {e}", "ERROR")
    
    def speak_text(self, text: str, voice_gender: str = "female"):
        try:
            if not TTS_AVAILABLE:
                print("TTS不可用，请安装 pywin32: pip install pywin32")
                return
            
            if platform.system() != "Windows":
                return
            
            speaker = win32com.client.Dispatch("SAPI.SpVoice")
            
            voices = speaker.GetVoices()
            
            target_voice = None
            all_voices = []
            
            for i in range(voices.Count):
                voice = voices.Item(i)
                voice_name = voice.GetDescription()
                all_voices.append(voice_name)
                
                if voice_gender == "female":
                    if "Yaoyao" in voice_name or "瑶瑶" in voice_name:
                        target_voice = voice
                        print(f"✅ 找到最佳女声: {voice_name}")
                        break
                    elif any(keyword in voice_name for keyword in ["Xiaoxiao", "晓晓"]):
                        if target_voice is None:
                            target_voice = voice
                            print(f"✅ 找到女声: {voice_name}")
                    elif any(keyword in voice_name for keyword in ["Xiaoyan", "晓颜", "Xiaoyou", "晓悠", "Xiaoxuan", "晓萱"]):
                        if target_voice is None:
                            target_voice = voice
                            print(f"✅ 找到女声: {voice_name}")
                    elif any(keyword in voice_name for keyword in ["女", "Female", "female"]):
                        if target_voice is None:
                            target_voice = voice
                            print(f"✅ 找到女声: {voice_name}")
            
            if target_voice is None and voices.Count > 0:
                for i in range(voices.Count):
                    voice = voices.Item(i)
                    voice_name = voice.GetDescription()
                    if any(keyword in voice_name for keyword in ["Chinese", "中文", "简体", "繁体"]):
                        target_voice = voice
                        print(f"⚠️ 未找到女声，使用中文语音: {voice_name}")
                        break
                
                if target_voice is None:
                    target_voice = voices.Item(0)
                    print(f"⚠️ 未找到女声，使用默认语音: {target_voice.GetDescription()}")
            
            if not target_voice or "Huihui" in target_voice.GetDescription():
                print(f"📋 可用语音列表: {all_voices}")
                print(f"💡 提示: 程序会自动选择系统可用的中文语音，可在Windows设置 > 时间和语言 > 语音中查看已安装的语音包")
            
            if target_voice:
                speaker.Voice = target_voice
            
            speaker.Rate = 5
            speaker.Volume = 100
            
            try:
                audio_outputs = speaker.GetAudioOutputs()
                if audio_outputs.Count > 0:
                    speaker.AudioOutput = audio_outputs.Item(0)
            except:
                pass
            
            print(f"🔊 正在播放语音: {text}")
            if target_voice:
                voice_name = target_voice.GetDescription()
                print(f"📢 使用语音: {voice_name}")
                self.log(f"🔊 播放语音提示: {text}", "INFO")
                self.log(f"📢 使用语音: {voice_name}", "INFO")
            else:
                print(f"⚠️ 未找到合适语音，使用默认语音")
                self.log(f"🔊 播放语音提示: {text}", "INFO")
                self.log(f"⚠️ 未找到合适语音，使用默认语音", "WARNING")

            try:
                import sys
                sys.stdout.flush()
            except Exception:
                pass
            
            try:
                result = speaker.Speak(text, 0)
                print(f"✅ 语音播放完成")
                self.log(f"✅ 语音播放完成", "SUCCESS")
            except Exception as speak_error:
                print(f"❌ 语音播放出错: {speak_error}")
                self.log(f"❌ 语音播放出错: {speak_error}", "ERROR")
                try:
                    speaker.Speak(text, 1)
                    print(f"⚠️ 已切换到异步播放模式")
                    self.log(f"⚠️ 已切换到异步播放模式", "WARNING")
                except:
                    print(f"❌ 异步播放也失败")
                    self.log(f"❌ 异步播放也失败", "ERROR")
            
        except ImportError as e:
            print(f"TTS模块导入失败，请安装 pywin32: pip install pywin32")
            print(f"错误详情: {e}")
        except Exception as e:
            print(f"语音播放失败: {e}")
            import traceback
            traceback.print_exc()
    
    def test_voice(self):
        try:
            if not TTS_AVAILABLE:
                self._create_message_box("提示", "语音功能不可用\n\n请安装 pywin32:\npip install pywin32", QMessageBox.Warning).exec_()
                return
            
            test_text = "恭喜你破解成功！"
            print(f"🔊 测试播放语音: {test_text}")
            self.speak_text(test_text, voice_gender="female")
            
            message = """正在播放测试语音：
恭喜你破解成功！

如果没听到声音，请按以下步骤检查：

【基础检查】
1. 检查系统音量是否开启（右下角音量图标）
2. 检查是否静音或音量过低
3. 检查扬声器/耳机是否正常连接

【语音包检查】
4. 打开 Windows 设置（Win + I）
5. 进入：时间和语言 > 语音
6. 查看"语音"部分，确认已安装中文语音包
7. 如果没有，点击"添加语音"安装中文语音

【推荐安装Microsoft Yaoyao女声】
8. 在Windows设置 > 时间和语言 > 语音中
9. 点击"添加语音"
10. 搜索并安装"Microsoft Yaoyao"（瑶瑶）
11. 这是最甜美的中文女声，推荐使用

【其他问题】
• 如果仍然无法播放，请检查控制台输出的错误信息
• 确保已安装 pywin32：pip install pywin32
• 当前使用的语音会在控制台中显示

【测试自定义内容】
• 可以在"帮助" > "自定义内容播放"中设置个性化提示音"""
            
            dialog = QDialog(self)
            dialog.setWindowTitle("🔊 测试语音 - 故障排除指南")
            dialog.setMinimumWidth(700)
            dialog.setMinimumHeight(600)
            
            layout = QVBoxLayout(dialog)
            
            title_label = QLabel("正在播放测试语音：恭喜你破解成功！")
            title_label.setStyleSheet("""
                QLabel {
                    color: #7c3aed;
                    font-size: 14pt;
                    font-weight: bold;
                    padding: 10px;
                    background-color: #eef5ff;
                    border-radius: 5px;
                }
            """)
            layout.addWidget(title_label)
            
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setStyleSheet("""
                QScrollArea {
                    border: 1px solid #7c3aed;
                    border-radius: 5px;
                    background-color: #ffffff;
                }
            """)
            
            content_widget = QWidget()
            content_layout = QVBoxLayout(content_widget)
            
            basic_group = QGroupBox("【基础检查】")
            basic_group.setStyleSheet("""
                QGroupBox {
                    font-size: 12pt;
                    font-weight: bold;
                    color: #7c3aed;
                    border: 2px solid #7c3aed;
                    border-radius: 5px;
                    margin-top: 10px;
                    padding-top: 10px;
                }
            """)
            basic_layout = QVBoxLayout()
            basic_text = QLabel("1. 检查系统音量是否开启（右下角音量图标）\n2. 检查是否静音或音量过低\n3. 检查扬声器/耳机是否正常连接")
            basic_text.setWordWrap(True)
            basic_text.setStyleSheet("font-size: 11pt; padding: 5px;")
            basic_layout.addWidget(basic_text)
            basic_group.setLayout(basic_layout)
            content_layout.addWidget(basic_group)
            
            voice_group = QGroupBox("【语音包检查】")
            voice_group.setStyleSheet("""
                QGroupBox {
                    font-size: 12pt;
                    font-weight: bold;
                    color: #7c3aed;
                    border: 2px solid #7c3aed;
                    border-radius: 5px;
                    margin-top: 10px;
                    padding-top: 10px;
                }
            """)
            voice_layout = QVBoxLayout()
            voice_text = QLabel("4. 打开 Windows 设置（Win + I）\n5. 进入：时间和语言 > 语音\n6. 查看\"语音\"部分，确认已安装中文语音包\n7. 如果没有，点击\"添加语音\"安装中文语音")
            voice_text.setWordWrap(True)
            voice_text.setStyleSheet("font-size: 11pt; padding: 5px;")
            voice_layout.addWidget(voice_text)
            voice_group.setLayout(voice_layout)
            content_layout.addWidget(voice_group)
            
            recommend_group = QGroupBox("【语音选择说明】")
            recommend_group.setStyleSheet("""
                QGroupBox {
                    font-size: 12pt;
                    font-weight: bold;
                    color: #059669;
                    border: 2px solid #059669;
                    border-radius: 5px;
                    margin-top: 10px;
                    padding-top: 10px;
                }
            """)
            recommend_layout = QVBoxLayout()
            recommend_text = QLabel("8. 程序会自动选择系统可用的中文女声\n9. 如果系统有 Microsoft Yaoyao（瑶瑶），会优先使用\n10. 如果没有，会使用其他可用的中文语音（如 Huihui、Kangkang 等）\n11. 您可以在Windows设置 > 时间和语言 > 语音中查看已安装的语音包")
            recommend_text.setWordWrap(True)
            recommend_text.setStyleSheet("font-size: 11pt; padding: 5px; color: #059669;")
            recommend_layout.addWidget(recommend_text)
            recommend_group.setLayout(recommend_layout)
            content_layout.addWidget(recommend_group)
            
            other_group = QGroupBox("【其他问题】")
            other_group.setStyleSheet("""
                QGroupBox {
                    font-size: 12pt;
                    font-weight: bold;
                    color: #7c3aed;
                    border: 2px solid #7c3aed;
                    border-radius: 5px;
                    margin-top: 10px;
                    padding-top: 10px;
                }
            """)
            other_layout = QVBoxLayout()
            other_text = QLabel("• 如果仍然无法播放，请检查控制台输出的错误信息\n• 确保已安装 pywin32：pip install pywin32\n• 当前使用的语音会在控制台中显示")
            other_text.setWordWrap(True)
            other_text.setStyleSheet("font-size: 11pt; padding: 5px;")
            other_layout.addWidget(other_text)
            other_group.setLayout(other_layout)
            content_layout.addWidget(other_group)
            
            custom_group = QGroupBox("【测试自定义内容】")
            custom_group.setStyleSheet("""
                QGroupBox {
                    font-size: 12pt;
                    font-weight: bold;
                    color: #059669;
                    border: 2px solid #059669;
                    border-radius: 5px;
                    margin-top: 10px;
                    padding-top: 10px;
                }
            """)
            custom_layout = QVBoxLayout()
            custom_text = QLabel("• 可以在\"帮助\" > \"自定义内容播放\"中设置个性化提示音")
            custom_text.setWordWrap(True)
            custom_text.setStyleSheet("font-size: 11pt; padding: 5px; color: #059669;")
            custom_layout.addWidget(custom_text)
            custom_group.setLayout(custom_layout)
            content_layout.addWidget(custom_group)
            
            content_layout.addStretch()
            scroll.setWidget(content_widget)
            layout.addWidget(scroll)
            
            btn_layout = QHBoxLayout()
            btn_layout.addStretch()
            ok_btn = QPushButton("✅ 我知道了")
            ok_btn.setStyleSheet("""
                QPushButton {
                    background-color: #7c3aed;
                    color: white;
                    border: none;
                    border-radius: 5px;
                    padding: 10px 30px;
                    font-size: 12pt;
                    font-weight: bold;
                }
                QPushButton:hover {
                    background-color: #8b5cf6;
                }
                QPushButton:pressed {
                    background-color: #6d28d9;
                }
            """)
            ok_btn.clicked.connect(dialog.close)
            btn_layout.addWidget(ok_btn)
            layout.addLayout(btn_layout)
            
            dialog.setStyleSheet("""
                QDialog {
                    background-color: #f9fafb;
                }
            """)
            
            dialog.exec_()
        except Exception as e:
            self._create_message_box("错误", f"测试语音失败：\n{str(e)}", QMessageBox.Warning).exec_()
    
    def get_custom_voice_text(self, icon_type: int) -> str:
        try:
            custom_voice = self.config.get('custom_voice', {})
            if icon_type == QSystemTrayIcon.Information:
                return custom_voice.get('success', '').strip()
            elif icon_type == QSystemTrayIcon.Warning:
                return custom_voice.get('fail', '').strip()
            else:
                return custom_voice.get('info', '').strip()
        except:
            return ''
    
    def show_custom_voice_settings(self):
        try:
            dialog = QDialog(self)
            dialog.setWindowTitle("🎵 自定义内容播放设置")
            dialog.setMinimumWidth(500)
            dialog.setMinimumHeight(400)
            
            layout = QVBoxLayout(dialog)
            
            info_label = QLabel("设置破解成功和失败时的自定义播放内容：")
            info_label.setWordWrap(True)
            layout.addWidget(info_label)
            
            success_group = QGroupBox("✅ 破解成功时播放的内容")
            success_layout = QVBoxLayout()
            success_text = QTextEdit()
            success_text.setPlaceholderText("例如：太棒了！密码找到了！")
            success_text.setMaximumHeight(80)
            custom_voice = self.config.get('custom_voice', {})
            success_text.setPlainText(custom_voice.get('success', ''))
            success_layout.addWidget(success_text)
            success_group.setLayout(success_layout)
            layout.addWidget(success_group)
            
            fail_group = QGroupBox("❌ 破解失败时播放的内容")
            fail_layout = QVBoxLayout()
            fail_text = QTextEdit()
            fail_text.setPlaceholderText("例如：很遗憾，未能找到密码")
            fail_text.setMaximumHeight(80)
            fail_text.setPlainText(custom_voice.get('fail', ''))
            fail_layout.addWidget(fail_text)
            fail_group.setLayout(fail_layout)
            layout.addWidget(fail_group)
            
            music_group = QGroupBox("🎵 自定义音乐/语音包")
            music_layout = QVBoxLayout()
            
            success_music_layout = QHBoxLayout()
            success_music_label = QLabel("✅ 成功音乐：")
            success_music_label.setMinimumWidth(100)
            success_music_path = QLineEdit()
            success_music_path.setPlaceholderText("选择音乐文件（.mp3, .wav, .ogg等）")
            success_music_path.setText(custom_voice.get('success_music', ''))
            success_music_btn = QPushButton("📁 选择")
            success_music_btn.clicked.connect(lambda: self._select_music_file(success_music_path, "success"))
            success_music_play_btn = QPushButton("▶️ 试听")
            success_music_play_btn.clicked.connect(lambda: self._play_music_file(success_music_path.text()))
            success_music_clear_btn = QPushButton("🗑️")
            success_music_clear_btn.setMaximumWidth(40)
            success_music_clear_btn.clicked.connect(lambda: success_music_path.clear())
            success_music_layout.addWidget(success_music_label)
            success_music_layout.addWidget(success_music_path, stretch=1)
            success_music_layout.addWidget(success_music_btn)
            success_music_layout.addWidget(success_music_play_btn)
            success_music_layout.addWidget(success_music_clear_btn)
            music_layout.addLayout(success_music_layout)
            
            fail_music_layout = QHBoxLayout()
            fail_music_label = QLabel("❌ 失败音乐：")
            fail_music_label.setMinimumWidth(100)
            fail_music_path = QLineEdit()
            fail_music_path.setPlaceholderText("选择音乐文件（.mp3, .wav, .ogg等）")
            fail_music_path.setText(custom_voice.get('fail_music', ''))
            fail_music_btn = QPushButton("📁 选择")
            fail_music_btn.clicked.connect(lambda: self._select_music_file(fail_music_path, "fail"))
            fail_music_play_btn = QPushButton("▶️ 试听")
            fail_music_play_btn.clicked.connect(lambda: self._play_music_file(fail_music_path.text()))
            fail_music_clear_btn = QPushButton("🗑️")
            fail_music_clear_btn.setMaximumWidth(40)
            fail_music_clear_btn.clicked.connect(lambda: fail_music_path.clear())
            fail_music_layout.addWidget(fail_music_label)
            fail_music_layout.addWidget(fail_music_path, stretch=1)
            fail_music_layout.addWidget(fail_music_btn)
            fail_music_layout.addWidget(fail_music_play_btn)
            fail_music_layout.addWidget(fail_music_clear_btn)
            music_layout.addLayout(fail_music_layout)
            
            music_group.setLayout(music_layout)
            layout.addWidget(music_group)
            
            mode_group = QGroupBox("🎛️ 播放模式")
            mode_layout = QVBoxLayout()
            
            mode_hint = QLabel("选择音乐和语音的播放方式：")
            mode_hint.setStyleSheet("color: #e9d5ff; font-size: 12pt; font-weight: 600; padding: 5px;")
            mode_layout.addWidget(mode_hint)
            
            mode_combo = QComboBox()
            mode_combo.addItem("🎵 优先音乐（有音乐只播放音乐，无音乐播放语音）")
            mode_combo.addItem("🔊 优先语音（有语音只播放语音，无语音播放音乐）")
            mode_combo.addItem("🎵🔊 同时播放（音乐和语音同时播放）")
            mode_combo.addItem("🎵 仅音乐（只播放音乐，不播放语音）")
            mode_combo.addItem("🔊 仅语音（只播放语音，不播放音乐）")
            
            play_mode = custom_voice.get('play_mode', 'music_first')
            mode_map = {
                'music_first': 0,
                'voice_first': 1,
                'both': 2,
                'music_only': 3,
                'voice_only': 4
            }
            if play_mode in mode_map:
                mode_combo.setCurrentIndex(mode_map[play_mode])
            
            mode_combo.setStyleSheet("""
                QComboBox {
                    background-color: #2a1f3d;
                    color: #ffffff;
                    border: 2px solid #7c3aed;
                    border-radius: 4px;
                    padding: 8px;
                    font-size: 11pt;
                    font-weight: 500;
                }
                QComboBox:hover {
                    background-color: #3d2b4d;
                    border-color: #8b5cf6;
                }
                QComboBox::drop-down {
                    border: none;
                    width: 30px;
                }
                QComboBox::down-arrow {
                    image: none;
                    border-left: 5px solid transparent;
                    border-right: 5px solid transparent;
                    border-top: 6px solid #ffffff;
                    margin-right: 10px;
                }
                QComboBox QAbstractItemView {
                    background-color: #2a1f3d;
                    color: #ffffff;
                    border: 2px solid #7c3aed;
                    border-radius: 4px;
                    selection-background-color: #7c3aed;
                    selection-color: #ffffff;
                    padding: 5px;
                    font-size: 11pt;
                }
                QComboBox QAbstractItemView::item {
                    padding: 8px;
                    min-height: 25px;
                }
                QComboBox QAbstractItemView::item:hover {
                    background-color: #3d2b4d;
                }
            """)
            mode_layout.addWidget(mode_combo)
            mode_group.setLayout(mode_layout)
            layout.addWidget(mode_group)
            
            hint_label = QLabel("💡 提示：\n• 留空则使用默认内容\n• 支持中文和英文\n• 支持自定义音乐文件（.mp3, .wav, .ogg等）\n• 音乐和语音会按选择的模式播放，避免同时播放造成混乱")
            hint_label.setWordWrap(True)
            hint_label.setStyleSheet("color: #e9d5ff; font-size: 11pt; padding: 12px; background-color: #3d2b4d; border-radius: 5px; font-weight: 500;")
            layout.addWidget(hint_label)
            
            button_layout = QHBoxLayout()
            button_layout.addStretch()
            
            test_btn = QPushButton("🔊 测试成功语音")
            test_btn.clicked.connect(lambda: self._test_custom_voice(success_text.toPlainText()))
            button_layout.addWidget(test_btn)
            
            test_fail_btn = QPushButton("🔊 测试失败语音")
            test_fail_btn.clicked.connect(lambda: self._test_custom_voice(fail_text.toPlainText()))
            button_layout.addWidget(test_fail_btn)
            
            save_btn = QPushButton("💾 保存")
            save_btn.clicked.connect(lambda: self._save_custom_voice(
                success_text.toPlainText(), 
                fail_text.toPlainText(), 
                success_music_path.text(),
                fail_music_path.text(),
                mode_combo.currentIndex(),
                dialog
            ))
            button_layout.addWidget(save_btn)
            
            clear_btn = QPushButton("🗑️ 清空")
            clear_btn.clicked.connect(lambda: self._clear_custom_voice(success_text, fail_text))
            button_layout.addWidget(clear_btn)
            
            cancel_btn = QPushButton("取消")
            cancel_btn.clicked.connect(dialog.close)
            button_layout.addWidget(cancel_btn)
            
            layout.addLayout(button_layout)
            
            dialog.setStyleSheet("""
                QDialog {
                    background-color: #1e1b2e;
                }
                QLabel {
                    color: #ffffff;
                    font-size: 12pt;
                    font-weight: 500;
                }
                QGroupBox {
                    color: #a855f7;
                    font-size: 12pt;
                    font-weight: bold;
                    border: 2px solid #7c3aed;
                    border-radius: 8px;
                    margin-top: 10px;
                    padding-top: 15px;
                    background-color: #2a1f3d;
                }
                QGroupBox::title {
                    subcontrol-origin: margin;
                    left: 10px;
                    padding: 0 8px;
                    color: #a855f7;
                    font-weight: bold;
                }
                QTextEdit {
                    background-color: #ffffff;
                    color: #000000;
                    border: 2px solid #7c3aed;
                    border-radius: 4px;
                    padding: 8px;
                    font-size: 11pt;
                    font-weight: 500;
                }
                QLineEdit {
                    background-color: #ffffff;
                    color: #000000;
                    border: 2px solid #7c3aed;
                    border-radius: 4px;
                    padding: 8px;
                    font-size: 11pt;
                    font-weight: 500;
                }
                QLineEdit::placeholder {
                    color: #888888;
                }
                QPushButton {
                    background-color: #7c3aed;
                    color: #ffffff;
                    border: none;
                    border-radius: 4px;
                    padding: 6px 15px;
                    font-size: 10pt;
                }
                QPushButton:hover {
                    background-color: #8b5cf6;
                }
                QPushButton:pressed {
                    background-color: #6d28d9;
                }
            """)
            
            dialog.exec_()
        except Exception as e:
            self._create_message_box("错误", f"打开设置对话框失败：\n{str(e)}", QMessageBox.Warning).exec_()
    
    def _test_custom_voice(self, text: str):
        if not text.strip():
            self._create_message_box("提示", "请输入要测试的内容", QMessageBox.Information).exec_()
            return
        try:
            if TTS_AVAILABLE:
                self.speak_text(text, voice_gender="female")
                self._create_message_box("测试", f"正在播放：\n{text}", QMessageBox.Information).exec_()
            else:
                self._create_message_box("提示", "语音功能不可用\n\n请安装 pywin32:\npip install pywin32", QMessageBox.Warning).exec_()
        except Exception as e:
            self._create_message_box("错误", f"测试失败：\n{str(e)}", QMessageBox.Warning).exec_()
    
    def _save_custom_voice(self, success_text: str, fail_text: str, success_music: str = "", fail_music: str = "", play_mode_index: int = 0, dialog: QDialog = None):
        try:
            if 'custom_voice' not in self.config:
                self.config['custom_voice'] = {}
            
            self.config['custom_voice']['success'] = success_text.strip()
            self.config['custom_voice']['fail'] = fail_text.strip()
            self.config['custom_voice']['success_music'] = success_music.strip() if success_music else ""
            self.config['custom_voice']['fail_music'] = fail_music.strip() if fail_music else ""
            
            mode_map = {
                0: 'music_first',
                1: 'voice_first',
                2: 'both',
                3: 'music_only',
                4: 'voice_only'
            }
            self.config['custom_voice']['play_mode'] = mode_map.get(play_mode_index, 'music_first')
            
            if config_manager.save_config(self.config):
                msg = "自定义内容已保存！\n\n"
                msg += "破解成功时会播放：\n"
                msg += f"  • 文本：{success_text.strip() if success_text.strip() else '默认内容'}\n"
                if success_music and success_music.strip():
                    msg += f"  • 音乐：{os.path.basename(success_music.strip())}\n"
                msg += "\n破解失败时会播放：\n"
                msg += f"  • 文本：{fail_text.strip() if fail_text.strip() else '默认内容'}\n"
                if fail_music and fail_music.strip():
                    msg += f"  • 音乐：{os.path.basename(fail_music.strip())}"
                self._create_message_box("成功", msg, QMessageBox.Information).exec_()
                if dialog:
                    dialog.close()
            else:
                self._create_message_box("错误", "保存失败，请重试", QMessageBox.Warning).exec_()
        except Exception as e:
            self._create_message_box("错误", f"保存失败：\n{str(e)}", QMessageBox.Warning).exec_()
    
    def _select_music_file(self, line_edit: QLineEdit, music_type: str):
        try:
            file_path, _ = QFileDialog.getOpenFileName(
                self,
                f"选择{'成功' if music_type == 'success' else '失败'}音乐文件",
                "",
                "音频文件 (*.mp3 *.wav *.ogg *.m4a *.flac *.aac *.ncm);;所有文件 (*.*)"
            )
            if file_path:
                line_edit.setText(file_path)
        except Exception as e:
            self._create_message_box("错误", f"选择文件失败：\n{str(e)}", QMessageBox.Warning).exec_()
    
    def _play_music_file(self, file_path: str):
        if not file_path or not os.path.exists(file_path):
            self._create_message_box("提示", "请先选择有效的音乐文件", QMessageBox.Information).exec_()
            return
        
        try:
            if not hasattr(self, 'media_player'):
                self.media_player = QMediaPlayer()
            
            url = QUrl.fromLocalFile(file_path)
            content = QMediaContent(url)
            self.media_player.setMedia(content)
            self.media_player.play()
            
            self._create_message_box("播放", f"正在播放：\n{os.path.basename(file_path)}", QMessageBox.Information).exec_()
        except Exception as e:
            if platform.system() == "Windows" and SOUND_AVAILABLE:
                try:
                    winsound.PlaySound(file_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                    self._create_message_box("播放", f"正在播放：\n{os.path.basename(file_path)}", QMessageBox.Information).exec_()
                except:
                    self._create_message_box("错误", f"播放失败：\n不支持此音频格式或文件损坏", QMessageBox.Warning).exec_()
            else:
                self._create_message_box("错误", f"播放失败：\n{str(e)}", QMessageBox.Warning).exec_()
    
    def play_custom_music(self, icon_type: int):
        try:
            custom_voice = self.config.get('custom_voice', {})
            music_path = None
            
            music_type = ""
            if icon_type == QSystemTrayIcon.Information:
                music_path = custom_voice.get('success_music', '').strip()
                music_type = "成功音乐"
            elif icon_type == QSystemTrayIcon.Warning:
                music_path = custom_voice.get('fail_music', '').strip()
                music_type = "失败音乐"
            
            if music_path and os.path.exists(music_path):
                music_name = os.path.basename(music_path)
                self.log(f"🎵 播放{music_type}: {music_name}", "INFO")
                
                if music_path.lower().endswith('.ncm'):
                    print("⚠️ .ncm格式不支持直接播放，请先转换为普通音频格式（如.mp3）")
                    self.log(f"⚠️ .ncm格式不支持直接播放，请先转换为普通音频格式: {music_name}", "WARNING")
                    return
                
                if platform.system() == "Windows" and SOUND_AVAILABLE and music_path.lower().endswith('.wav'):
                    try:
                        winsound.PlaySound(music_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
                        self.log(f"✅ {music_type}播放成功 (winsound)", "SUCCESS")
                        return
                    except Exception as e:
                        print(f"winsound播放失败: {e}")
                        self.log(f"❌ winsound播放失败: {e}", "ERROR")
                
                try:
                    if not hasattr(self, 'media_player'):
                        self.media_player = QMediaPlayer()
                    
                    url = QUrl.fromLocalFile(music_path)
                    content = QMediaContent(url)
                    self.media_player.setMedia(content)
                    
                    if self.media_player.mediaStatus() != QMediaPlayer.NoMedia:
                        self.media_player.play()
                        self.log(f"✅ {music_type}播放成功 (QMediaPlayer)", "SUCCESS")
                    else:
                        if platform.system() == "Windows" and SOUND_AVAILABLE:
                            if not music_path.lower().endswith('.wav'):
                                print(f"⚠️ 音频格式可能不支持，建议使用.wav格式: {music_name}")
                                self.log(f"⚠️ 音频格式可能不支持，建议使用.wav格式: {music_name}", "WARNING")
                except Exception as e:
                    error_msg = str(e)
                    if "DirectShow" not in error_msg and "0x80040266" not in error_msg:
                        print(f"播放自定义音乐失败: {error_msg}")
                        self.log(f"❌ 播放自定义音乐失败: {error_msg}", "ERROR")
                    else:
                        print(f"⚠️ 音频播放遇到编解码器问题，建议使用.wav格式: {music_name}")
                        self.log(f"⚠️ 音频播放遇到编解码器问题，建议使用.wav格式: {music_name}", "WARNING")
        except Exception as e:
            print(f"播放自定义音乐失败: {e}")
            self.log(f"❌ 播放自定义音乐失败: {e}", "ERROR")
    
    def _clear_custom_voice(self, success_text: QTextEdit, fail_text: QTextEdit):
        reply = QMessageBox.question(self, "确认", "确定要清空所有自定义内容吗？", 
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if reply == QMessageBox.Yes:
            success_text.clear()
            fail_text.clear()
            if 'custom_voice' in self.config:
                self.config['custom_voice'] = {'success': '', 'fail': ''}
                config_manager.save_config(self.config)
    
    def show_notification(self, title: str, message: str, icon_type: int = QSystemTrayIcon.Information, duration: int = 5000, play_sound: bool = True, speak_text: str = None):
        try:
            custom_voice = self.config.get('custom_voice', {})
            play_mode = custom_voice.get('play_mode', 'music_first')
            
            music_path = None
            if icon_type == QSystemTrayIcon.Information:
                music_path = custom_voice.get('success_music', '').strip()
            elif icon_type == QSystemTrayIcon.Warning:
                music_path = custom_voice.get('fail_music', '').strip()
            
            has_custom_music = music_path and os.path.exists(music_path)
            
            if speak_text is None:
                custom_text = self.get_custom_voice_text(icon_type)
                if custom_text:
                    speak_text = custom_text
                else:
                    if icon_type == QSystemTrayIcon.Information:
                        speak_text = "恭喜你破解成功！"
                    elif icon_type == QSystemTrayIcon.Warning:
                        speak_text = "破解失败，未找到密码"
                    else:
                        speak_text = "收到新通知"
            
            has_custom_text = speak_text and speak_text.strip()
            
            mode_names = {
                'music_first': '优先音乐',
                'voice_first': '优先语音',
                'both': '同时播放',
                'music_only': '仅音乐',
                'voice_only': '仅语音'
            }
            mode_display = mode_names.get(play_mode, '优先音乐')
            self.log(f"🎛️ 播放模式: {mode_display}", "INFO")
            
            if play_sound:
                if play_mode == 'music_only':
                    if has_custom_music:
                        self.play_custom_music(icon_type)
                    else:
                        if icon_type == QSystemTrayIcon.Information:
                            self.play_sound("success")
                        elif icon_type == QSystemTrayIcon.Warning:
                            self.play_sound("fail")
                        else:
                            self.play_sound("info")
                
                elif play_mode == 'voice_only':
                    if has_custom_text:
                        self.speak_text(speak_text, voice_gender="female")
                    else:
                        if speak_text:
                            self.speak_text(speak_text, voice_gender="female")
                
                elif play_mode == 'both':
                    if has_custom_music:
                        self.play_custom_music(icon_type)
                    else:
                        if icon_type == QSystemTrayIcon.Information:
                            self.play_sound("success")
                        elif icon_type == QSystemTrayIcon.Warning:
                            self.play_sound("fail")
                        else:
                            self.play_sound("info")
                    if has_custom_text or speak_text:
                        self.speak_text(speak_text, voice_gender="female")
                
                elif play_mode == 'voice_first':
                    if has_custom_text:
                        self.speak_text(speak_text, voice_gender="female")
                    elif has_custom_music:
                        self.play_custom_music(icon_type)
                    else:
                        if icon_type == QSystemTrayIcon.Information:
                            self.play_sound("success")
                        elif icon_type == QSystemTrayIcon.Warning:
                            self.play_sound("fail")
                        else:
                            self.play_sound("info")
                        if speak_text:
                            self.speak_text(speak_text, voice_gender="female")
                
                else:
                    if has_custom_music:
                        self.play_custom_music(icon_type)
                    elif has_custom_text:
                        self.speak_text(speak_text, voice_gender="female")
                    else:
                        if icon_type == QSystemTrayIcon.Information:
                            self.play_sound("success")
                        elif icon_type == QSystemTrayIcon.Warning:
                            self.play_sound("fail")
                        else:
                            self.play_sound("info")
                        if speak_text:
                            self.speak_text(speak_text, voice_gender="female")
            elif has_custom_text:
                if play_mode in ['voice_only', 'voice_first', 'both']:
                    self.speak_text(speak_text, voice_gender="female")
            
            if self.tray_icon and self.tray_icon.isSystemTrayAvailable():
                self.tray_icon.showMessage(title, message, icon_type, duration)
        except Exception as e:
            print(f"显示通知失败: {e}")
        
    def _create_message_box(self, title, text, icon=QMessageBox.Information, buttons=QMessageBox.Ok):
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle(title)
        msg_box.setText(text)
        msg_box.setIcon(icon)
        msg_box.setStandardButtons(buttons)
        msg_box.setTextFormat(Qt.PlainText)
        msg_box.setMinimumWidth(450)
        
        msg_box.setStyleSheet("""
            QMessageBox {
                background-color: #ffffff;
                min-width: 450px;
            }
            QMessageBox QLabel {
                color: #1a1a1a;
                font-size: 11pt;
                font-weight: 500;
                background-color: transparent;
                min-width: 400px;
                max-width: 600px;
            }
            QMessageBox QPushButton {
                background-color: #00b8d4;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-weight: bold;
                font-size: 10pt;
                min-width: 80px;
            }
            QMessageBox QPushButton:hover {
                background-color: #00d4ff;
            }
        """)
        return msg_box
    
    def show_about(self):
        author = self.get_personalized_author()
        qq = self.get_personalized_qq()

        dialog = QDialog(self)
        dialog.setWindowTitle("关于 - 压缩包密码恢复工具")
        dialog.setModal(True)
        dialog.resize(640, 520)
        dialog.setStyleSheet("""
            QDialog { background-color: #f3f6fb; }
            QLabel#titleLabel { color: #1d4ed8; font-size: 24px; font-weight: 800; }
            QLabel#tagLabel { color: #334155; font-size: 12px; }
            QLabel#infoLine { color: #0f172a; font-size: 16px; }
            QLabel#descLabel { color: #1f2937; font-size: 14px; line-height: 1.8; }
            QLabel#footerLabel { color: #64748b; font-size: 12px; }
            QPushButton {
                border: none;
                border-radius: 10px;
                padding: 10px 18px;
                font-size: 14px;
                font-weight: 700;
                color: white;
                background-color: #2563eb;
                min-width: 98px;
            }
            QPushButton:hover { background-color: #1d4ed8; }
            QPushButton#closeBtn { background-color: #7c3aed; }
            QPushButton#closeBtn:hover { background-color: #6d28d9; }
            QFrame#card {
                background: #ffffff;
                border: 1px solid #dbe3ef;
                border-radius: 14px;
            }
            QFrame#infoCard {
                background: #f8fbff;
                border: 1px solid #dbeafe;
                border-radius: 10px;
            }
            QFrame#descCard {
                background: #f8fafc;
                border: 1px solid #e2e8f0;
                border-radius: 10px;
            }
        """)

        root = QVBoxLayout(dialog)
        root.setContentsMargins(18, 18, 18, 16)
        root.setSpacing(12)

        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(20, 18, 20, 18)
        card_layout.setSpacing(12)

        title = QLabel("压缩包密码恢复工具")
        title.setObjectName("titleLabel")
        title.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(title)

        tags = QLabel("Version v1.1.3   ·   Platform Windows   ·   Engine GPU / AI")
        tags.setObjectName("tagLabel")
        tags.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(tags)

        info_card = QFrame()
        info_card.setObjectName("infoCard")
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(14, 12, 14, 12)
        info_layout.setSpacing(7)
        for line in [
            "版本：v1.1.3",
            f"作者：DeZai",
            
            "发布日期：2026年"
        ]:
            lb = QLabel(line)
            lb.setObjectName("infoLine")
            info_layout.addWidget(lb)
        card_layout.addWidget(info_card)

        desc_card = QFrame()
        desc_card.setObjectName("descCard")
        desc_layout = QVBoxLayout(desc_card)
        desc_layout.setContentsMargins(14, 12, 14, 12)
        desc_layout.setSpacing(8)

        desc1 = QLabel("本程序支持多模式密码恢复、进度保存与统计分析，持续优化稳定性与体验。")
        desc1.setWordWrap(True)
        desc1.setObjectName("descLabel")
        desc_layout.addWidget(desc1)

        card_layout.addWidget(desc_card)

        footer = QLabel("© 2026 压缩包密码恢复工具. All rights reserved。")
        footer.setObjectName("footerLabel")
        footer.setAlignment(Qt.AlignCenter)
        card_layout.addWidget(footer)

        root.addWidget(card)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        close_btn = QPushButton("关闭")
        close_btn.setObjectName("closeBtn")
        close_btn.clicked.connect(dialog.accept)
        btn_row.addWidget(close_btn)

        root.addLayout(btn_row)
        dialog.exec_()
    
    def load_personalization_config(self):
        try:
            personalization = self.config.get('personalization', {})
            if not isinstance(personalization, dict):
                personalization = {}

            default_slogan_zh = '愿你在平凡生活里，也能找到自己的光'
            slogan_zh = personalization.get('homepage_slogan_zh', default_slogan_zh).strip() or default_slogan_zh
            slogan_en = personalization.get('homepage_slogan_en', 'A time will come to ride the wind and cleave the waves; I\'ll set my cloud-like sail to cross the sea which raves.')
            self.texts['author'] = {'zh': slogan_zh, 'en': slogan_en}
            personalization['homepage_slogan_zh'] = slogan_zh
            self.config['personalization'] = personalization
            config_manager.save_config(self.config)
        except Exception as e:
            print(f"加载个性化配置失败: {e}")
    
    def get_personalized_slogan(self):
        try:
            personalization = self.config.get('personalization', {})
            if not isinstance(personalization, dict):
                personalization = {}
            slogan = personalization.get('homepage_slogan_zh', '愿你在平凡生活里，也能找到自己的光')
            slogan = slogan.strip() if isinstance(slogan, str) else ''
            if slogan:
                return slogan
            return '愿你在平凡生活里，也能找到自己的光'
        except Exception:
            return '愿你在平凡生活里，也能找到自己的光'
    
    def get_personalized_author(self):
        try:
            personalization = self.config.get('personalization', {})
            if personalization:
                return personalization.get('about_author', 'DeZai')
            return 'DeZai'
        except Exception:
            return 'DeZai'
    
    def get_personalized_qq(self):
        try:
            personalization = self.config.get('personalization', {})
            if personalization:
                return personalization.get('about_qq', '')
            return ''
        except Exception:
            return ''
    
    def show_personalization_dialog(self):
        dialog = PersonalizationDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            self.config = config_manager.load_config()
            self.load_personalization_config()
            if hasattr(self, 'author_label'):
                personalized_slogan = self.get_personalized_slogan()
                self.author_label.setText(personalized_slogan)
    
    def show_announcement(self):
        from PyQt5.QtWidgets import QDialog, QHBoxLayout, QVBoxLayout, QListWidget, QTextBrowser, QPushButton, QLabel

        dialog = QDialog(self)
        dialog.setWindowTitle("公告 - 压缩包密码恢复工具")
        dialog.setModal(True)
        dialog.resize(1100, 720)
        dialog.setStyleSheet("""
            QDialog {
                background-color: #f5f5f5;
            }
            QListWidget {
                background-color: #ffffff;
                border: 1px solid #d0d0d0;
                border-radius: 6px;
                font-size: 11pt;
                padding: 4px;
            }
            QListWidget::item {
                padding: 10px 8px;
                border-radius: 4px;
                margin: 2px 0;
            }
            QListWidget::item:selected {
                background-color: #e3f2fd;
                color: #1565c0;
                font-weight: bold;
            }
            QTextBrowser {
                background-color: #ffffff;
                border: 1px solid #d0d0d0;
                border-radius: 6px;
                padding: 12px;
                font-size: 11pt;
                color: #1a1a1a;
            }
            QPushButton {
                background-color: #00b8d4;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-weight: bold;
                font-size: 10pt;
                min-width: 90px;
            }
            QPushButton:hover {
                background-color: #00d4ff;
            }
        """)

        main_layout = QVBoxLayout(dialog)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(10)

        title = QLabel("📢 公告中心（点击左侧分类查看对应内容）")
        title.setStyleSheet("color:#e67e22; font-size:14pt; font-weight:bold; padding:4px 0;")
        main_layout.addWidget(title)

        content_layout = QHBoxLayout()
        content_layout.setSpacing(12)
        main_layout.addLayout(content_layout, stretch=1)

        category_list = QListWidget()
        category_list.setMinimumWidth(250)
        content_layout.addWidget(category_list, stretch=0)

        content_browser = QTextBrowser()
        content_layout.addWidget(content_browser, stretch=1)

        sections = {
            "使用注意事项": """
                <div style='background-color:#fff3cd; padding:15px; border-radius:8px; border-left:4px solid #f39c12;'>
                    <h3 style='margin-top:0; color:#f39c12;'>使用注意事项</h3>
                    <ul style='line-height:1.9; color:#856404; padding-left:22px;'>
                        <li>本工具仅用于恢复您本人或已获得明确授权的压缩包密码</li>
                        <li>使用前请确认您对目标文件拥有合法访问与恢复权限</li>
                        <li>破解过程可能持续占用CPU/GPU资源，请注意设备散热与电源稳定</li>
                        <li>GPU加速模式会进行温度保护，但仍建议避免长时间无人值守运行</li>
                        <li>密码恢复成功率受密码复杂度、长度与字符集影响，不保证100%成功</li>
                        <li>恢复出的密码请妥善保管，仅用于文件解锁与数据恢复</li>
                    </ul>
                </div>
            """,
            "使用技巧与建议": """
                <div style='background-color:#d1ecf1; padding:15px; border-radius:8px; border-left:4px solid #3498db;'>
                    <h3 style='margin-top:0; color:#3498db;'>使用技巧与建议</h3>
                    <ul style='line-height:1.9; color:#0c5460; padding-left:22px;'>
                        <li><b>优先使用字典破解</b>：速度更快、效率更高，适合简单密码</li>
                        <li><b>AI智能破解</b>：适合复杂密码，对规律性密码效果显著</li>
                        <li><b>GPU加速破解</b>：充分利用显卡性能，大幅提升破解速度</li>
                        <li><b>定期保存进度</b>：避免意外中断导致进度丢失</li>
                        <li><b>使用统计功能</b>：查看破解历史记录和成功率</li>
                        <li><b>文件分析功能</b>：了解文件加密情况，合理选择破解策略</li>
                        <li><b>密码强度分析</b>：评估已破解密码的安全性</li>
                        <li><b>合理设置参数</b>：根据密码长度和复杂度选择合适的字符集和长度范围</li>
                    </ul>
                </div>
            """,
            "严禁行为": """
                <div style='background-color:#f8d7da; padding:15px; border-radius:8px; border-left:4px solid #e74c3c;'>
                    <h3 style='margin-top:0; color:#e74c3c;'>严禁行为</h3>
                    <ul style='line-height:1.9; color:#721c24; padding-left:22px;'>
                        <li>严禁破解他人文件，未经授权破解属于违法行为</li>
                        <li>严禁用于破解他人账户、系统或网络设备</li>
                        <li>严禁用于商业间谍、数据窃取等非法活动</li>
                        <li>严禁用于破解受版权保护的数字内容</li>
                        <li>严禁用于破解政府、企业或组织的机密文件</li>
                        <li>严禁将破解结果用于敲诈、勒索等犯罪行为</li>
                        <li>严禁将本工具用于任何形式的网络攻击</li>
                        <li>严禁将本工具分发给他人用于非法目的</li>
                    </ul>
                </div>
            """,
            "法律责任": """
                <div style='background-color:#e2e3e5; padding:15px; border-radius:8px; border-left:4px solid #6c757d;'>
                    <h3 style='margin-top:0; color:#495057;'>法律责任</h3>
                    <ul style='line-height:1.9; color:#383d41; padding-left:22px;'>
                        <li>若对未授权文件进行密码恢复尝试，相关法律责任由使用者自行承担</li>
                        <li>本工具仅提供密码恢复技术功能，不提供任何规避授权的服务</li>
                        <li>开发者不对使用者的非法用途承担责任</li>
                        <li>使用本工具即视为您已确认：目标文件属于本人或已获得合法授权</li>
                    </ul>
                </div>
            """,
            "技术支持与反馈": f"""
                <div style='background-color:#d4edda; padding:15px; border-radius:8px; border-left:4px solid #27ae60;'>
                    <h3 style='margin-top:0; color:#27ae60;'>技术支持与反馈</h3>
                    <p style='line-height:1.9; color:#155724;'>
                        如有问题、建议或需要技术支持，欢迎联系：<br>
                        
                        
                        <b>反馈方式：</b>请通过项目仓库 Issues 提交
                    </p>
                </div>
            """
        }

        for name in sections.keys():
            category_list.addItem(name)

        def on_section_changed():
            item = category_list.currentItem()
            if not item:
                return
            key = item.text()
            content_browser.setHtml(sections.get(key, ""))

        category_list.currentItemChanged.connect(lambda _cur, _prev: on_section_changed())

        if category_list.count() > 0:
            category_list.setCurrentRow(0)
            on_section_changed()

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dialog.accept)
        btn_row.addWidget(close_btn)

        main_layout.addLayout(btn_row)

        dialog.exec_()
    
    def show_documentation(self):
        from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QTextBrowser, 
                                     QPushButton, QScrollArea, QSplitter, QTreeWidget, 
                                     QTreeWidgetItem, QWidget)
        from PyQt5.QtCore import Qt
        from PyQt5.QtGui import QFont
        
        author = self.get_personalized_author()
        qq = self.get_personalized_qq()
        
        dialog = QDialog(self)
        dialog.setWindowTitle("📖 使用文档 - 压缩包密码恢复工具")
        dialog.setModal(True)
        dialog.resize(1200, 800)
        dialog.setStyleSheet("""
            QDialog {
                background-color: #f5f5f5;
            }
        """)
        
        main_layout = QHBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        dialog.setLayout(main_layout)
        
        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        main_layout.addWidget(splitter)
        
        nav_tree = QTreeWidget()
        nav_tree.setHeaderLabel("目录")
        nav_tree.setMaximumWidth(300)
        nav_tree.setMinimumWidth(250)
        nav_tree.setStyleSheet("""
            QTreeWidget {
                background-color: #ffffff;
                border: 1px solid #d0d0d0;
                font-size: 11pt;
            }
            QTreeWidget::item {
                padding: 5px;
                border-bottom: 1px solid #f0f0f0;
            }
            QTreeWidget::item:selected {
                background-color: #e3f2fd;
                color: #1976d2;
            }
            QTreeWidget::item:hover {
                background-color: #f5f5f5;
            }
        """)
        
        def create_tree_item(parent, text, anchor=None):
            item = QTreeWidgetItem(parent)
            item.setText(0, text)
            if anchor:
                item.setData(0, Qt.UserRole, anchor)
            return item
        
        root = nav_tree.invisibleRootItem()
        
        intro_item = create_tree_item(root, "1. 程序介绍", "#intro")
        
        features_item = create_tree_item(root, "2. 功能特点", "#features")
        create_tree_item(features_item, "2.1 支持的文件格式", "#features_format")
        create_tree_item(features_item, "2.2 破解模式", "#features_modes")
        create_tree_item(features_item, "2.3 其他功能", "#features_other")
        
        quickstart_item = create_tree_item(root, "3. 快速开始", "#quickstart")
        
        modes_item = create_tree_item(root, "4. 破解模式详解", "#modes")
        create_tree_item(modes_item, "4.1 暴力破解模式", "#brute")
        create_tree_item(modes_item, "4.1.1 参数与性能风险", "#brute_safe")
        create_tree_item(modes_item, "4.1.2 合法使用说明", "#legal_use")
        create_tree_item(modes_item, "4.1.3 后缀与格式注意", "#suffix_notice")
        create_tree_item(modes_item, "4.2 字典破解模式", "#dict")
        create_tree_item(modes_item, "4.3 AI智能破解模式", "#ai")
        create_tree_item(modes_item, "4.4 GPU加速破解模式", "#gpu")
        
        settings_item = create_tree_item(root, "5. 参数设置", "#settings")
        create_tree_item(settings_item, "5.1 暴力破解参数", "#settings_brute")
        create_tree_item(settings_item, "5.2 字典文件设置", "#settings_dict")
        
        features_detail_item = create_tree_item(root, "6. 功能详解", "#features_detail")
        create_tree_item(features_detail_item, "6.1 文件分析", "#feature_analyze")
        create_tree_item(features_detail_item, "6.2 统计功能", "#feature_stats")
        create_tree_item(features_detail_item, "6.3 进度管理", "#feature_progress")
        create_tree_item(features_detail_item, "6.4 密码分析", "#feature_password")
        create_tree_item(features_detail_item, "6.5 本地帮助", "#feature_update")
        create_tree_item(features_detail_item, "6.6 心电图实时监控（v1.0.9新增）", "#feature_ecg")
        create_tree_item(features_detail_item, "6.7 实时性能监控（v1.0.9新增）", "#feature_performance")
        create_tree_item(features_detail_item, "6.8 快捷键系统（v1.0.9新增）", "#feature_shortcuts")
        create_tree_item(features_detail_item, "6.9 新手引导（v1.0.9新增）", "#feature_guide")
        
        voice_music_item = create_tree_item(root, "7. 语音和音乐功能", "#voice_music")
        create_tree_item(voice_music_item, "7.1 功能简介", "#voice_music_intro")
        create_tree_item(voice_music_item, "7.2 设置方法", "#voice_music_settings")
        create_tree_item(voice_music_item, "7.3 使用说明", "#voice_music_usage")
        create_tree_item(voice_music_item, "7.4 使用技巧", "#voice_music_tips")
        create_tree_item(voice_music_item, "7.5 常见问题", "#voice_music_troubleshooting")
        
        tips_item = create_tree_item(root, "8. 使用技巧", "#tips")
        create_tree_item(tips_item, "8.1 提高破解效率", "#tips_efficiency")
        create_tree_item(tips_item, "8.2 破解策略建议", "#tips_strategy")
        create_tree_item(tips_item, "8.3 注意事项", "#tips_notes")
        
        faq_item = create_tree_item(root, "9. 常见问题", "#faq")
        create_tree_item(faq_item, "9.1 破解速度很慢怎么办？", "#faq_slow")
        create_tree_item(faq_item, "9.2 破解失败怎么办？", "#faq_fail")
        create_tree_item(faq_item, "9.3 如何提高破解成功率？", "#faq_success")
        create_tree_item(faq_item, "9.4 程序卡住了怎么办？", "#faq_freeze")
        create_tree_item(faq_item, "9.5 GPU加速相关问题", "#faq_gpu")
        create_tree_item(faq_item, "9.6 如何获取新版本？", "#faq_update")
        create_tree_item(faq_item, "9.7 技术支持", "#faq_feedback")
        
        nav_tree.expandAll()
        
        text_browser = QTextBrowser()
        text_browser.setReadOnly(True)
        text_browser.setOpenExternalLinks(False)
        text_browser.setStyleSheet("""
            QTextBrowser {
                border: 1px solid #d0d0d0;
                background-color: #ffffff;
                padding: 20px;
                color: #1a1a1a;
                font-size: 12pt;
            }
        """)
        

        close_btn = QPushButton("关闭")
        close_btn.setMinimumWidth(100)
        close_btn.setMinimumHeight(35)
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                font-size: 11pt;
                font-weight: bold;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        close_btn.clicked.connect(dialog.close)
        
        right_widget = QWidget()
        right_layout = QVBoxLayout()
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)
        right_widget.setLayout(right_layout)
        right_layout.addWidget(text_browser)
        
        btn_layout = QHBoxLayout()
        btn_layout.setContentsMargins(0, 8, 0, 0)
        btn_layout.addStretch()
        btn_layout.addWidget(close_btn)
        btn_layout.addStretch()
        right_layout.addLayout(btn_layout)
        
        splitter.addWidget(nav_tree)
        splitter.addWidget(right_widget)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([250, 950])
        
        def on_item_clicked(item, column):
            anchor = item.data(0, Qt.UserRole)
            if anchor:
                anchor_name = anchor.replace('#', '')
                text_browser.scrollToAnchor(anchor_name)
        
        nav_tree.itemClicked.connect(on_item_clicked)
        
        doc_text = """
        <html>
        <head>
            <style>
                body { font-family: 'Microsoft YaHei', Arial, sans-serif; line-height: 1.8; background-color: #ffffff; color: #1a1a1a; }
                h1 { color: #2196f3; text-align: center; font-size: 24pt; font-weight: bold; }
                h2 { color: #1a1a1a; font-size: 18pt; font-weight: bold; margin-top: 20px; border-bottom: 2px solid #2196f3; padding-bottom: 5px; }
                h3 { color: #2c3e50; font-size: 14pt; font-weight: bold; margin-top: 15px; }
                h4 { color: #34495e; font-size: 13pt; font-weight: bold; margin-top: 12px; }
                p { font-size: 12pt; margin: 10px 0; color: #1a1a1a; }
                ul, ol { font-size: 12pt; margin: 10px 0; padding-left: 30px; color: #1a1a1a; }
                li { margin: 5px 0; color: #1a1a1a; }
                code { background-color: #f5f5f5; padding: 2px 6px; border-radius: 3px; font-family: 'Consolas', monospace; color: #1a1a1a; }
                .highlight { background-color: #fff3cd; padding: 2px 4px; color: #1a1a1a; }
                .warning { color: #e67e22; font-weight: bold; }
                .success { color: #27ae60; font-weight: bold; }
                .info { color: #2196f3; font-weight: bold; }
            </style>
        </head>
        <body>
            <h1>压缩包密码恢复工具 | 使用文档</h1>


            <p style="text-align: center; color: #7f8c8d; font-size: 11pt; margin-top: 10px;">
                提示：点击左侧目录中的任意章节，可直接跳转到对应内容。
            </p>
            
            <h2 id="intro">1. 程序介绍</h2>
            <p style="background-color: #e3f2fd; padding: 15px; border-radius: 8px; border-left: 4px solid #2196f3;">
                <strong>压缩包密码恢复工具 v1.1.3</strong>是一款功能强大的密码恢复程序，支持多种文件格式的密码破解，目前支持<strong>ZIP、7Z、RAR</strong>三种格式。
                程序提供了多种破解模式，从简单的暴力破解到智能AI破解，再到高性能GPU加速破解，满足不同场景的需求。
                <strong>ZIP、7Z、RAR</strong>这三个格式已经过严格测试，完全能正常识别密码正确，破解成功。
                本软件是一个<strong>合法的密码恢复工具</strong>，旨在帮助用户恢复自己拥有的加密文件密码。
                <strong>v1.1.3版本</strong>优化了RAR和7Z格式破解，立即显示尝试密码，严格按照参数进行破解，修复进度加载溢出问题，让密码恢复变得更加可靠和高效。
            </p>
            
            <div style="background-color: #e8f5e9; padding: 15px; border-radius: 8px; border-left: 4px solid #4caf50; margin: 15px 0;">
                <h3 style="color: #2e7d32; margin-top: 0;"> v1.1.3 版本亮点</h3>
                <ul style="margin: 8px 0; padding-left: 25px; line-height: 1.7; color: #1b5e20;">
                    <li><strong>RAR和7Z格式优化</strong>：立即显示每个尝试的密码，实时反馈破解进度</li>
                    <li><strong>参数严格验证</strong>：确保严格按照用户选择的字符集和长度范围进行破解</li>
                    <li><strong>进度加载修复</strong>：修复大数值进度条溢出问题，支持任意大小的密码组合数</li>
                    <li><strong>密码长度扩展</strong>：支持1-11位密码，覆盖更广泛的密码长度范围</li>
                    <li><strong>继续破解优化</strong>：智能判断参数一致性，自动选择继续破解或重新开始</li>
                    <li><strong>实时显示优化</strong>：所有破解模式都会立即显示当前尝试的密码</li>
                </ul>
            </div>
            
            <h2 id="features">2. 功能特点</h2>
            <h3>2.1 支持的文件格式</h3>
            <ul>
                <li><span class="success"> ZIP压缩文件</span> - 支持标准ZIP格式，兼容性好，<strong>已通过严格测试，完全能正常识别密码</strong></li>
                <li><span class="success"> 7Z压缩文件</span> - 支持7-Zip格式，验证机制完善，<strong>已通过严格测试，完全能正常识别密码</strong></li>
                <li><span class="success"> RAR压缩文件</span> - 支持RAR格式，<strong>已通过严格测试，完全能正常识别密码</strong></li>
            </ul>
            <p style="background-color: #e3f2fd; padding: 12px; border-radius: 5px; border-left: 4px solid #2196f3; color: #1565c0;">
                <strong> 格式支持说明：</strong><br>
                <strong>ZIP、7Z、RAR</strong> 这三个格式已经过严格测试，完全能正常识别密码正确，破解成功。<br>
                Office文档和PDF文档目前尚未测试，将在后续版本中添加和测试支持。
            </p>
            
            <div style="background-color: #e8f5e9; padding: 15px; border-radius: 8px; border-left: 4px solid #4caf50; margin: 15px 0;">
                <h4 style="color: #2e7d32; margin-top: 0;">✅ 密码验证机制优化（v1.0.9）</h4>
                <p style="margin: 8px 0; line-height: 1.7; color: #1b5e20;">
                    <strong>本程序已全面优化密码验证机制，确保破解成功的密码与其他压缩软件（WinRAR、7-Zip、Bandizip等）完全兼容：</strong>
                </p>
                <ul style="margin: 8px 0; padding-left: 25px; line-height: 1.7; color: #1b5e20;">
                    <li><strong>完整验证</strong>：验证所有加密文件，不只是第一个文件</li>
                    <li><strong>CRC校验</strong>：完整读取文件内容并验证CRC校验和，确保解密正确</li>
                    <li><strong>编码支持</strong>：支持UTF-8、GBK等多种密码编码，兼容不同系统创建的压缩包</li>
                    <li><strong>软件兼容</strong>：验证逻辑与其他压缩软件一致，破解成功的密码可以在任何软件中使用</li>
                </ul>
                <p style="margin: 8px 0; line-height: 1.7; color: #1b5e20; font-weight: bold;">
                    如果破解成功后密码在其他软件中无法使用，可能是压缩包本身损坏或使用了特殊加密方式，请检查文件完整性。
                </p>
            </div>
            
            <h3>2.2 破解模式</h3>
            <ul>
                <li><span class="info"> 暴力破解</span> - 尝试所有可能的密码组合（支持ZIP、7Z、RAR格式）</li>
                <li><span class="info"> 字典破解</span> - 使用密码字典进行快速破解（支持ZIP、7Z、RAR格式）</li>
                <li><span class="info"> AI智能破解</span> - 使用人工智能预测密码（支持7Z、RAR格式，不支持ZIP）</li>
                <li><span class="info"> GPU加速破解</span> - 充分利用显卡性能，大幅提升破解速度（支持ZIP、7Z、RAR格式，需NVIDIA或AMD显卡）</li>
            </ul>
            <p style="color: #e74c3c; font-weight: bold; background-color: #ffe6e6; padding: 8px; border-radius: 5px; border-left: 4px solid #e74c3c;">
                 重要提示：所有破解模式都不能保证100%成功破解。破解成功率取决于密码复杂度、长度、字符集大小、电脑性能等多种因素。
            </p>
            <p style="background-color: #fff3cd; padding: 12px; border-radius: 5px; border-left: 4px solid #ffc107; color: #856404; font-weight: bold;">
                <strong> 关于破解速度的重要说明：</strong><br>
                当前版本的所有破解模式已经过速度优化，在保证密码识别准确性的前提下达到了最佳平衡点。<br>
                <strong>请勿进一步调快速度</strong>，否则可能导致密码识别失效。虽然程序仍能尝试密码，但可能无法正确识别出正确的密码。<br>
                当前速度设置已经过严格测试，确保在快速破解的同时，100%准确识别正确密码。所有模式（暴力、字典、掩码、AI、GPU）都已优化，速度稳定可靠。
            </p>
            
            <div style="background-color: #e8f5e9; padding: 15px; border-radius: 8px; border-left: 4px solid #4caf50; margin: 15px 0;">
                <h4 style="color: #2e7d32; margin-top: 0;">⚡ 性能优化（v1.0.9）</h4>
                <p style="margin: 8px 0; line-height: 1.7; color: #1b5e20;">
                    <strong>v1.0.9版本已全面优化密码生成和验证流程，解决卡顿和内存问题：</strong>
                </p>
                <ul style="margin: 8px 0; padding-left: 25px; line-height: 1.7; color: #1b5e20;">
                    <li><strong>生成器模式</strong>：使用生成器模式按需生成密码，避免一次性加载所有密码到内存</li>
                    <li><strong>流式处理</strong>：边生成边验证，立即开始破解，不再需要长时间等待</li>
                    <li><strong>内存优化</strong>：自动检测内存使用，超过限制时自动切换生成器模式，内存占用稳定可控</li>
                    <li><strong>进度更新</strong>：更频繁的进度更新（每50个密码或每0.5秒），界面响应更快</li>
                    <li><strong>批量优化</strong>：优化的批量大小和线程数，减少任务提交频率，提升整体性能</li>
                </ul>
                <p style="margin: 8px 0; line-height: 1.7; color: #1b5e20;">
                    现在即使设置6-6长度的密码（约1757万个组合），程序也能流畅运行，不会出现卡顿或内存持续上升的问题。
                </p>
            </div>
            
            <h3>2.3 其他功能</h3>
            <ul>
                <li> 文件分析 - 分析文件加密情况</li>
                <li> 统计功能 - 查看破解历史记录和成功率</li>
                <li> 进度保存 - 支持保存和恢复破解进度</li>
                <li> 结果导出 - 导出破解结果为专业报告</li>
                <li> 密码分析 - 分析已破解密码的强度</li>
                <li> 本地工具 - 磁盘、进程、系统信息与加解密工具</li>
                <li><strong>心电图实时监控（v1.0.9新增）</strong> - 多通道波形图实时显示破解状态，支持缩放和导出</li>
                <li><strong>性能监控面板（v1.0.9新增）</strong> - 实时显示CPU、内存、GPU使用情况</li>
                <li><strong>快捷键系统（v1.0.9新增）</strong> - 丰富的快捷键支持，提高操作效率</li>
                <li><strong>新手引导（v1.0.9新增）</strong> - 5步引导流程，帮助新用户快速上手</li>
            </ul>
            
            <h2 id="quickstart">3. 快速开始</h2>
            <h3>3.1 基本使用流程</h3>
            <ol>
                <li><strong>选择文件</strong>：
                    <ul>
                        <li>方法1：点击"选择加密文件"按钮，选择需要破解的文件</li>
                        <li>方法2：<strong>直接拖拽文件</strong>到主窗口任意位置，程序会自动识别文件路径（v1.0.9新增）</li>
                        <li>方法3：使用快捷键<strong>Ctrl+O</strong>快速选择文件（v1.0.9新增）</li>
                    </ul>
                </li>
                <li><strong>选择模式</strong>：根据情况选择破解模式（暴力破解、字典破解）</li>
                <li><strong>设置参数</strong>：根据选择的模式设置相应参数</li>
                <li><strong>开始破解</strong>：
                    <ul>
                        <li>点击"开始破解"按钮，或使用快捷键<strong>Ctrl+R</strong>（v1.0.9新增）</li>
                        <li>破解窗口会自动弹出，显示实时心电图和性能监控（v1.0.9新增）</li>
                    </ul>
                </li>
                <li><strong>查看结果</strong>：破解成功后，密码会显示在结果区域</li>
            </ol>
            
            <div style="background-color: #e3f2fd; padding: 12px; border-radius: 5px; border-left: 4px solid #2196f3; margin: 15px 0;">
                <h4 style="color: #1565c0; margin-top: 0;">📁 文件拖拽功能（v1.0.9新增）</h4>
                <p style="margin: 8px 0; line-height: 1.7; color: #1565c0;">
                    <strong>现在支持直接拖拽文件到主窗口：</strong>
                </p>
                <ul style="margin: 8px 0; padding-left: 25px; line-height: 1.7; color: #1565c0;">
                    <li>从文件管理器拖拽ZIP、RAR、7Z文件到主窗口任意位置</li>
                    <li>程序会自动识别文件路径并填入"文件选择"区域</li>
                    <li>如果拖拽多个文件，只处理第一个文件</li>
                    <li>如果文件类型不支持，会显示提示信息</li>
                </ul>
            </div>
            
            <div style="background-color: #fff3cd; padding: 12px; border-radius: 5px; border-left: 4px solid #ffc107; margin: 15px 0;">
                <h4 style="color: #856404; margin-top: 0;"> 新手引导功能（v1.0.9新增）</h4>
                <p style="margin: 8px 0; line-height: 1.7; color: #856404;">
                    <strong>首次使用建议运行新手引导：</strong>
                </p>
                <ul style="margin: 8px 0; padding-left: 25px; line-height: 1.7; color: #856404;">
                    <li>点击菜单栏"帮助" → "新手引导"启动引导</li>
                    <li>按照5步引导流程学习基本操作</li>
                    <li>每步都有详细说明和操作提示</li>
                    <li>完成引导后，程序会记住状态，不会重复显示</li>
                </ul>
            </div>
            
            <div style="background-color: #e1f5fe; padding: 12px; border-radius: 5px; border-left: 4px solid #0288d1; margin: 15px 0;">
                <h4 style="color: #01579b; margin-top: 0;">⌨ 快捷键使用（v1.0.9新增）</h4>
                <p style="margin: 8px 0; line-height: 1.7; color: #01579b;">
                    <strong>使用快捷键可以提高操作效率：</strong>
                </p>
                <ul style="margin: 8px 0; padding-left: 25px; line-height: 1.7; color: #01579b;">
                    <li>按<strong>Ctrl+?</strong>查看所有快捷键列表</li>
                    <li>菜单栏中每个菜单项旁边都显示对应的快捷键</li>
                    <li>常用快捷键：Ctrl+O（选择文件）、Ctrl+R（开始破解）、Ctrl+P（暂停）、Ctrl+Q（停止）</li>
                    <li>F1键快速打开使用文档</li>
                </ul>
            </div>
            
            <h2 id="modes">4. 破解模式详解</h2>
            
            <p style="color: #e74c3c; font-weight: bold; font-size: 12pt; background-color: #ffe6e6; padding: 10px; border-radius: 5px; border-left: 4px solid #e74c3c;">
                 重要提示：所有破解模式都不能保证100%成功破解。破解成功率取决于密码复杂度、长度、字符集大小、电脑性能等多种因素。本工具仅提供技术功能，不保证一定能破解所有密码。
            </p>
            
            <h3 id="brute">4.1 暴力破解模式</h3>
            <p><span class="info">功能说明：</span>通过系统性地尝试所有可能的密码组合来破解密码。从最短长度开始，逐步增加长度，直到找到正确密码或尝试完所有组合。</p>
            <p><span class="info">适用场景：</span>不知道密码的任何信息，需要尝试所有可能的组合</p>
            <p><span class="success"> 支持的文件格式：</span></p>
            <ul>
                <li>ZIP压缩文件（.zip）<strong> - 已通过严格测试，完全能正常识别密码</strong></li>
                <li>7Z压缩文件（.7z）<strong> - 已通过严格测试，完全能正常识别密码</strong></li>
                <li>RAR压缩文件（.rar）<strong> - 已通过严格测试，完全能正常识别密码</strong></li>
            </ul>
            <p><span class="warning"> 不支持：</span>Office文档和PDF文档目前尚未测试，将在后续版本中添加和测试支持</p>
            <p><span class="warning">参数设置：</span></p>
            <ul>
                <li><strong>最小密码长度</strong>：设置密码的最小长度（建议从1开始）</li>
                <li><strong>最大密码长度</strong>：设置密码的最大长度（建议不超过8，否则时间会很长）</li>
                <li><strong>字符集</strong>：选择密码可能包含的字符类型
                    <ul>
                        <li>数字 - 0-9</li>
                        <li>小写字母 - a-z</li>
                        <li>大写字母 - A-Z</li>
                        <li>符号 - 各种特殊字符</li>
                        <li>组合字符集 - 小写字母+数字、大写字母+数字、小写字母+符号、大写字母+符号等</li>
                        <li>全字符集 - 包含所有字符类型</li>
                    </ul>
                </li>
            </ul>
            <p><span class="warning"> 成功率说明：</span></p>
            <ul>
                <li>密码长度 ≤ 4位：成功率较高（约60-80%），破解时间通常几分钟到几小时</li>
                <li>密码长度 5-6位：成功率中等（约30-50%），破解时间可能需要数小时到数天</li>
                <li>密码长度 7-8位：成功率较低（约10-30%），破解时间可能需要数天到数周</li>
                <li>密码长度 > 8位：成功率很低（<10%），破解时间可能需要数月甚至数年</li>
                <li>字符集越小，成功率越高；字符集越大，成功率越低但覆盖范围更广</li>
            </ul>
            <p><span class="warning"> 注意：</span>密码长度和字符集越大，破解时间越长。建议先尝试较短的密码和较小的字符集。</p>

            <div style="background-color: #f8d7da; padding: 15px; border-radius: 8px; border-left: 4px solid #e74c3c; margin: 15px 0;">
                <h5 style="color: #721c24; margin-top: 0;">重要性能警告：请谨慎设置过大的密码长度！</h5>
                <p style="margin: 8px 0; line-height: 1.7; color: #721c24;">
                    当密码长度设置过高（例如 6-6, 7-7, 8-8 及以上）且字符集复杂时，程序需要生成的密码组合数量会呈指数级增长。这可能导致：
                </p>
                <ul style="margin: 8px 0; padding-left: 25px; line-height: 1.7; color: #721c24;">
                    <li><strong>极高的内存占用</strong>：可能消耗数GB甚至更多的内存，造成系统卡顿或程序无响应。</li>
                    <li><strong>长时间的准备阶段</strong>：在正式开始前，程序可能需要很长时间来计算和准备，看起来像“卡住”。</li>
                    <li><strong>CPU持续高负载</strong>：长时间满负荷运行可能导致电脑过热。</li>
                </ul>
                <p style="margin: 8px 0; line-height: 1.7; color: #721c24; font-weight: bold;">
                    强烈建议：请根据您实际能回忆起的密码长度，设置一个尽可能小且精确的范围。
                </p>
            </div>

            <h4 id="brute_safe">重要提示：参数设置与性能风险</h4>
            <ol>
                <li><strong>请避免使用过大的长度范围（例如 1～8）直接开始暴力破解</strong>。当字符集较大、长度跨度过大时，组合数量会指数级增长，可能导致：
                    <ul>
                        <li>运行时间非常长（看起来像“卡住/没反应”属于正常现象）</li>
                        <li>CPU 占用持续高、电脑发热、风扇噪音变大</li>
                        <li>日志/界面刷新压力增大，可能出现短暂卡顿</li>
                    </ul>
                    <strong>建议：</strong>根据你已知的“密码长度范围”设置参数后再开始。
                </li>
                <li><strong>不论使用哪种破解模式（暴力/字典/掩码/AI/GPU）</strong>，都建议先根据你已知信息缩小范围。例如你只记得密码大概是 6 位或 8 位，就把长度范围设置为更接近真实情况的范围再开始，以减少不必要的等待。</li>
            </ol>

            <h4 id="legal_use">合法使用说明（强烈建议阅读）</h4>
            <ul>
                <li>本工具定位为<strong>密码找回/恢复</strong>用途：仅建议用于找回<strong>你自己拥有合法使用权</strong>的压缩包/文件密码。</li>
                <li>若用于破解他人文件密码：通常缺少有效线索，<strong>成功概率极低</strong>，且可能涉及违法行为；请勿尝试。</li>
            </ul>

            <h4 id="suffix_notice">文件格式与后缀名注意事项</h4>
            <ul>
                <li><strong>禁止通过修改文件后缀名来“伪装格式”</strong>（例如把 <code>.rar</code> 改成 <code>.zip</code>）。程序会按文件格式/后缀选择对应解析方式，修改后缀可能导致无法正确识别文件结构，从而破解失败。</li>
                <li>请确保文件后缀与真实格式一致（ZIP/7Z/RAR/…），并按实际格式进行处理。</li>
            </ul>
            
            <h3 id="dict">4.2 字典破解模式</h3>
            <p><span class="info">功能说明：</span>使用预定义的密码字典（常用密码列表）进行快速尝试。程序会按照字典中的顺序逐个尝试密码，直到找到正确密码或字典用尽。</p>
            <p><span class="info">适用场景：</span>密码可能是常用密码或字典中的词</p>
            <p><span class="success">优势：</span>速度快，效率高，适合破解简单密码</p>
            <p><span class="success"> 支持的文件格式：</span></p>
            <ul>
                <li>ZIP压缩文件（.zip）<strong> - 已通过严格测试，完全能正常识别密码</strong></li>
                <li>7Z压缩文件（.7z）<strong> - 已通过严格测试，完全能正常识别密码</strong></li>
                <li>RAR压缩文件（.rar）<strong> - 已通过严格测试，完全能正常识别密码</strong></li>
            </ul>
            <p><span class="warning"> 不支持：</span>Office文档和PDF文档目前尚未测试，将在后续版本中添加和测试支持</p>
            <p><span class="warning">使用方法：</span></p>
            <ol>
                <li>点击"选择字典"按钮，选择密码字典文件（.txt格式）</li>
                <li>程序会自动切换到字典模式</li>
                <li>如果不选择字典，程序会使用内置字典</li>
            </ol>
            <p><span class="warning"> 成功率说明：</span></p>
            <ul>
                <li>简单密码（如123456、password等）：成功率很高（约70-90%），通常几分钟内完成</li>
                <li>常见密码（如生日、姓名等）：成功率中等（约40-60%），可能需要数小时</li>
                <li>复杂密码（不在字典中）：成功率很低（<10%），可能无法破解</li>
                <li>字典越大，成功率可能越高，但破解时间也会相应增加</li>
                <li>内置字典包含约10,000个常用密码，适合大多数简单密码</li>
            </ul>
            <p><span class="warning"> 注意：</span>选择字典后，程序会自动使用字典模式，不再使用其他模式。如果密码不在字典中，此模式无法破解。</p>
            
            <h3 id="ai">4.3 AI智能破解模式</h3>
            <p><span class="info">功能说明：</span>使用人工智能算法智能预测和生成密码。程序会分析密码的常见模式，按照概率从高到低的顺序尝试密码，提高破解效率。</p>
            <p><span class="info">适用场景：</span>密码可能遵循某些规律或模式，但不确定具体格式</p>
            <p><span class="success">优势：</span>智能预测，按概率排序，可能比暴力破解更快找到密码</p>
            <p><span class="success"> 支持的文件格式：</span></p>
            <ul>
                <li>7Z压缩文件（.7z）<strong> - 已通过严格测试，完全能正常识别密码</strong></li>
                <li>RAR压缩文件（.rar）<strong> - 已通过严格测试，完全能正常识别密码</strong></li>
            </ul>
            <p><span class="warning"> 不支持的文件格式：</span></p>
            <ul>
                <li>ZIP压缩文件（.zip）- ZIP格式不支持AI智能破解，请使用其他模式</li>
                <li>Office文档和PDF文档 - 目前尚未测试，将在后续版本中添加和测试支持</li>
            </ul>
            <p><span class="warning">参数设置：</span></p>
            <ul>
                <li><strong>最小密码长度</strong>：设置密码的最小长度（AI会严格按照此参数生成密码）</li>
                <li><strong>最大密码长度</strong>：设置密码的最大长度（AI会严格按照此参数生成密码）</li>
                <li><strong>字符集</strong>：选择密码可能包含的字符类型（AI会严格按照此字符集生成密码）
                    <ul>
                        <li>数字 - 0-9</li>
                        <li>小写字母 - a-z</li>
                        <li>大写字母 - A-Z</li>
                        <li>符号 - 各种特殊字符</li>
                        <li>组合字符集 - 小写字母+数字、大写字母+数字、小写字母+符号、大写字母+符号等</li>
                        <li>全字符集 - 包含所有字符类型</li>
                    </ul>
                </li>
            </ul>
            <p><span class="warning"> 成功率说明：</span></p>
            <ul>
                <li>规律性密码（如连续数字、重复字符等）：成功率较高（约50-70%），通常比暴力破解快</li>
                <li>常见模式密码（如生日、姓名组合等）：成功率中等（约30-50%），可能需要数小时</li>
                <li>完全随机密码：成功率较低（约10-30%），可能不如暴力破解有效</li>
                <li>密码长度 ≤ 6位：成功率较高，通常可以在几小时到几天内破解</li>
                <li>密码长度 7-8位：成功率中等，可能需要数天到数周</li>
                <li>密码长度 > 8位：成功率较低，可能需要更长时间</li>
                <li>AI会严格按照用户设置的参数（长度范围、字符集）生成密码，不会超出范围</li>
            </ul>
            <p><span class="warning"> 注意：</span>AI智能破解会严格按照您设置的参数生成密码。如果密码不在设置的参数范围内，将无法破解。建议根据已知信息合理设置参数。</p>

            <div style="background-color: #f8d7da; padding: 15px; border-radius: 8px; border-left: 4px solid #e74c3c; margin: 15px 0;">
                <h5 style="color: #721c24; margin-top: 0;">重要性能警告：请谨慎设置过大的密码长度！</h5>
                <p style="margin: 8px 0; line-height: 1.7; color: #721c24;">
                    当密码长度设置过高（例如 6-6, 7-7, 8-8 及以上）且字符集复杂时，程序需要生成的密码组合数量会呈指数级增长。这可能导致：
                </p>
                <ul style="margin: 8px 0; padding-left: 25px; line-height: 1.7; color: #721c24;">
                    <li><strong>极高的内存占用</strong>：可能消耗数GB甚至更多的内存，造成系统卡顿或程序无响应。</li>
                    <li><strong>长时间的准备阶段</strong>：在正式开始前，程序可能需要很长时间来计算和准备，看起来像“卡住”。</li>
                    <li><strong>CPU持续高负载</strong>：长时间满负荷运行可能导致电脑过热。</li>
                </ul>
                <p style="margin: 8px 0; line-height: 1.7; color: #721c24; font-weight: bold;">
                    强烈建议：请根据您实际能回忆起的密码长度，设置一个尽可能小且精确的范围。
                </p>
            </div>
            
            <h3 id="gpu">4.5 GPU加速破解模式</h3>
            <p><span class="info">功能说明：</span>利用显卡的并行计算能力，大幅提升密码破解速度。程序会自动检测GPU并充分利用其性能，同时具备完善的保护机制，确保显卡安全。</p>
            <p><span class="info">适用场景：</span>需要快速破解密码，且拥有NVIDIA或AMD显卡的用户</p>
            <p><span class="success">优势：</span>破解速度比CPU模式快数倍到数十倍，充分利用硬件性能</p>

            <div style="background-color: #e8f5e9; padding: 15px; border-radius: 8px; border-left: 4px solid #4caf50; margin: 15px 0;">
                <h5 style="color: #2e7d32; margin-top: 0;">模式推荐：GPU加速破解（推荐）</h5>
                <p style="margin: 8px 0; line-height: 1.7; color: #1b5e20;">
                    如果您的硬件支持，我们强烈建议您优先使用此模式，因为它具有以下优势：
                </p>
                <ul style="margin: 8px 0; padding-left: 25px; line-height: 1.7; color: #1b5e20;">
                    <li><strong>稳定性</strong>：该模式经过专门优化，运行稳定，不易出现卡顿或无响应。</li>
                    <li><strong>流畅性</strong>：即使在处理海量密码时，也能保持界面流畅和实时反馈。</li>
                    <li><strong>识别可靠</strong>：虽然瞬时速度可能不是最快的，但其验证机制非常可靠，能确保密码被准确识别。</li>
                </ul>
            </div>
            <p><span class="success"> 支持的文件格式：</span></p>
            <ul>
                <li>ZIP压缩文件（.zip）<strong> - 已通过严格测试，完全能正常识别密码</strong></li>
                <li>7Z压缩文件（.7z）<strong> - 已通过严格测试，完全能正常识别密码</strong></li>
                <li>RAR压缩文件（.rar）<strong> - 已通过严格测试，完全能正常识别密码</strong></li>
            </ul>
            <p><span class="warning"> 不支持：</span>Office文档和PDF文档目前尚未测试，将在后续版本中添加和测试支持</p>
            <p><span class="warning">系统要求：</span></p>
            <ul>
                <li>NVIDIA显卡：需要安装CUDA驱动（推荐，性能最佳）</li>
                <li>AMD显卡：需要支持OpenCL</li>
                <li>Intel集成显卡：支持OpenCL（性能较低）</li>
            </ul>
            <p><span class="warning">GPU保护机制：</span></p>
            <ul>
                <li><strong>温度监控</strong>：实时监控GPU温度，目标温度75°C，超过83°C自动降频，超过88°C强制停止</li>
                <li><strong>动态降频</strong>：根据温度自动调整性能，保护显卡安全</li>
                <li><strong>功率限制</strong>：监控GPU功率使用率，超过95%自动降频</li>
                <li><strong>实时监控</strong>：每0.5秒检查一次GPU状态，快速响应温度变化</li>
                <li><strong>自动恢复</strong>：温度降低后自动恢复全速运行</li>
            </ul>
            <p><span class="warning">使用方法：</span></p>
            <ol>
                <li>确保已安装GPU驱动（NVIDIA或AMD）</li>
                <li>选择"GPU加速破解"模式</li>
                <li>设置密码长度和字符集（与暴力破解相同）</li>
                <li>点击"开始破解"，程序会自动检测并使用GPU</li>
                <li>如果GPU不可用，程序会自动回退到CPU模式</li>
            </ol>
            <p><span class="warning"> 成功率说明：</span></p>
            <ul>
                <li>GPU加速破解的成功率与暴力破解相同，但速度更快</li>
                <li>密码长度 ≤ 6位：通常可以在几分钟到几小时内破解</li>
                <li>密码长度 7-8位：可能需要数小时到数天</li>
                <li>密码长度 > 8位：可能需要更长时间</li>
                <li>速度提升：根据GPU性能，速度可提升5-50倍</li>
            </ul>
            <p><span class="warning"> 注意事项：</span></p>
            <ul>
                <li>GPU破解会产生大量热量，请确保良好的散热</li>
                <li>程序会自动监控温度并保护显卡，无需担心损坏</li>
                <li>如果GPU温度过高，程序会自动降频或暂停</li>
                <li>建议在空调房间或通风良好的环境中使用</li>
                <li>关闭其他占用GPU的程序，获得最佳性能</li>
                <li>确保电源供应充足，避免功率限制</li>
            </ul>
            
            <h2 id="settings">5. 参数设置</h2>
            
            <h3 id="settings_brute">5.1 暴力破解参数</h3>
            <ul>
                <li><strong>最小密码长度</strong>：密码的最短长度，建议设置为1</li>
                <li><strong>最大密码长度</strong>：密码的最长长度，建议不超过8（超过8位可能需要很长时间）</li>
                <li><strong>字符集</strong>：根据密码可能包含的字符类型选择
                    <ul>
                        <li>如果密码只包含数字，选择"数字"</li>
                        <li>如果密码只包含小写字母，选择"小写字母"</li>
                        <li>如果密码包含数字和小写字母，选择"小写字母+数字"</li>
                        <li>如果不确定，选择"全字符集"（但会需要更长时间）</li>
                    </ul>
                </li>
            </ul>
            
            <h3 id="settings_dict">5.2 字典文件设置</h3>
            <ul>
                <li>可以选择外部字典文件（.txt格式，每行一个密码）</li>
                <li>如果不选择，程序会使用内置字典</li>
                <li>字典文件越大，破解时间越长，但成功率可能更高</li>
            </ul>
            
            <h2 id="features_detail">6. 功能详解</h2>
            
            <h3 id="feature_analyze">6.1 文件分析</h3>
            <p>点击"分析文件"按钮，程序会分析文件的详细信息，包括：</p>
            <ul>
                <li>文件类型和大小</li>
                <li>加密状态和加密方法</li>
                <li>文件数量（压缩文件）</li>
                <li>压缩方法</li>
                <li>文件备注等</li>
            </ul>
            <p>这些信息可以帮助您选择合适的破解策略。</p>
            
            <h3 id="feature_stats">6.2 统计功能</h3>
            <p>点击"统计"按钮，可以查看详细的破解统计信息：</p>
            <ul>
                <li><strong>总破解次数</strong>：所有尝试破解的总次数</li>
                <li><strong>成功次数</strong>：成功破解的次数</li>
                <li><strong>失败次数</strong>：未能破解的次数</li>
                <li><strong>成功率</strong>：成功次数 / 总次数 × 100%（实际成功率）</li>
                <li><strong>平均破解时间</strong>：所有成功破解的平均耗时（秒）</li>
                <li><strong>平均尝试次数</strong>：所有成功破解的平均尝试次数</li>
                <li><strong>成功概率</strong>：基于平均破解时间和平均尝试次数计算的估算概率（10%-95%范围）
                    <ul>
                        <li>计算方法：综合考虑平均破解时间（时间越短，概率越高）和平均尝试次数（次数越少，概率越高）</li>
                        <li>这是一个估算值，用于参考，不代表实际成功率</li>
                        <li>实际成功率 = 成功次数 / 总次数 × 100%</li>
                    </ul>
                </li>
                <li><strong>破解历史记录</strong>：显示所有破解尝试的详细记录，包括：
                    <ul>
                        <li>文件路径和文件名</li>
                        <li>破解模式（暴力破解、字典破解、AI智能破解）</li>
                        <li>破解结果（成功/失败）</li>
                        <li>破解时间</li>
                        <li>文件大小和类型</li>
                    </ul>
                </li>
            </ul>
            <p><span class="warning"> 重要说明：</span></p>
            <ul>
                <li>统计信息基于历史破解记录，仅供参考</li>
                <li>实际破解成功率取决于密码复杂度、长度、字符集等多种因素</li>
                <li>不同文件格式、不同破解模式的成功率可能差异很大</li>
                <li>本工具不能保证100%成功破解所有密码</li>
            </ul>
            
            <h3 id="feature_progress">6.3 进度管理</h3>
            <p style="background-color: #e8f5e9; padding: 12px; border-radius: 5px; border-left: 4px solid #4caf50;">
                <strong> 进度保存功能已修复</strong>：现在可以正常保存和加载进度，支持真正的断点续传功能。
            </p>
            <ul>
                <li><strong>保存进度</strong>：在破解过程中可以保存当前进度，下次可以继续</li>
                <li><strong>加载进度</strong>：加载之前保存的进度，继续破解</li>
                <li><strong>自动保存</strong>：程序每5分钟自动保存一次进度（可在配置中调整）</li>
                <li><strong>导出结果</strong>：将破解结果导出为文本文件，格式为报告</li>
            </ul>
            <p style="background-color: #fff3cd; padding: 15px; border-radius: 5px; border-left: 4px solid #ffc107; color: #856404; font-weight: bold;">
                <strong> 重要提示：继续破解前必须手动配置设置</strong><br><br>
                <strong>加载进度后，程序会显示保存的破解参数信息，但这只是显示，不会自动应用到界面设置中。</strong><br><br>
                <strong>在开始破解之前，您必须手动点击并配置以下设置：</strong>
                <ul style="margin: 10px 0; padding-left: 30px; font-weight: normal;">
                    <li><strong>破解模式</strong>：必须手动点击选择破解模式（暴力、字典、AI、GPU），确保与保存的进度模式一致</li>
                    <li><strong>字符集选择</strong>：必须手动点击选择字符集，确保与保存的进度字符集一致</li>
                    <li><strong>密码长度范围</strong>：必须手动设置最小长度和最大长度，确保与保存的进度长度范围一致</li>
                    <li><strong>字典文件路径</strong>：如果使用字典模式，必须手动选择字典文件，确保与保存的进度字典文件一致</li>
                </ul>
                <strong style="color: #d32f2f;"> 如果手动没有点击配置这些设置，当前界面的模式可能会与保存的进度模式不同，导致继续破解时出现问题或从头开始。</strong><br><br>
                <strong>操作流程：</strong>
                <ol style="margin: 10px 0; padding-left: 30px; font-weight: normal;">
                    <li>点击"加载进度"按钮</li>
                    <li>查看保存的进度信息（模式、参数、字符集等）</li>
                    <li><strong>手动点击并配置所有设置</strong>（模式、字符集、长度范围等），确保与保存的进度一致</li>
                    <li>检查并确认所有设置正确</li>
                    <li>点击"开始破解"继续破解</li>
                </ol>
            </p>
            
            <h3 id="feature_password">6.4 密码分析</h3>
            <p>破解成功后，可以点击"分析密码"按钮，查看密码的：</p>
            <ul>
                <li>密码长度</li>
                <li>字符类型（数字、字母、符号等）</li>
                <li>密码强度评估</li>
                <li>破解时间估算</li>
            </ul>
            
            <h3 id="feature_ecg">6.6 心电图实时监控（v1.0.9新增）</h3>
            <p style="background-color: #e8f5e9; padding: 15px; border-radius: 8px; border-left: 4px solid #4caf50; margin: 15px 0;">
                <strong>v1.0.9版本新增了心电图实时监控功能，在破解窗口中实时显示破解状态的波形图。</strong>
            </p>
            <h4>6.6.1 功能特点</h4>
            <ul>
                <li><strong>多通道显示</strong>：
                    <ul>
                        <li>绿色波形：破解速度（pwd/s）</li>
                        <li>青色波形：尝试次数（归一化显示）</li>
                        <li>橙色波形：GPU温度（如果可用）</li>
                        <li>紫色波形：GPU使用率（如果可用）</li>
                        <li>黄色波形：内存使用率（可选显示）</li>
                    </ul>
                </li>
                <li><strong>交互功能</strong>：
                    <ul>
                        <li>Ctrl + 滚轮：缩放时间轴（0.2x - 5x）</li>
                        <li>普通滚轮：滚动浏览历史数据</li>
                        <li>峰值标记：自动标记速度峰值，红色虚线标记</li>
                    </ul>
                </li>
                <li><strong>数据导出</strong>：
                    <ul>
                        <li>导出PNG：保存当前波形图为PNG图片</li>
                        <li>导出CSV：导出所有数据为CSV文件，包含时间戳和所有通道数据</li>
                    </ul>
                </li>
                <li><strong>自动适配</strong>：根据数据自动调整显示范围，确保最佳可视化效果</li>
            </ul>
            <h4>6.6.2 使用方法</h4>
            <ol>
                <li>点击"开始破解"后，破解窗口会自动弹出</li>
                <li>在"实时状态监控 - 心电图波形"区域查看实时波形</li>
                <li>使用Ctrl + 滚轮缩放时间轴，查看不同时间范围的数据</li>
                <li>使用普通滚轮滚动，浏览历史数据</li>
                <li>点击"导出PNG"保存当前波形图</li>
                <li>点击"导出CSV"导出数据文件</li>
            </ol>
            
            <h3 id="feature_performance">6.7 实时性能监控（v1.0.9新增）</h3>
            <p style="background-color: #e8f5e9; padding: 15px; border-radius: 8px; border-left: 4px solid #4caf50; margin: 15px 0;">
                <strong>v1.0.9版本新增了实时性能监控面板，在破解窗口中显示系统资源使用情况。</strong>
            </p>
            <h4>6.7.1 监控指标</h4>
            <ul>
                <li><strong>CPU使用率</strong>：实时显示CPU使用百分比，绿色进度条</li>
                <li><strong>内存使用率</strong>：实时显示内存使用百分比，黄色进度条</li>
                <li><strong>GPU温度</strong>：实时显示GPU温度（如果可用），橙色进度条</li>
                <li><strong>GPU使用率</strong>：实时显示GPU使用率（如果可用），紫色进度条</li>
            </ul>
            <h4>6.7.2 使用方法</h4>
            <ul>
                <li>性能监控面板在破解窗口中自动显示</li>
                <li>数据每秒自动更新一次，无需手动操作</li>
                <li>如果GPU不可用，GPU相关指标会显示"N/A"</li>
                <li>通过监控面板可以实时了解系统资源使用情况，必要时关闭其他程序释放资源</li>
            </ul>
            
            <h3 id="feature_shortcuts">6.8 快捷键系统（v1.0.9新增）</h3>
            <p style="background-color: #e8f5e9; padding: 15px; border-radius: 8px; border-left: 4px solid #4caf50; margin: 15px 0;">
                <strong>v1.0.9版本新增了完整的快捷键系统，提高操作效率。</strong>
            </p>
            <h4>6.8.1 文件操作快捷键</h4>
            <ul>
                <li><strong>Ctrl+O</strong>：选择加密文件</li>
                <li><strong>Ctrl+S</strong>：保存破解进度</li>
                <li><strong>Ctrl+L</strong>：加载破解进度</li>
                <li><strong>Ctrl+E</strong>：导出破解结果</li>
                <li><strong>Ctrl+N</strong>：新建/重置文件选择</li>
            </ul>
            <h4>6.8.2 破解控制快捷键</h4>
            <ul>
                <li><strong>Ctrl+R</strong>：开始破解</li>
                <li><strong>Ctrl+P</strong>：暂停/继续破解</li>
                <li><strong>Ctrl+Q</strong>：停止破解</li>
                <li><strong>Esc</strong>：停止破解（如果正在运行）</li>
            </ul>
            <h4>6.8.3 帮助快捷键</h4>
            <ul>
                <li><strong>F1</strong>：打开使用文档</li>
                <li><strong>Ctrl+H</strong>：打开使用文档</li>
                <li><strong>Ctrl+?</strong>：显示快捷键帮助</li>
            </ul>
            <h4>6.8.4 界面操作快捷键</h4>
            <ul>
                <li><strong>Ctrl + 滚轮</strong>：缩放界面（放大/缩小）</li>
            </ul>
            <h4>6.8.5 查看快捷键</h4>
            <ul>
                <li>按<strong>Ctrl+?</strong>打开快捷键帮助对话框</li>
                <li>在菜单栏中查看，每个菜单项旁边都显示对应的快捷键</li>
            </ul>
            
            <h3 id="feature_guide">6.9 新手引导（v1.0.9新增）</h3>
            <p style="background-color: #e8f5e9; padding: 15px; border-radius: 8px; border-left: 4px solid #4caf50; margin: 15px 0;">
                <strong>v1.0.9版本新增了新手引导系统，帮助新用户快速上手。</strong>
            </p>
            <h4>6.9.1 引导流程</h4>
            <ol>
                <li><strong>第一步：选择文件</strong> - 学习如何选择加密文件</li>
                <li><strong>第二步：选择模式</strong> - 了解不同破解模式的特点</li>
                <li><strong>第三步：设置参数</strong> - 学习如何设置破解参数</li>
                <li><strong>第四步：开始破解</strong> - 了解破解过程和控制操作</li>
                <li><strong>第五步：查看结果</strong> - 学习如何查看和分析结果</li>
            </ol>
            <h4>6.9.2 使用方法</h4>
            <ul>
                <li>点击菜单栏"帮助" → "新手引导"启动引导</li>
                <li>按照提示完成每一步操作</li>
                <li>完成引导后，程序会记住状态，不会重复显示</li>
                <li>可以随时通过菜单重新启动引导</li>
            </ul>
            
            <h3 id="feature_update">6.5 本地帮助</h3>
            <ul>
                <li><strong>本地运行</strong>：本版本不连接服务器，所有功能在本机完成</li>
                <li><strong>技术支持</strong>：可通过“关于”窗口查看作者与联系方式</li>
            </ul>
            
            <h2 id="voice_music">7. 语音和音乐功能</h2>
            
            <h3 id="voice_music_intro">7.1 功能简介</h3>
            <p style="background-color: #e3f2fd; padding: 15px; border-radius: 8px; border-left: 4px solid #2196f3;">
                本工具支持<strong>语音提示</strong>和<strong>背景音乐</strong>功能，让破解过程更加生动有趣。您可以在"帮助" > "自定义内容播放"中设置个性化提示音和背景音乐。
            </p>
            
            <h3 id="voice_music_settings">7.2 设置方法</h3>
            <ol>
                <li><strong>打开设置</strong>：点击菜单栏"帮助" > "自定义内容播放"</li>
                <li><strong>语音提示设置</strong>：
                    <ul>
                        <li>可以选择启用或禁用语音提示</li>
                        <li>可以自定义语音提示的内容和音调</li>
                        <li>支持多种语音风格（男声、女声、卡通等）</li>
                        <li>可以设置语音播放的触发时机（破解开始、破解成功、破解失败等）</li>
                    </ul>
                </li>
                <li><strong>背景音乐设置</strong>：
                    <ul>
                        <li>可以选择启用或禁用背景音乐</li>
                        <li>可以自定义背景音乐文件（支持MP3、WAV等格式）</li>
                        <li>可以设置音乐播放模式（单曲循环、列表循环、随机播放等）</li>
                        <li>可以调节音乐音量（0-100%）</li>
                        <li>可以设置音乐淡入淡出效果</li>
                    </ul>
                </li>
                <li><strong>保存设置</strong>：设置完成后，点击"保存"按钮，设置会自动保存到配置文件</li>
            </ol>
            
            <h3 id="voice_music_usage">7.3 使用说明</h3>
            <h4>7.3.1 语音提示</h4>
            <ul>
                <li><strong>破解开始提示</strong>：当点击"开始破解"按钮时，会播放语音提示"开始破解"</li>
                <li><strong>破解成功提示</strong>：当密码破解成功时，会播放语音提示"密码破解成功"</li>
                <li><strong>破解失败提示</strong>：当破解失败或停止时，会播放语音提示"破解失败"或"破解已停止"</li>
                <li><strong>进度提示</strong>：可以设置定期播放进度提示（如每10%播放一次）</li>
                <li><strong>自定义提示</strong>：可以自定义各种提示内容，让语音更符合个人喜好</li>
            </ul>
            
            <h4>7.3.2 背景音乐</h4>
            <ul>
                <li><strong>自动播放</strong>：启用后，开始破解时会自动播放背景音乐</li>
                <li><strong>自动停止</strong>：破解完成或停止时，背景音乐会自动停止或淡出</li>
                <li><strong>音量控制</strong>：可以在设置中调节音量，也可以在播放时实时调节</li>
                <li><strong>播放模式</strong>：
                    <ul>
                        <li><strong>单曲循环</strong>：重复播放当前音乐</li>
                        <li><strong>列表循环</strong>：按顺序播放音乐列表，播放完后重新开始</li>
                        <li><strong>随机播放</strong>：随机播放音乐列表中的音乐</li>
                        <li><strong>单次播放</strong>：只播放一次，播放完后停止</li>
                    </ul>
                </li>
                <li><strong>淡入淡出</strong>：启用后，音乐开始和结束时会平滑过渡，不会突然开始或停止</li>
            </ul>
            
            <h3 id="voice_music_tips">7.4 使用技巧</h3>
            <ul>
                <li><strong>音量平衡</strong>：建议将语音提示音量设置为70-80%，背景音乐音量设置为30-50%，避免互相干扰</li>
                <li><strong>音乐选择</strong>：建议选择轻松、舒缓的音乐，避免过于激烈的音乐影响注意力</li>
                <li><strong>语音风格</strong>：根据个人喜好选择语音风格，建议选择清晰、易听懂的语音</li>
                <li><strong>性能考虑</strong>：如果电脑性能较低，可以关闭背景音乐，只保留语音提示</li>
                <li><strong>静音模式</strong>：如果需要静音，可以在设置中同时关闭语音提示和背景音乐</li>
                <li><strong>自定义音乐</strong>：可以添加自己喜欢的音乐文件，支持MP3、WAV、OGG等常见音频格式</li>
            </ul>
            
            <h3 id="voice_music_troubleshooting">7.5 常见问题</h3>
            <ul>
                <li><strong>没有声音</strong>：
                    <ul>
                        <li>检查系统音量是否开启</li>
                        <li>检查程序音量设置是否过低</li>
                        <li>检查音频文件是否存在且格式正确</li>
                        <li>检查是否选择了"静音模式"</li>
                    </ul>
                </li>
                <li><strong>音乐播放卡顿</strong>：
                    <ul>
                        <li>检查电脑性能是否足够</li>
                        <li>尝试降低音乐文件质量或使用较小的文件</li>
                        <li>关闭其他占用资源的程序</li>
                    </ul>
                </li>
                <li><strong>语音提示不清晰</strong>：
                    <ul>
                        <li>尝试更换语音风格</li>
                        <li>调节语音音量</li>
                        <li>检查系统音频驱动是否正常</li>
                    </ul>
                </li>
                <li><strong>音乐文件无法加载</strong>：
                    <ul>
                        <li>检查文件路径是否正确</li>
                        <li>检查文件格式是否支持（支持MP3、WAV、OGG等）</li>
                        <li>检查文件是否损坏</li>
                        <li>尝试重新选择文件</li>
                    </ul>
                </li>
            </ul>
            
            <h2 id="tips">8. 使用技巧</h2>
            
            <h3 id="tips_efficiency">8.1 提高破解效率</h3>
            <ol>
                <li><strong>优先使用GPU加速破解</strong>：如果拥有NVIDIA或AMD显卡，GPU加速破解速度最快，可提升5-50倍</li>
                <li><strong>优先使用字典破解</strong>：如果密码可能是常用密码，字典破解速度最快</li>
                <li><strong>合理设置密码长度</strong>：不要设置过大的最大长度，建议从1-8开始</li>
                <li><strong>选择合适的字符集</strong>：如果知道密码只包含数字，就不要选择全字符集</li>
                <li><strong>使用AI智能破解</strong>：如果知道密码的格式，使用AI智能破解可以加快速度</li>
                <li><strong>定期保存进度</strong>：长时间破解时，记得保存进度</li>
                <li><strong>加载进度注意事项</strong>：加载进度后，程序会显示保存的参数信息，但不会自动应用到界面。必须手动点击选择模式、字符集、长度范围等设置，确保与保存的进度一致，然后再开始破解。如果手动没有配置，模式可能会不同，导致继续破解失败或从头开始</li>
                <li><strong>优化GPU使用</strong>：关闭其他占用GPU的程序，确保显卡性能最大化</li>
            </ol>
            
            <h3 id="tips_strategy">8.2 破解策略建议</h3>
            <ul>
                <li><strong>简单密码</strong>：使用字典破解，速度快</li>
                <li><strong>数字密码</strong>：使用GPU加速破解或暴力破解，字符集选择"数字"，长度设置为4-8</li>
                <li><strong>字母密码</strong>：使用GPU加速破解或暴力破解，字符集选择"小写字母"或"大写字母"</li>
                <li><strong>混合密码</strong>：使用GPU加速破解或暴力破解，选择组合字符集</li>
                <li><strong>复杂密码</strong>：使用GPU加速破解或暴力破解，选择"全字符集"，但需要很长时间</li>
                <li><strong>规律性密码</strong>：使用AI智能破解，对规律性密码效果显著</li>
            </ul>
            
            <h3 id="tips_notes">8.3 注意事项</h3>
            <ul>
                <li><strong>GPU加速模式</strong>：会自动监控温度并保护显卡，无需担心损坏</li>
                <li><strong>CPU模式</strong>：破解过程会消耗大量CPU资源，可能导致电脑发热</li>
                <li><strong>系统资源</strong>：长时间破解可能导致系统卡顿，建议合理安排时间</li>
                <li><strong>破解时间</strong>：取决于密码长度、字符集大小和电脑/显卡性能</li>
                <li><strong>密码复杂度</strong>：如果密码太长或字符集太大，可能需要数小时甚至数天</li>
                <li><strong>建议策略</strong>：先尝试较短的密码和较小的字符集，逐步增加复杂度</li>
                <li><strong>散热要求</strong>：GPU加速模式会产生大量热量，确保良好的散热环境</li>
            </ul>
            
            <h2 id="faq">9. 常见问题</h2>

            <h4 id="faq_high_params">9.1 为什么我设置了较高的参数（如长度6-6），程序会卡住/没反应？</h4>
            <p>这是一个常见的误解。程序并非“卡住”，而是在进行大量的后台计算和准备工作。当您设置的密码长度较长、字符集较复杂时，会发生以下情况：</p>
            <ol>
                <li><strong>计算总组合数：</strong>程序需要首先计算出所有可能的密码组合总数，这个数字可能是天文数字，计算本身就需要时间。</li>
                <li><strong>内存分配：</strong>为了优化速度，程序可能会预先分配大量内存来生成和管理密码批次，这可能导致暂时的系统响应变慢。</li>
                <li><strong>验证耗时：</strong>对于某些压缩格式（特别是RAR），单次密码的验证过程本身就比较慢。即使程序已经在全速运行，您也需要等待一段时间才能看到进度的更新。</li>
            </ol>
            <p style="background-color: #e8f5e9; padding: 12px; border-radius: 5px; border-left: 4px solid #4caf50; color: #1b5e20;">
                <strong>建议：</strong>请耐心等待。如果长时间没有响应，可以尝试使用【GPU加速破解】模式，它的架构更适合处理大规模计算，通常能提供更流畅的实时反馈。
            </p>
            
            <h3 id="faq_slow">9.1 破解速度很慢怎么办？</h3>
            <ul>
                <li><strong>使用GPU加速破解</strong>：如果拥有NVIDIA或AMD显卡，使用GPU加速破解可大幅提升速度（5-50倍）</li>
                <li>检查密码长度设置是否过大（建议不超过8）</li>
                <li>检查字符集是否过大（如果知道密码类型，选择对应的字符集）</li>
                <li>尝试使用字典破解模式（速度最快）</li>
                <li>如果知道密码格式，使用AI智能破解模式</li>
                <li>关闭其他占用CPU/GPU的程序，释放系统资源</li>
                <li>确保电脑散热良好，避免因过热导致降频</li>
            </ul>
            
            <h3 id="faq_fail">9.2 破解失败怎么办？</h3>
            <ul>
                <li>检查文件是否真的加密了</li>
                <li>检查密码长度和字符集设置是否正确</li>
                <li>尝试使用字典破解模式</li>
                <li>如果密码太长或太复杂，可能需要更长时间或无法破解</li>
            </ul>
            
            <h4 id="faq_password_wrong">9.2.1 破解成功但密码在其他软件中无法使用？</h4>
            <div style="background-color: #fff3cd; padding: 15px; border-radius: 8px; border-left: 4px solid #ffc107; margin: 15px 0;">
                <p style="margin: 8px 0; line-height: 1.7; color: #856404;">
                    <strong>v1.0.9版本已全面优化密码验证机制，确保破解成功的密码与其他压缩软件（WinRAR、7-Zip、Bandizip等）完全兼容。</strong>
                </p>
                <p style="margin: 8px 0; line-height: 1.7; color: #856404;">
                    <strong>如果破解成功后密码在其他软件中无法使用，可能的原因：</strong>
                </p>
                <ul style="margin: 8px 0; padding-left: 25px; line-height: 1.7; color: #856404;">
                    <li><strong>压缩包损坏</strong>：文件可能在传输或存储过程中损坏，导致无法正常解压</li>
                    <li><strong>特殊加密方式</strong>：某些压缩软件使用了特殊的加密方式，可能需要使用原软件解压</li>
                    <li><strong>密码编码问题</strong>：虽然程序已支持多种编码，但某些特殊字符可能需要手动输入</li>
                    <li><strong>文件格式问题</strong>：确保文件后缀名与真实格式一致（不要修改后缀名）</li>
                </ul>
                <p style="margin: 8px 0; line-height: 1.7; color: #856404; font-weight: bold;">
                    <strong>建议：</strong>
                </p>
                <ol style="margin: 8px 0; padding-left: 25px; line-height: 1.7; color: #856404;">
                    <li>检查文件完整性，尝试重新下载或获取文件</li>
                    <li>尝试使用创建该压缩包的原始软件解压</li>
                    <li>如果密码包含特殊字符，尝试手动输入而不是复制粘贴</li>
                    <li>检查文件后缀名是否正确</li>
                </ol>
            </div>
            
            <h3 id="faq_success">9.3 如何提高破解成功率？</h3>
            <ul>
                <li>使用更大的密码字典</li>
                <li>增加密码长度范围</li>
                <li>使用全字符集（但会需要更长时间）</li>
                <li>如果知道密码的部分信息，使用AI智能破解</li>
            </ul>
            
            <h3 id="faq_freeze">9.4 程序卡住了怎么办？</h3>
            <ul>
                <li>破解过程会消耗大量资源，这是正常现象</li>
                <li>如果长时间没有响应，可以点击"停止"按钮</li>
                <li><strong>保存进度后重新开始</strong>：加载进度后，程序会显示保存的参数信息，但不会自动应用到界面。必须手动点击选择模式、字符集、长度范围等设置，确保与保存的进度一致，然后再开始破解。如果手动没有配置，模式可能会不同，导致继续破解失败或从头开始</li>
                <li>检查电脑性能是否足够</li>
                <li><strong>GPU模式</strong>：检查GPU温度是否过高，程序会自动保护但可能需要等待降温</li>
                <li><strong>CPU模式</strong>：检查CPU使用率，如果100%是正常现象</li>
            </ul>
            
            <h4 id="faq_memory">9.4.1 内存持续上升或界面卡顿？</h4>
            <div style="background-color: #e8f5e9; padding: 15px; border-radius: 8px; border-left: 4px solid #4caf50; margin: 15px 0;">
                <p style="margin: 8px 0; line-height: 1.7; color: #1b5e20;">
                    <strong>v1.0.9版本已优化内存管理，解决内存持续上升和界面卡顿问题：</strong>
                </p>
                <ul style="margin: 8px 0; padding-left: 25px; line-height: 1.7; color: #1b5e20;">
                    <li><strong>生成器模式</strong>：自动使用生成器模式，按需生成密码，避免一次性加载所有密码到内存</li>
                    <li><strong>内存限制</strong>：当密码数量超过100万时，自动切换到生成器模式，内存占用稳定可控</li>
                    <li><strong>流式处理</strong>：边生成边验证，立即开始破解，不再需要长时间等待</li>
                    <li><strong>进度更新</strong>：更频繁的进度更新（每50个密码或每0.5秒），界面响应更快</li>
                    <li><strong>任务队列管理</strong>：限制未完成任务数量，及时清理已完成任务，避免内存积累</li>
                </ul>
                <p style="margin: 8px 0; line-height: 1.7; color: #1b5e20;">
                    如果仍然遇到内存问题，建议：
                </p>
                <ol style="margin: 8px 0; padding-left: 25px; line-height: 1.7; color: #1b5e20;">
                    <li>减小密码长度范围（如从6-6改为4-6）</li>
                    <li>使用较小的字符集（如只用数字+小写字母）</li>
                    <li>使用GPU加速破解模式（内存占用更稳定）</li>
                    <li>关闭其他占用内存的程序</li>
                </ol>
            </div>
            
            <h3 id="faq_gpu">9.5 GPU加速相关问题</h3>
            <ul>
                <li><strong>GPU未检测到</strong>：检查GPU驱动是否已安装，运行nvidia-smi（NVIDIA）或clinfo（OpenCL）检查</li>
                <li><strong>GPU温度过高</strong>：程序会自动降频保护，检查显卡散热是否正常，清理灰尘</li>
                <li><strong>GPU温度显示"未获取"或"默认值"</strong>：
                    <ul>
                        <li>这是正常现象，不影响GPU加速功能的使用</li>
                        <li>Intel核显可能不支持温度获取，程序会自动使用默认值</li>
                        <li>某些GPU驱动可能不支持温度监控，程序会自动处理</li>
                        <li>即使温度显示为"未获取"，GPU加速功能仍然可以正常使用</li>
                        <li>程序会自动使用默认温度值进行保护，确保GPU安全</li>
                    </ul>
                </li>
                <li><strong>右下角日志显示"获取温度失败"</strong>：
                    <ul>
                        <li>v1.0.9版本已修复此问题，不再频繁显示错误日志</li>
                        <li>如果仍看到此提示，程序会自动使用默认值，不影响使用</li>
                        <li>这是正常现象，特别是对于Intel核显或某些不支持温度监控的GPU</li>
                    </ul>
                </li>
                <li><strong>性能不佳</strong>：检查是否触发了降频保护，查看GPU使用率，关闭其他占用GPU的程序</li>
                <li><strong>速度提升不明显</strong>：确保GPU驱动最新，检查是否有其他程序占用GPU</li>
            </ul>
            
            <h3 id="faq_update">9.6 如何获取新版本？</h3>
            <ul>
                <li>本版本为离线纯净版，不包含在线检查更新功能</li>
                <li>如需新版本，请从您获取本程序的渠道手动下载并替换程序文件</li>
                <li>替换前建议备份 config 与 dictionaries 目录</li>
            </ul>
            
            <h3 id="faq_feedback">9.7 技术支持</h3>
            <ul>
                <li>本版本不包含在线反馈功能</li>
                <li>请通过项目仓库 Issues 联系技术支持</li>
                <li>反馈时请附上操作步骤、错误现象与程序版本</li>
            </ul>
            
            <hr style="margin: 30px 0;">
            <p style="text-align: center; color: #7f8c8d; font-size: 10pt;">
                © 2026 压缩包密码恢复工具 <br>
                作者：DeZai<br>
                本工具仅供恢复密码使用，请勿用于非法用途
            </p>
        </body>
        </html>
        """
        
        text_browser.setHtml(doc_text)
        
        text_browser.moveCursor(text_browser.textCursor().Start)
        
        dialog.exec_()
        
    def set_mode(self, mode):
        self.mode_var = mode
        if mode == 'gpu':
            self._check_gpu_availability()
    
    def calculate_password_strength(self):
        try:
            from utils.password_strength import PasswordStrengthCalculator
            
            min_len = int(self.min_length_edit.text())
            max_len = int(self.max_length_edit.text())
            charset = self.charset_combo.currentText()
            
            result = PasswordStrengthCalculator.calculate(min_len, max_len, charset, None, False)
            
            if not result['valid']:
                self.total_combinations_label.setText("0")
                self.estimate_time_label.setText("-")
                self.strength_label.setText("-")
                return
            
            self.total_combinations_label.setText(f"{result['total_combinations']:,}")
            
            time_str = f"{result['avg_time_cpu']} ~ {result['max_time_cpu']}"
            self.speed_label.setText("10,000 (CPU)")
            
            self.estimate_time_label.setText(time_str)
            
            strength_info = result['strength']
            self.strength_label.setText(strength_info['label'])
            
        except Exception as e:
            self.total_combinations_label.setText("0")
            self.estimate_time_label.setText("-")
            self.strength_label.setText("-")
    
    def _init_gpu_detection(self):
        if hasattr(self, 'gpu_accelerator') and self.gpu_accelerator is not None:
            return
        
        try:
            from cracker.gpu_accelerator import GPUAccelerator
            
            def safe_log_callback(msg):
                try:
                    if hasattr(self, 'log_text') and self.log_text is not None:
                        self.log(msg)
                    else:
                        print(f"[GPU] {msg}")
                except:
                    print(f"[GPU] {msg}")
            
            self.gpu_accelerator = GPUAccelerator(log_callback=safe_log_callback)
            
            if self.gpu_accelerator is None:
                self.gpu_status_label.setText("❌ GPU加速器初始化失败")
                self.gpu_status_label.setStyleSheet("""
                    QLabel {
                        color: #f44336;
                        font-size: 9pt;
                        padding: 5px;
                    }
                """)
                self.gpu_radio.setEnabled(False)
                return
            
            if self.gpu_accelerator.gpu_available:
                gpu_info = self.gpu_accelerator.get_gpu_info()
                if gpu_info:
                    gpu_count = gpu_info.get('gpu_count', 1)
                    if gpu_count > 1:
                        status_text = f"✅ GPU已就绪: 检测到 {gpu_count} 个显卡 | 主GPU: {gpu_info['name']} ({gpu_info['type'].upper()}) | 温度: {gpu_info['temperature']}°C | 使用率: {gpu_info['usage']}%"
                    else:
                        status_text = f"✅ GPU已就绪: {gpu_info['name']} ({gpu_info['type'].upper()}) | 温度: {gpu_info['temperature']}°C | 使用率: {gpu_info['usage']}%"
                    
                    self.gpu_status_label.setText(status_text)
                    self.gpu_status_label.setStyleSheet("""
                        QLabel {
                            color: #4caf50;
                            font-size: 9pt;
                            padding: 5px;
                        }
                    """)
                    self.gpu_accelerator.start_monitoring()
                    
                    if not hasattr(self, 'gpu_status_timer'):
                        self.gpu_status_timer = QTimer(self)
                        self.gpu_status_timer.timeout.connect(self._update_gpu_status)
                        self.gpu_status_timer.start(2000)
                else:
                    self.gpu_status_label.setText("❌ GPU信息获取失败")
                    self.gpu_status_label.setStyleSheet("""
                        QLabel {
                            color: #f44336;
                            font-size: 9pt;
                            padding: 5px;
                        }
                    """)
                    self.gpu_radio.setEnabled(False)
            else:
                self.gpu_status_label.setText("❌ 未检测到GPU，GPU破解模式不可用")
                self.gpu_status_label.setStyleSheet("""
                    QLabel {
                        color: #f44336;
                        font-size: 9pt;
                        padding: 5px;
                    }
                """)
                self.gpu_radio.setEnabled(False)
        except Exception as e:
            error_msg = str(e)
            self.gpu_status_label.setText(f"⚠️ GPU检测失败: {error_msg}")
            self.gpu_status_label.setStyleSheet("""
                QLabel {
                    color: #ff9800;
                    font-size: 9pt;
                    padding: 5px;
                }
            """)
            self.gpu_radio.setEnabled(False)
            try:
                if hasattr(self, 'log_text') and self.log_text is not None:
                    self.log(f"GPU检测失败: {error_msg}", "ERROR")
            except:
                pass
            if self.gpu_accelerator is None:
                try:
                    from cracker.gpu_accelerator import GPUAccelerator
                    def safe_log_callback(msg):
                        try:
                            if hasattr(self, 'log_text') and self.log_text is not None:
                                self.log(msg)
                            else:
                                print(f"[GPU] {msg}")
                        except:
                            print(f"[GPU] {msg}")
                    self.gpu_accelerator = GPUAccelerator(log_callback=safe_log_callback)
                except Exception as init_error:
                    try:
                        from cracker.gpu_accelerator import GPUAccelerator
                        self.gpu_accelerator = GPUAccelerator(log_callback=lambda msg: print(f"[GPU] {msg}"))
                    except:
                        pass
    
    def _update_gpu_status(self):
        try:
            if hasattr(self, 'gpu_accelerator') and self.gpu_accelerator and self.gpu_accelerator.gpu_available:
                try:
                    gpu_info = self.gpu_accelerator.get_gpu_info()
                    if gpu_info:
                        gpu_count = gpu_info.get('gpu_count', 1)
                        temp = gpu_info.get('temperature', 50)
                        usage = gpu_info.get('usage', 0)
                        gpu_name = gpu_info.get('name', '未知')
                        gpu_type = gpu_info.get('type', 'unknown').upper()
                        temp_supported = gpu_info.get('temp_supported', True)
                        
                        if not temp_supported or (hasattr(self.gpu_accelerator, 'is_intel_gpu') and self.gpu_accelerator.is_intel_gpu):
                            temp_text = "默认值"
                        elif temp == 0:
                            temp_text = "未获取"
                        else:
                            temp_text = f"{temp}°C"
                        
                        if gpu_count > 1:
                            status_text = f"✅ GPU已就绪: 检测到 {gpu_count} 个显卡 | 主GPU: {gpu_name} ({gpu_type}) | 温度: {temp_text} | 使用率: {usage}%"
                        else:
                            status_text = f"✅ GPU已就绪: {gpu_name} ({gpu_type}) | 温度: {temp_text} | 使用率: {usage}%"
                        
                        if hasattr(self, 'gpu_status_label') and self.gpu_status_label:
                            self.gpu_status_label.setText(status_text)
                except Exception:
                    pass
        except Exception:
            pass
    
    def _check_gpu_availability(self):
        if not hasattr(self, 'gpu_accelerator') or self.gpu_accelerator is None:
            try:
                if hasattr(self, 'log_text') and self.log_text is not None:
                    self.log("GPU加速器未初始化，正在重新初始化...", "INFO")
                self._init_gpu_detection()
            except Exception as e:
                if hasattr(self, 'log_text') and self.log_text is not None:
                    self.log(f"GPU重新初始化失败: {e}", "ERROR")
            
            if not hasattr(self, 'gpu_accelerator') or self.gpu_accelerator is None:
                self._create_message_box("GPU不可用", "GPU加速器未初始化，请使用其他破解模式。\n\n提示：GPU破解需要NVIDIA显卡（CUDA）或支持OpenCL的显卡。", QMessageBox.Warning).exec_()
                self.brute_radio.setChecked(True)
                self.set_mode('brute')
                return False
        
        if not hasattr(self.gpu_accelerator, 'gpu_available') or not self.gpu_accelerator.gpu_available:
            self._create_message_box("GPU不可用", "未检测到可用GPU，请使用其他破解模式。\n\n提示：GPU破解需要NVIDIA显卡（CUDA）或支持OpenCL的显卡。", QMessageBox.Warning).exec_()
            self.brute_radio.setChecked(True)
            self.set_mode('brute')
            return False
        
        try:
            if hasattr(self.gpu_accelerator, 'get_gpu_info'):
                self.gpu_accelerator.get_gpu_info()
        except Exception:
            pass

        if not self.gpu_accelerator.is_safe_to_use():
            self._create_message_box("GPU温度过高", f"GPU温度或使用率过高，暂时无法使用GPU加速。\n\n当前温度: {self.gpu_accelerator.current_temperature}°C\n当前使用率: {self.gpu_accelerator.current_usage}%\n\n请等待GPU降温后再试，或使用CPU模式。", QMessageBox.Warning).exec_()
            self.brute_radio.setChecked(True)
            self.set_mode('brute')
            return False
        
        return True

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls:
                file_path = urls[0].toLocalFile()
                if os.path.isfile(file_path):
                    file_ext = os.path.splitext(file_path)[1].lower()
                    supported_extensions = ['.zip', '.rar', '.7z', '.doc', '.docx', 
                                           '.xls', '.xlsx', '.ppt', '.pptx', '.pdf']
                    if file_ext in supported_extensions:
                        event.acceptProposedAction()
                        return
        event.ignore()

    def dropEvent(self, event):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls:
                file_path = urls[0].toLocalFile()
                
                if not os.path.exists(file_path):
                    QMessageBox.warning(self, "文件不存在", f"文件不存在：\n{file_path}")
                    return
                
                if not os.path.isfile(file_path):
                    QMessageBox.warning(self, "无效文件", "请拖拽文件，而不是文件夹。")
                    return
                
                file_ext = os.path.splitext(file_path)[1].lower()
                supported_extensions = ['.zip', '.rar', '.7z', '.doc', '.docx', 
                                       '.xls', '.xlsx', '.ppt', '.pptx', '.pdf']
                if file_ext not in supported_extensions:
                    QMessageBox.warning(
                        self, 
                        "不支持的文件类型", 
                        f"不支持的文件类型：{file_ext}\n\n支持的文件类型：\n"
                        "压缩文件：.zip, .rar, .7z\n"
                        "Office文档：.doc, .docx, .xls, .xlsx, .ppt, .pptx\n"
                        "PDF文件：.pdf"
                    )
                    return
                
                self.file_path = file_path
                self.file_label.setText(file_path)
                self.file_type = file_utils.detect_file_type(file_path)
                file_name = os.path.basename(file_path)
                self.update_status(f"已选择文件: {file_name} | 类型: {self.file_type} | v1.1.0")
                self.log(f"已拖拽选择文件: {file_path} 类型: {self.file_type}")
                
                if file_ext == '.zip':
                    if self.ai_radio.isChecked():
                        self.brute_radio.setChecked(True)
                        self.set_mode('brute')
                        self.log("ZIP文件不支持AI智能破解，已自动切换到暴力破解模式")
                
                event.acceptProposedAction()
                return
        
        event.ignore()

    def _on_volume_mode_toggled(self, state):
        self.volume_mode_enabled = bool(state)
        if self.volume_mode_enabled:
            self.log("已启用分卷模式：可一次选择多个文件（优先识别7z分卷）", "INFO")
        else:
            self.log("已关闭分卷模式：恢复单文件选择", "INFO")
            self.volume_files = []
            self.volume_entry_file = None

    def _parse_7z_volume_info(self, file_path):
        name = os.path.basename(file_path)
        m = re.match(r"^(?P<base>.+\.7z)\.(?P<idx>\d{3,})$", name, re.IGNORECASE)
        if not m:
            return None, None
        return m.group('base').lower(), int(m.group('idx'))

    def _auto_collect_7z_volumes(self, entry_file):
        base_key, _ = self._parse_7z_volume_info(entry_file)
        if not base_key:
            return [entry_file]

        directory = os.path.dirname(entry_file)
        base_name = os.path.basename(base_key)
        pattern = re.compile(rf"^{re.escape(base_name)}\.(\d{{3,}})$", re.IGNORECASE)

        candidates = []
        try:
            for name in os.listdir(directory):
                m = pattern.match(name)
                if m:
                    idx = int(m.group(1))
                    full_path = os.path.join(directory, name)
                    if os.path.isfile(full_path):
                        candidates.append((idx, full_path))
        except Exception:
            return [entry_file]

        if not candidates:
            return [entry_file]

        candidates.sort(key=lambda x: x[0])
        return [p for _, p in candidates]

    def _resolve_volume_selection(self, file_paths):
        if not file_paths:
            return None, [], "未选择文件"

        valid_files = [p for p in file_paths if os.path.isfile(p)]
        if not valid_files:
            return None, [], "未选择有效文件"

        volume_candidates = []
        for p in valid_files:
            base_key, idx = self._parse_7z_volume_info(p)
            if base_key is not None:
                volume_candidates.append((p, base_key, idx))

        if volume_candidates:
            groups = {}
            for p, base_key, idx in volume_candidates:
                groups.setdefault(base_key, []).append((idx, p))

            best_key = max(groups.keys(), key=lambda k: len(groups[k]))
            best_group = sorted(groups[best_key], key=lambda x: x[0])
            manual_files = [p for _, p in best_group]
            entry_file = manual_files[0]

            auto_files = self._auto_collect_7z_volumes(entry_file)
            volume_files = auto_files if len(auto_files) >= len(manual_files) else manual_files

            if len(volume_files) > 1:
                display = f"已选择7z分卷组 ({len(volume_files)}个): {os.path.basename(entry_file)}"
            else:
                display = f"已选择7z入口卷: {os.path.basename(entry_file)}（可继续补选其余分卷）"
            return entry_file, volume_files, display

        entry_file = valid_files[0]
        return entry_file, [entry_file], entry_file

    def _apply_file_selection(self, file_path, selected_files=None, volume_entry_file=None):
        self.file_path = file_path
        self.selected_files = selected_files or ([file_path] if file_path else [])
        self.volume_files = selected_files or []
        self.volume_entry_file = volume_entry_file

        self.file_label.setText(file_path if isinstance(file_path, str) else str(file_path))

        if self.volume_mode_enabled and self.volume_entry_file and len(self.volume_files) > 1:
            self.file_type = '7z'
            file_name = os.path.basename(self.volume_entry_file)
            self.update_status(f"已选择分卷: {file_name} | 分卷数: {len(self.volume_files)} | 类型: 7z | v1.1.3")
            self.log(f"已选择7z分卷入口: {self.volume_entry_file}", "INFO")
            self.log(f"分卷明细: {len(self.volume_files)} 个", "INFO")
            self.ai_radio.setEnabled(True)
            self.ai_radio.setToolTip("AI智能破解（支持7Z、RAR等格式）")
            return

        self.file_type = file_utils.detect_file_type(file_path)
        file_name = os.path.basename(file_path)
        self.update_status(f"已选择文件: {file_name} | 类型: {self.file_type} | v1.1.3")
        self.log(f"已选择文件: {file_path} 类型: {self.file_type}")

        file_ext = os.path.splitext(file_path)[1].lower()
        if file_ext == '.zip':
            if self.ai_radio.isChecked():
                self.brute_radio.setChecked(True)
                self.set_mode('brute')
                self.log("ZIP文件不支持AI智能破解，已自动切换到暴力破解模式", "WARNING")
            self.ai_radio.setEnabled(False)
            self.ai_radio.setToolTip("ZIP文件不支持AI智能破解，仅支持7Z、RAR等格式")
        else:
            self.ai_radio.setEnabled(True)
            self.ai_radio.setToolTip("AI智能破解（支持7Z、RAR等格式）")

    def select_file(self):

        if getattr(self, 'volume_mode_enabled', False):
            file_paths, _ = QFileDialog.getOpenFileNames(
                self,
                "选择加密文件（分卷模式）",
                "",
                "所有支持的文件 (*.zip *.rar *.7z *.001 *.002 *.003 *.004 *.005 *.006 *.007 *.008 *.009 *.doc *.docx *.xls *.xlsx *.ppt *.pptx *.pdf);;"
                "压缩文件及分卷 (*.zip *.rar *.7z *.001 *.002 *.003 *.004 *.005 *.006 *.007 *.008 *.009);;"
                "所有文件 (*.*)"
            )
            if not file_paths:
                return

            entry_file, volume_files, display_text = self._resolve_volume_selection(file_paths)
            if not entry_file:
                self._create_message_box("提示", "未选择有效文件。", QMessageBox.Information).exec_()
                return

            is_7z_entry = self._parse_7z_volume_info(entry_file)[0] is not None
            volume_entry = entry_file if is_7z_entry else (entry_file if len(volume_files) > 1 else None)
            self._apply_file_selection(entry_file, selected_files=volume_files, volume_entry_file=volume_entry)
            self.file_label.setText(display_text)
            if is_7z_entry:
                if len(volume_files) > 1:
                    first_idx = self._parse_7z_volume_info(volume_files[0])[1]
                    last_idx = self._parse_7z_volume_info(volume_files[-1])[1]
                    missing = []
                    if first_idx is not None and last_idx is not None and last_idx >= first_idx:
                        existing = {self._parse_7z_volume_info(p)[1] for p in volume_files}
                        missing = [i for i in range(first_idx, last_idx + 1) if i not in existing]

                    self.log(f"分卷模式已启用，自动识别入口卷: {os.path.basename(entry_file)}", "SUCCESS")
                    self.log(f"已自动补齐同目录分卷，共 {len(volume_files)} 个", "INFO")
                    if missing:
                        self.log(f"检测到可能缺失分卷编号: {', '.join(str(i).zfill(3) for i in missing)}", "WARNING")
                else:
                    self.log(f"已识别7z入口卷: {os.path.basename(entry_file)}（当前仅选择了1个分卷）", "INFO")
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择加密文件",
            "",
            "所有支持的文件 (*.zip *.rar *.7z *.doc *.docx *.xls *.xlsx *.ppt *.pptx *.pdf);;"
            "压缩文件 (*.zip *.rar *.7z);;"
            "Office文档 (*.doc *.docx *.xls *.xlsx *.ppt *.pptx);;"
            "PDF文件 (*.pdf);;"
            "所有文件 (*.*)"
        )
        if file_path:
            self._apply_file_selection(file_path, selected_files=[file_path], volume_entry_file=None)

    def select_dict_file(self):
        
        dict_file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择字典文件",
            "",
            "文本文件 (*.txt);;所有文件 (*.*)"
        )
        if dict_file_path:
            self.dict_file_edit.setText(dict_file_path)
            dict_name = os.path.basename(dict_file_path)
            self.update_status(f"已选择字典文件: {dict_name} | 已切换到字典模式 | v1.1.3")
            self.log(f"已选择字典文件: {dict_file_path}")
            self.dict_radio.setChecked(True)
            self.set_mode("dict")

    def analyze_file(self):
        
        if not self.file_path:
            self.update_status("请先选择文件！ | v1.1.3", 3000)
            self._create_message_box("提示", "请先选择文件！", QMessageBox.Information).exec_()
            return
        
        self.update_status("正在分析文件... | v1.1.3", return_to_default=False)
        self.log("=" * 60)
        self.log("🔍 开始分析文件...")
        self.log(f"📁 文件路径: {self.file_path}")
        
        try:
            metadata = file_utils.analyze_file_metadata(self.file_path)
            file_type = metadata.get("file_type", file_utils.detect_file_type(self.file_path))

            if not file_type or file_type == "unknown":
                self.log("❌ 无法识别的文件类型！")
                self._create_message_box("分析失败", "无法识别文件类型，请确保文件格式正确。", QMessageBox.Warning).exec_()
                return

            type_names = {
                "zip": "ZIP 压缩文件",
                "rar": "RAR 压缩文件",
                "7z": "7Z 压缩文件",
                "office": "Office 文档",
                "pdf": "PDF 文档",
                "unknown": "未知类型"
            }
            
            type_name = type_names.get(file_type, file_type.upper())
            
            file_size = metadata.get("file_size", 0)
            if file_size < 1024:
                size_str = f"{file_size} B"
            elif file_size < 1024 * 1024:
                size_str = f"{file_size / 1024:.2f} KB"
            elif file_size < 1024 * 1024 * 1024:
                size_str = f"{file_size / (1024 * 1024):.2f} MB"
            else:
                size_str = f"{file_size / (1024 * 1024 * 1024):.2f} GB"
            
            self.log("")
            self.log("📊 文件分析结果:")
            self.log(f"   文件类型: {type_name}")
            self.log(f"   文件大小: {size_str} ({file_size:,} 字节)")
            
            is_encrypted = metadata.get("is_encrypted", False)
            if is_encrypted:
                self.log(f"   🔒 加密状态: 已加密")
                encryption_method = metadata.get("encryption_method", "未知")
                self.log(f"   🔐 加密方法: {encryption_method}")
                if "encrypted_files_count" in metadata:
                    self.log(f"   加密文件数: {metadata['encrypted_files_count']}/{metadata.get('num_files', 0)}")
            else:
                self.log(f"   🔓 加密状态: 未加密")
            
            if metadata.get("num_files", 0) > 0:
                self.log(f"   📦 包含文件数: {metadata['num_files']} 个")
                
                file_list = metadata.get("file_list", [])
                if file_list:
                    self.log(f"   📄 文件列表预览:")
                    for i, filename in enumerate(file_list[:5], 1):
                        self.log(f"      {i}. {filename}")
                    if metadata['num_files'] > 5:
                        self.log(f"      ... 还有 {metadata['num_files'] - 5} 个文件")
            
            if metadata.get("compression_method") and metadata["compression_method"] != "未知":
                self.log(f"   📦 压缩方法: {metadata['compression_method']}")
            
            if metadata.get("notes"):
                note = metadata["notes"].strip()
                if note:
                    self.log(f"   💬 文件备注: {note[:100]}{'...' if len(note) > 100 else ''}")
            
            self.log("")
            self.log("✅ 文件分析完成")
            self.log("=" * 60)
            file_name = os.path.basename(self.file_path)
            self.update_status(f"文件分析完成: {file_name} | 类型: {type_name} | 大小: {size_str} | v1.1.3")
            
            summary = f"""文件类型: {type_name}
文件大小: {size_str}
加密状态: {'已加密' if is_encrypted else '未加密'}"""
            
            if is_encrypted:
                summary += f"\n加密方法: {metadata.get('encryption_method', '未知')}"
            
            if metadata.get("num_files", 0) > 0:
                summary += f"\n包含文件数: {metadata['num_files']} 个"
            
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("文件分析完成")
            msg_box.setText(summary)
            msg_box.setIcon(QMessageBox.Information)
            msg_box.setStandardButtons(QMessageBox.Ok)
            msg_box.setStyleSheet("""
                QMessageBox {
                    background-color: #ffffff;
                }
                QMessageBox QLabel {
                    color: #2c3e50;
                    font-size: 11pt;
                    background-color: transparent;
                    min-width: 300px;
                }
                QMessageBox QPushButton {
                    background-color: #00b8d4;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    padding: 8px 20px;
                    font-weight: bold;
                    font-size: 10pt;
                    min-width: 80px;
                }
                QMessageBox QPushButton:hover {
                    background-color: #00d4ff;
                }
            """)
            msg_box.exec_()
            
        except Exception as e:
            self.log(f"❌ 分析文件时发生错误: {str(e)}")
            self._create_message_box("分析失败", f"分析文件时发生错误：\n{str(e)}", QMessageBox.Critical).exec_()

    def start_crack(self):
        if not self.file_path:
            self._create_message_box("提示", "请先选择文件！", QMessageBox.Information).exec_()
            return
        
        file_ext = os.path.splitext(self.file_path)[1].lower()
        if self.mode_var == "ai" and file_ext == ".zip":
            self._create_message_box("不支持", "ZIP文件不支持AI智能破解模式，请选择其他模式。\nAI智能破解仅支持7Z、RAR等格式。", QMessageBox.Warning).exec_()
            self.brute_radio.setChecked(True)
            self.set_mode('brute')
            return
        
        if self.is_running:
            self.log("破解正在进行中，请等待完成或停止当前任务。")
            return
        
        self.is_running = True
        self.stop_event.clear()
        self.pause_event.clear()
        self.start_btn.setEnabled(False)
        self.export_btn.setEnabled(False)
        self.copy_btn.setEnabled(False)
        self.analyze_btn.setEnabled(False)
        self.result_text.clear()
        self.progress_bar.setValue(0)
        self.progress_label.setText("正在初始化...")
        
        saved_progress = progress_manager.load_progress(self.file_path)
        if self.resume_from_loaded_progress and saved_progress and saved_progress.get('mode') == self.mode_var:
            self.progress_data = saved_progress
            current_pos = saved_progress.get('current_position', 0)
            total = saved_progress.get('total_combinations', 0)
            if 'charset' in saved_progress:
                charset = saved_progress.get('charset', '')
                if charset and hasattr(self, 'charset_combo'):
                    index = self.charset_combo.findText(charset)
                    if index >= 0:
                        self.charset_combo.setCurrentIndex(index)
            if 'min_length' in saved_progress and hasattr(self, 'min_length_edit'):
                self.min_length_edit.setText(str(saved_progress.get('min_length', 1)))
            if 'max_length' in saved_progress and hasattr(self, 'max_length_edit'):
                self.max_length_edit.setText(str(saved_progress.get('max_length', 11)))
            if 'wordlist' in saved_progress and hasattr(self, 'dict_file_edit'):
                current_wordlist = self.dict_file_edit.text().strip() if hasattr(self, 'dict_file_edit') else ''
                if not current_wordlist:
                    self.dict_file_edit.setText(saved_progress.get('wordlist', ''))
            
            if current_pos > 0:
                self.log(f"检测到保存的进度，将从位置 {current_pos}/{total} 继续破解", "INFO")
        else:
            self.resume_from_loaded_progress = False
            self.progress_data = {
                'file_path': self.file_path,
                'mode': getattr(self, 'mode_var', 'brute'),
                'progress': 0,
                'current_position': 0,
                'total_combinations': 0,
                'started_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'charset': getattr(self, 'charset_combo', None) and self.charset_combo.currentText() or '',
                'min_length': int(self.min_length_edit.text()) if hasattr(self, 'min_length_edit') and self.min_length_edit.text() else 1,
                'max_length': int(self.max_length_edit.text()) if hasattr(self, 'max_length_edit') and self.max_length_edit.text() else 11,
                'wordlist': getattr(self, 'dict_file_edit', None) and self.dict_file_edit.text() or ''
            }
        
        self.save_btn.setEnabled(True)
        
        self._start_auto_save_timer()
        
        if getattr(self, 'volume_mode_enabled', False) and getattr(self, 'volume_entry_file', None):
            self.file_type = '7z'
        else:
            self.file_type = file_utils.detect_file_type(self.file_path)
        file_name = os.path.basename(self.file_path)
        mode_name = {"brute": "暴力破解", "dict": "字典破解", "ai": "AI智能破解", "hybrid": "混合破解", "gpu": "GPU加速破解"}.get(self.mode_var, "暴力破解")
        self.update_status(f"正在破解: {file_name} | 模式: {mode_name} | 类型: {self.file_type} | v1.1.0", return_to_default=False)
        self.log("开始破解...")
        self.log(f"开始破解文件: {self.file_path} 类型: {self.file_type}")

        self.crack_dispatcher()

    def crack_dispatcher(self):
        try:
            mode = self.mode_var
            if getattr(self, 'volume_mode_enabled', False) and getattr(self, 'volume_entry_file', None):
                file_ext = '.7z'
            else:
                file_ext = os.path.splitext(self.file_path)[1].lower()
            
            dict_file = self.dict_file_edit.text().strip()
            
            if dict_file:
                if mode != "hybrid":
                    mode = "dict"
                    self.log("检测到字典文件，自动切换到字典破解模式")
                else:
                    self.log("检测到字典文件，混合模式将优先使用该字典")
            elif mode == "dict":
                dict_file = "./dictionaries/密码字典.txt"
            
            if mode == "gpu":
                if not self._check_gpu_availability():
                    return
            
            mode_info = {
                'brute': '暴力破解',
                'dict': '字典破解',
                'ai': 'AI智能破解',
                'hybrid': '混合破解（字典→暴力）',
                'gpu': 'GPU加速破解'
            }.get(mode, '未知模式')
            
            self.log(f"启动{mode_info}窗口...")
            
            crack_params = {
                'min_length': int(self.min_length_edit.text()) if self.min_length_edit.text() else 1,
                'max_length': int(self.max_length_edit.text()) if self.max_length_edit.text() else 11,
                'charset': self.charset_combo.currentText(),
                'dict_file': dict_file,
                'file_ext': file_ext,
                'progress_data': self.progress_data,
                'volume_mode': bool(getattr(self, 'volume_mode_enabled', False) and getattr(self, 'volume_entry_file', None)),
                'volume_files': list(getattr(self, 'volume_files', []) or []),
                'volume_entry_file': getattr(self, 'volume_entry_file', None)
            }
            
            if mode == "gpu" and self.gpu_accelerator:
                crack_params['gpu_accelerator'] = self.gpu_accelerator
            
            self._pending_window_creation = {
                'file_path': self.file_path,
                'crack_mode': mode,
                'auto_start': True,
                'crack_params': crack_params
            }
            
            QMetaObject.invokeMethod(
                self, 
                "_create_crack_window_main_thread", 
                Qt.QueuedConnection
            )
            
            self.log("已启动破解窗口，请在新窗口中查看破解进度")
                
        except Exception as e:
            self.log(f"破解调度错误: {e}")
            self._create_message_box("错误", f"破解过程出错: {e}", QMessageBox.Critical).exec_()
            self._stop_auto_save_timer()
            self.reset_ui_after_crack()

    def post_crack_update(self, password, time_taken=0, attempts=0):
        if password:
            self.result_text.clear()
            self.result_text.setHtml(f'<span style="color: #228B22; font-weight: bold; font-size: 14pt;">已成功破解密码：{password}</span>')
            self.copy_btn.setEnabled(True)
            self.analyze_btn.setEnabled(True)
            
            if self.progress_data is None:
                self.progress_data = {
                    'file_path': self.file_path,
                    'mode': getattr(self, 'mode_var', 'brute'),
                    'progress': 100,
                    'completed': True,
                    'password_found': password,
                    'time_taken': time_taken,
                    'attempts': attempts,
                    'completed_at': time.strftime('%Y-%m-%d %H:%M:%S'),
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
                }
            else:
                self.progress_data['progress'] = 100
                self.progress_data['completed'] = True
                self.progress_data['password_found'] = password
                self.progress_data['time_taken'] = time_taken
                self.progress_data['attempts'] = attempts
                self.progress_data['completed_at'] = time.strftime('%Y-%m-%d %H:%M:%S')
            
            self.export_btn.setEnabled(True)
            self.save_btn.setEnabled(True)
            self.progress_label.setText(f"已破解，密码: {password}")
            self.progress_label.setStyleSheet("color: #228B22; font-weight: bold;")
            self.progress_bar.setValue(100)
            self.found_password = password
            file_name = os.path.basename(self.file_path) if self.file_path else "文件"
            self.update_status(f"破解成功: {file_name} | 密码: {password} | v1.1.3")
            
            self.show_notification(
                "🎉 破解成功！",
                f"文件: {file_name}\n密码: {password}\n耗时: {time_taken:.1f}秒 | 尝试: {attempts:,}次",
                QSystemTrayIcon.Information,
                8000
            )
            
            try:
                result_data = {
                    'success': True,
                    'password': password,
                    'time_taken': time_taken if time_taken > 0 else 0,
                    'attempts': attempts if attempts > 0 else 0,
                    'mode': getattr(self, 'mode_var', 'brute')
                }
                progress_manager.save_crack_statistics(self.file_path, result_data)
                self.log(f"统计信息已保存 (时间: {time_taken:.2f}秒, 尝试: {attempts}次)", "SUCCESS")
            except Exception as e:
                self.log(f"保存统计信息失败: {e}", "ERROR")
            
            try:
                os.makedirs("crack_results", exist_ok=True)
                save_path = "crack_results/auto_saved.txt"
                
                file_name = os.path.basename(self.file_path)
                file_size = os.path.getsize(self.file_path) if os.path.exists(self.file_path) else 0
                file_type = file_utils.detect_file_type(self.file_path)
                
                if file_size < 1024:
                    size_str = f"{file_size} B"
                elif file_size < 1024 * 1024:
                    size_str = f"{file_size / 1024:.2f} KB"
                elif file_size < 1024 * 1024 * 1024:
                    size_str = f"{file_size / (1024 * 1024):.2f} MB"
                else:
                    size_str = f"{file_size / (1024 * 1024 * 1024):.2f} GB"
                
                speed_str = "N/A"
                if time_taken > 0 and attempts > 0:
                    speed = attempts / time_taken
                    if speed >= 1000000:
                        speed_str = f"{speed / 1000000:.2f}M 次/秒"
                    elif speed >= 1000:
                        speed_str = f"{speed / 1000:.2f}K 次/秒"
                    else:
                        speed_str = f"{speed:.2f} 次/秒"
                
                crack_mode = getattr(self, 'mode_var', 'brute')
                mode_names = {
                    'brute': '暴力破解',
                    'dict': '字典破解',
                    'ai': 'AI智能破解',
                    'gpu': 'GPU加速破解'
                }
                mode_display = mode_names.get(crack_mode, crack_mode)
                
                success_rate = "100%" if attempts > 0 else "N/A"
                
                records = []
                if os.path.exists(save_path):
                    try:
                        with open(save_path, "r", encoding="utf-8") as f:
                            content = f.read()
                            if "||" in content and "╔═══" not in content and "┌" not in content:
                                for line in content.split('\n'):
                                    if "||" in line:
                                        parts = [p.strip() for p in line.split("||")]
                                        if len(parts) >= 3:
                                            file_path_old, pwd_old = parts[1].strip(), parts[2].strip()
                                            if file_path_old and pwd_old:
                                                records.append({
                                                    'file_path': file_path_old,
                                                    'file_name': os.path.basename(file_path_old),
                                                    'password': pwd_old,
                                                    'time': '',
                                                    'size': '',
                                                    'type': '',
                                                    'status': '✅ 成功',
                                                    'attempts': '',
                                                    'time_taken': '',
                                                    'mode': '',
                                                    'speed': '',
                                                    'success_rate': ''
                                                })
                            else:
                                lines = content.split('\n')
                                in_table = False
                                for line in lines:
                                    if '│' in line and ('文件路径' in line or '文件名' in line):
                                        in_table = True
                                        continue
                                    if in_table and '│' in line and not line.strip().startswith('├') and not line.strip().startswith('└') and not line.strip().startswith('┌'):
                                        parts = [p.strip() for p in line.split('│') if p.strip()]
                                        if len(parts) >= 5:
                                            records.append({
                                                'file_path': parts[0] if len(parts) > 0 else '',
                                                'file_name': os.path.basename(parts[0]) if len(parts) > 0 else '',
                                                'password': parts[1] if len(parts) > 1 else '',
                                                'time': parts[2] if len(parts) > 2 else '',
                                                'size': parts[3] if len(parts) > 3 else '',
                                                'type': parts[4] if len(parts) > 4 else '',
                                                'status': parts[5] if len(parts) > 5 else '✅ 成功',
                                                'attempts': parts[6] if len(parts) > 6 else '',
                                                'time_taken': parts[7] if len(parts) > 7 else '',
                                                'mode': parts[8] if len(parts) > 8 else '',
                                                'speed': parts[9] if len(parts) > 9 else '',
                                                'success_rate': parts[10] if len(parts) > 10 else ''
                                            })
                    except Exception as e:
                        print(f"读取已有记录失败: {e}")
                        records = []
                
                current_time = time.strftime("%Y-%m-%d %H:%M:%S")
                time_taken_str = f"{time_taken:.2f}秒" if time_taken > 0 else "N/A"
                attempts_str = f"{attempts:,}次" if attempts > 0 else "N/A"
                
                new_record = {
                    'file_path': self.file_path,
                    'file_name': file_name,
                    'password': password,
                    'time': current_time,
                    'size': size_str,
                    'type': file_type.upper(),
                    'status': '✅ 成功',
                    'attempts': attempts_str,
                    'time_taken': time_taken_str,
                    'mode': mode_display,
                    'speed': speed_str,
                    'success_rate': success_rate
                }
                
                exists = False
                for i, record in enumerate(records):
                    if record.get('file_path') == self.file_path:
                        exists = True
                        records[i] = new_record
                        break
                
                if not exists:
                    records.append(new_record)
                
                with open(save_path, "w", encoding="utf-8") as f:
                    line = "=" * 92
                    f.write(line + "\n")
                    f.write("密码破解结果记录\n")
                    f.write(line + "\n")
                    f.write(f"生成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                    f.write(f"记录总数: {len(records)} 条\n")
                    f.write(line + "\n\n")

                    for idx, record in enumerate(records, 1):
                        f.write(f"[{idx}] 文件记录\n")
                        f.write(f"- 文件路径 : {record.get('file_path', '')}\n")
                        f.write(f"- 密码     : {record.get('password', '')}\n")
                        f.write(f"- 破解时间 : {record.get('time', '')}\n")
                        f.write(f"- 文件大小 : {record.get('size', '')}\n")
                        f.write(f"- 文件类型 : {record.get('type', '')}\n")
                        f.write(f"- 状态     : {record.get('status', '成功')}\n")
                        f.write(f"- 尝试次数 : {record.get('attempts', 'N/A')}\n")
                        f.write(f"- 耗时     : {record.get('time_taken', 'N/A')}\n")
                        f.write(f"- 破解模式 : {record.get('mode', '')}\n")
                        f.write(f"- 平均速度 : {record.get('speed', 'N/A')}\n")
                        f.write("-" * 92 + "\n")

                    f.write("\n" + line + "\n")
                    f.write("说明: 此文件由压缩包密码恢复工具 v1.1.3 自动生成\n")
                    f.write("注意: 文件包含敏感信息，请妥善保管\n")
                    f.write(line + "\n")
                
                self.log("结果已自动保存到 crack_results/auto_saved.txt (专业格式)", "SUCCESS")
            except Exception as e:
                self.log(f"自动保存破解结果失败: {e}", "ERROR")
                print(f"自动保存破解结果失败: {e}")
        else:
            self.result_text.clear()
            self.copy_btn.setEnabled(False)
            self.analyze_btn.setEnabled(False)
            self.progress_label.setText("破解失败或未找到密码。")
            self.progress_label.setStyleSheet("color: #b22222; font-weight: bold;")
            self.progress_bar.setValue(0)
            self.found_password = None
            file_name = os.path.basename(self.file_path) if self.file_path else "文件"
            self.update_status(f"破解失败: {file_name} | 未找到密码 | v1.1.3")
            
            self.show_notification(
                "❌ 破解失败",
                f"文件: {file_name}\n未能成功破解密码",
                QSystemTrayIcon.Warning,
                5000
            )
        self.reset_ui_after_crack()

    def reset_ui_after_crack(self):
        self._stop_auto_save_timer()
        self.is_running = False
        self.is_paused = False
        self.start_btn.setEnabled(True)
        has_progress = self.progress_data is not None
        has_file = self.file_path is not None
        has_result = self.found_password is not None
        self.save_btn.setEnabled(True if (has_progress or has_file) else False)
        self.export_btn.setEnabled(True if has_result else False)
        self.progress_label.setText("已完成或已停止。")
        self.progress_label.setStyleSheet("")
        self.progress_bar.setValue(0)
        self.log("UI已重置。")

    def update_progress(self, current_attempts, total_passwords, status=None):
        MAX_PROGRESS_VALUE = 2147483647
        
        if total_passwords > 0:
            if total_passwords > MAX_PROGRESS_VALUE:
                percent = int(current_attempts * 100 / total_passwords) if total_passwords > 0 else 0
                self.progress_bar.setMaximum(100)
                self.progress_bar.setValue(percent)
            else:
                self.progress_bar.setMaximum(int(total_passwords))
                self.progress_bar.setValue(int(current_attempts))
                percent = int(current_attempts * 100 / total_passwords) if total_passwords > 0 else 0
            self.progress = percent
        else:
            self.progress_bar.setMaximum(100)
            self.progress_bar.setValue(0)
            percent = 0
            self.progress = 0
        
        if self.progress_data is None:
            self.progress_data = {
                'file_path': self.file_path,
                'mode': getattr(self, 'mode_var', 'brute'),
                'progress': self.progress,
                'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                'charset': getattr(self, 'charset_combo', None) and self.charset_combo.currentText() or '',
                'min_length': int(self.min_length_edit.text()) if hasattr(self, 'min_length_edit') and self.min_length_edit.text() else 1,
                'max_length': int(self.max_length_edit.text()) if hasattr(self, 'max_length_edit') and self.max_length_edit.text() else 11,
                'wordlist': getattr(self, 'dict_file_edit', None) and self.dict_file_edit.text() or ''
            }
        else:
            self.progress_data['progress'] = self.progress
            self.progress_data['current_position'] = int(current_attempts)
            self.progress_data['total_combinations'] = int(total_passwords) if total_passwords > 0 and total_passwords < 1e9 else 0
            self.progress_data['last_updated'] = time.strftime('%Y-%m-%d %H:%M:%S')
            if 'charset' not in self.progress_data:
                self.progress_data['charset'] = getattr(self, 'charset_combo', None) and self.charset_combo.currentText() or ''
            if 'min_length' not in self.progress_data:
                self.progress_data['min_length'] = int(self.min_length_edit.text()) if hasattr(self, 'min_length_edit') and self.min_length_edit.text() else 1
            if 'max_length' not in self.progress_data:
                self.progress_data['max_length'] = int(self.max_length_edit.text()) if hasattr(self, 'max_length_edit') and self.max_length_edit.text() else 11
            if 'wordlist' not in self.progress_data:
                self.progress_data['wordlist'] = getattr(self, 'dict_file_edit', None) and self.dict_file_edit.text() or ''
        
        if self.progress_data and self.progress > 0:
            self.save_btn.setEnabled(True)
        
        self._check_and_auto_save()
        
        if status:
            if "已破解" in status:
                self.progress_label.setStyleSheet("color: #228B22; font-weight: bold;")
            self.progress_label.setText(status)
        else:
            self.progress_label.setText(f"进度: {percent}%")
            self.progress_label.setStyleSheet("")

    def toggle_pause(self):
        
        if self.is_running:
            if self.is_paused:
                self.pause_event.clear()
                self.log("已恢复破解。")
                self.update_status("已恢复破解 | v1.1.3")
            else:
                self.pause_event.set()
                self.log("已暂停破解。")
                self.update_status("已暂停破解 | v1.1.3")
            self.is_paused = not self.is_paused

    def stop_crack(self):
        
        self._stop_auto_save_timer()
        
        if self.file_path and self.progress_data:
            try:
                success, error_msg = progress_manager.save_progress(self.file_path, self.progress_data, auto_save=True)
                if success:
                    self.log("停止前已自动保存进度", "SUCCESS")
                else:
                    self.log(f"停止前自动保存进度失败: {error_msg}", "WARNING")
            except:
                pass
        
        if self.is_running:
            self.stop_event.set()
            self.log("正在发送停止信号...")
            self.update_status("正在停止破解... | v1.1.3")

    def _check_and_auto_save(self):
        try:
            config = config_manager.load_config()
            auto_save_enabled = config.get('crack', {}).get('auto_save_progress', True)
            auto_save_interval = config.get('crack', {}).get('auto_save_interval', 300)
            
            if not auto_save_enabled:
                return
            
            if not self.file_path or not self.progress_data:
                return
            
            if not self.is_running:
                return
            
            current_time = time.time()
            if current_time - self.last_auto_save_time < auto_save_interval:
                return
            
            self._auto_save_progress()
        except Exception as e:
            pass
    
    def _auto_save_progress(self):
        try:
            if not self.file_path or not self.progress_data:
                return
            
            self.progress_data['last_updated'] = time.strftime('%Y-%m-%d %H:%M:%S')
            
            success, error_msg = progress_manager.save_progress(self.file_path, self.progress_data, auto_save=True)
            
            if success:
                self.last_auto_save_time = time.time()
                self.log("进度已自动保存", "INFO")
            else:
                self.log(f"自动保存进度失败: {error_msg}", "WARNING")
        except Exception as e:
            pass
    
    def _start_auto_save_timer(self):
        try:
            config = config_manager.load_config()
            auto_save_enabled = config.get('crack', {}).get('auto_save_progress', True)
            auto_save_interval = config.get('crack', {}).get('auto_save_interval', 300)
            
            if auto_save_enabled and self.file_path:
                self.auto_save_timer.start(auto_save_interval * 1000)
                self.last_auto_save_time = time.time()
                self.log(f"已启用自动保存进度（每{auto_save_interval}秒）", "INFO")
        except:
            pass
    
    def _stop_auto_save_timer(self):
        try:
            if self.auto_save_timer.isActive():
                self.auto_save_timer.stop()
        except:
            pass
    
    def save_progress(self):
        if not self.file_path:
            self._create_message_box("提示", "没有可保存的进度。", QMessageBox.Information).exec_()
            return
        
        try:
            if self.progress_data is None:
                self.progress_data = {
                    'file_path': self.file_path,
                    'mode': getattr(self, 'mode_var', 'brute'),
                    'progress': self.progress if hasattr(self, 'progress') else 0,
                    'current_position': 0,
                    'total_combinations': 0,
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                    'started_at': time.strftime('%Y-%m-%d %H:%M:%S')
                }
            else:
                self.progress_data['timestamp'] = time.strftime('%Y-%m-%d %H:%M:%S')
                if 'last_updated' not in self.progress_data:
                    self.progress_data['last_updated'] = time.strftime('%Y-%m-%d %H:%M:%S')
            
            success, error_msg = progress_manager.save_progress(self.file_path, self.progress_data)
            
            if success:
                file_name = os.path.basename(self.file_path)
                self.log(f"进度已保存: {self.file_path}", "SUCCESS")
                self.update_status(f"进度已保存: {file_name} | v1.1.3")
                self._create_message_box("保存成功", "进度已成功保存！", QMessageBox.Information).exec_()
            else:
                error_detail = error_msg if error_msg else "未知错误"
                self.log(f"保存进度失败: {error_detail}", "ERROR")
                self.update_status(f"保存进度失败: {error_detail[:30]}... | v1.1.3", 5000)
                
                error_text = f"保存进度时发生错误：\n\n{error_detail}\n\n"
                error_text += "可能的原因：\n"
                error_text += "1. 文件被其他程序占用\n"
                error_text += "2. 没有写入权限\n"
                error_text += "3. 磁盘空间不足\n"
                error_text += "4. 文件名包含特殊字符\n\n"
                error_text += "建议：\n"
                error_text += "- 关闭可能占用文件的程序\n"
                error_text += "- 检查程序运行权限\n"
                error_text += "- 检查磁盘空间"
                
                self._create_message_box("保存失败", error_text, QMessageBox.Warning).exec_()
        except Exception as e:
            error_detail = f"保存进度时发生异常: {str(e)}"
            self.log(error_detail, "ERROR")
            self.update_status(f"保存进度失败 | v1.1.3", 3000)
            self._create_message_box("保存失败", error_detail, QMessageBox.Critical).exec_()

    def load_progress(self):
        if not self.file_path:
            self._create_message_box("提示", "请先选择文件。", QMessageBox.Information).exec_()
            return
        
        progress_data = progress_manager.load_progress(self.file_path)
        if progress_data:
            self.progress_data = progress_data
            current_position = progress_data.get('current_position', 0)
            total_combinations = progress_data.get('total_combinations', 0)
            
            MAX_PROGRESS_VALUE = 2147483647
            if total_combinations > MAX_PROGRESS_VALUE:
                self.progress = int((current_position / total_combinations * 100)) if total_combinations > 0 else 0
                self.progress_bar.setMaximum(100)
                self.progress_bar.setValue(self.progress)
                self.log(f"[进度修复] 密码组合数过大 ({total_combinations:,})，使用百分比模式显示进度", "INFO")
            else:
                self.progress = int((current_position / total_combinations * 100)) if total_combinations > 0 else 0
                self.progress_bar.setMaximum(int(total_combinations) if total_combinations > 0 else 100)
                self.progress_bar.setValue(int(current_position))
            file_name = os.path.basename(self.file_path)
            mode = progress_data.get('mode', 'unknown')
            mode_name = {"brute": "暴力破解", "dict": "字典破解", "ai": "AI智能破解", "gpu": "GPU加速破解"}.get(mode, mode)
            
            self.log(f"进度已加载: {self.file_path}", "SUCCESS")
            self.log(f"已尝试: {current_position}/{total_combinations} ({self.progress}%)", "INFO")
            self.log(f"破解模式: {mode_name}", "INFO")
            self.update_status(f"进度已加载: {file_name} | 已尝试: {current_position}/{total_combinations} | v1.1.3")
            
            saved_charset = progress_data.get('charset', '')
            saved_min_length = progress_data.get('min_length', '')
            saved_max_length = progress_data.get('max_length', '')
            
            message = f"进度已成功加载！\n\n"
            message += f"文件: {file_name}\n"
            message += f"模式: {mode_name}\n"
            message += f"已尝试: {current_position}/{total_combinations} ({self.progress}%)\n"
            if saved_charset:
                message += f"字符集: {saved_charset}\n"
            if saved_min_length and saved_max_length:
                message += f"长度范围: {saved_min_length}-{saved_max_length}\n"
            message += f"\n 重要提示：\n"
            message += f"加载进度后，程序会显示保存的参数信息，但不会自动应用到界面。\n"
            message += f"您必须手动点击选择模式、字符集、长度范围等设置，\n"
            message += f"确保与保存的进度一致，然后再开始破解。\n"
            message += f"如果手动没有配置，模式可能会不同，导致继续破解失败。\n\n"
            message += f"是否现在开始破解？\n"
            message += f"（建议先手动检查并配置所有设置）"
            
            reply = self._create_message_box(
                "加载成功",
                message,
                QMessageBox.Question,
                buttons=QMessageBox.Yes | QMessageBox.No
            ).exec_()
            
            if reply == QMessageBox.Yes:
                self.resume_from_loaded_progress = True
                self.log("[继续破解] 已启用保存进度参数，将从保存位置继续", "INFO")
                self.start_crack()
        else:
            self.update_status("未找到保存的进度文件 | v1.1.3", 3000)
            self._create_message_box("提示", "未找到保存的进度文件。", QMessageBox.Information).exec_()

    def export_result(self):
        if not self.found_password or not self.file_path:
            self._create_message_box("提示", "没有可导出的破解结果。", QMessageBox.Information).exec_()
            return

        output_dir = "crack_results"
        os.makedirs(output_dir, exist_ok=True)
        file_name = os.path.basename(self.file_path)
        base_name = os.path.splitext(file_name)[0]
        
        file_size = os.path.getsize(self.file_path) if os.path.exists(self.file_path) else 0
        file_type = file_utils.detect_file_type(self.file_path)
        metadata = file_utils.analyze_file_metadata(self.file_path)
        
        if file_size < 1024:
            size_str = f"{file_size} B"
        elif file_size < 1024 * 1024:
            size_str = f"{file_size / 1024:.2f} KB"
        elif file_size < 1024 * 1024 * 1024:
            size_str = f"{file_size / (1024 * 1024):.2f} MB"
        else:
            size_str = f"{file_size / (1024 * 1024 * 1024):.2f} GB"
        
        txt_file = os.path.join(output_dir, f"{base_name}_cracked.txt")
        current_time = time.strftime('%Y-%m-%d %H:%M:%S')
        
        with open(txt_file, 'w', encoding='utf-8') as f:
            line = "=" * 92
            subline = "-" * 92

            f.write("密码破解成功报告\n")
            f.write(line + "\n")
            f.write(f"生成时间: {current_time}\n")
            f.write(f"工具版本: v1.1.3\n")
            f.write(line + "\n\n")

            f.write("[文件信息]\n")
            f.write(f"- 文件路径 : {self.file_path}\n")
            f.write(f"- 文件名   : {file_name}\n")
            f.write(f"- 文件类型 : {file_type.upper()}\n")
            f.write(f"- 文件大小 : {size_str}\n")
            is_encrypted = metadata.get('is_encrypted', False)
            if is_encrypted:
                encryption_method = metadata.get('encryption_method', '未知')
                f.write(f"- 加密状态 : 已加密 ({encryption_method})\n")
            else:
                f.write("- 加密状态 : 未加密\n")
            if metadata.get('num_files', 0) > 0:
                f.write(f"- 包含文件 : {metadata['num_files']} 个\n")
            f.write(subline + "\n")

            f.write("[破解结果]\n")
            f.write(f"- 破解密码 : {self.found_password}\n")
            f.write(f"- 破解时间 : {current_time}\n")
            f.write(f"- 破解模式 : {getattr(self, 'mode_var', 'brute').upper()}\n")
            f.write(subline + "\n")

            try:
                analysis = password_analyzer.analyze_password_strength(self.found_password)
                f.write("[密码强度分析]\n")
                f.write(f"- 强度等级 : {analysis['strength']}\n")
                f.write(f"- 评分     : {analysis['score']}/{analysis['max_score']} 分\n")
                f.write(f"- 熵值     : {analysis['details'].get('entropy', 0):.2f}\n")
                feedback = analysis.get('feedback', [])[:5]
                if feedback:
                    f.write("- 详细分析 :\n")
                    for item in feedback:
                        item_clean = item.replace('✓', '').replace('✗', '').replace('⚠', '').replace('💡', '').strip()
                        f.write(f"  • {item_clean}\n")
                f.write(subline + "\n")
            except Exception:
                pass

            try:
                crack_time = password_analyzer.estimate_crack_time(self.found_password)
                if crack_time['years'] > 0:
                    time_str = f"{crack_time['years']:.2f} 年"
                elif crack_time['days'] > 0:
                    time_str = f"{crack_time['days']:.2f} 天"
                elif crack_time['hours'] > 0:
                    time_str = f"{crack_time['hours']:.2f} 小时"
                else:
                    time_str = f"{crack_time['minutes']:.2f} 分钟"

                f.write("[破解时间估算]\n")
                f.write(f"- 预计时间 : {time_str}\n")
                f.write(f"- 假设速度 : {crack_time['attempts_per_second']:,} 次/秒\n")
                f.write(f"- 总组合数 : {crack_time['total_combinations']}\n")
                f.write(subline + "\n")
            except Exception:
                pass

            f.write("\n" + line + "\n")
            f.write("© 2026 压缩包密码恢复工具 v1.1.3\n")
            f.write("本工具仅供恢复密码，请勿用于非法用途\n")
            f.write(line + "\n")
        
        
        self.log(f"结果已导出到: {txt_file}", "SUCCESS")
        self.update_status(f"结果已导出: {os.path.basename(txt_file)} | v1.1.3")
        self._create_message_box("导出成功", f"破解结果已导出到:\n{txt_file}\n\n格式已优化为专业报告样式！", QMessageBox.Information).exec_()

    def copy_password(self):
        if self.found_password:
            clipboard = QApplication.clipboard()
            clipboard.setText(self.found_password)
            self._create_message_box("复制成功", "密码已复制到剪贴板！", QMessageBox.Information).exec_()
        else:
            self._create_message_box("提示", "没有可复制的密码。", QMessageBox.Information).exec_()

    def analyze_password(self):
        if not self.found_password:
            self._create_message_box("提示", "没有密码可供分析。", QMessageBox.Information).exec_()
            return

        analysis = password_analyzer.analyze_password_strength(self.found_password)
        pattern = password_analyzer.analyze_password_pattern(self.found_password)
        crack_time = password_analyzer.estimate_crack_time(self.found_password)

        pwd = self.found_password
        length = len(pwd)
        strength = analysis.get("strength", "未知")
        score = analysis.get("score", 0)
        max_score = analysis.get("max_score", 10)
        entropy = analysis.get("details", {}).get("entropy", 0)
        feedback_list = analysis.get("feedback", [])

        crack_time_text = ""
        total_combinations = 0
        attempts_per_second = 0
        if crack_time:
            total_combinations = crack_time.get("total_combinations", 0)
            attempts_per_second = crack_time.get("attempts_per_second", 0)
            if crack_time.get("years", 0) > 0:
                crack_time_text = f"{crack_time['years']:.2f} 年"
            elif crack_time.get("days", 0) > 0:
                crack_time_text = f"{crack_time['days']:.2f} 天"
            elif crack_time.get("hours", 0) > 0:
                crack_time_text = f"{crack_time['hours']:.2f} 小时"
            else:
                crack_time_text = f"{crack_time.get('minutes', 0):.2f} 分钟"

        text_report = []
        text_report.append("🔍 密码分析报告")
        text_report.append("=" * 50)
        text_report.append("")
        text_report.append(f"密码: {pwd}")
        text_report.append(f"长度: {length} 位")
        text_report.append("")
        text_report.append("📊 强度评估")
        text_report.append(f"强度等级: {strength} ({score}/{max_score} 分)")
        text_report.append(f"熵值: {entropy}")
        text_report.append("")
        text_report.append("📝 详细分析")
        for item in feedback_list:
            text_report.append(f"- {item}")

        if pattern:
            text_report.append("")
            text_report.append("🔍 模式识别")
            if pattern.get("has_date"):
                text_report.append("✓ 包含日期模式")
            if pattern.get("has_phone"):
                text_report.append("✓ 包含手机号模式")
            if pattern.get("has_email_part"):
                text_report.append("✓ 包含邮箱部分")
            text_report.append(f"模式类型: {pattern.get('pattern_type', 'unknown')}")

        if crack_time:
            text_report.append("")
            text_report.append(f"⏱️ 破解时间估算 (假设: {attempts_per_second:,} 次/秒)")
            text_report.append(f"预计时间: {crack_time_text}")
            text_report.append(f"总组合数: {total_combinations}")

        text_report_str = "\n".join(text_report)

        feedback_items_html = ""
        for item in feedback_list:
            feedback_items_html += f"<li>{item}</li>"

        pattern_html = ""
        if pattern:
            pattern_points = []
            if pattern.get("has_date"):
                pattern_points.append("包含日期模式")
            if pattern.get("has_phone"):
                pattern_points.append("包含手机号模式")
            if pattern.get("has_email_part"):
                pattern_points.append("包含邮箱部分")
            if pattern_points:
                li_html = "".join(f"<li>{p}</li>" for p in pattern_points)
                pattern_html = f"""
                    <h4 style='margin: 10px 0 4px; color:#f1c40f;'>🔍 模式识别</h4>
                    <ul style='margin:0 0 4px 18px; padding:0; color:#ffffff;'>{li_html}</ul>
                """
            pattern_html += f"<div style='margin-top:2px;color:#e0e0e0;'>模式类型：{pattern.get('pattern_type', 'unknown')}</div>"

        crack_html = ""
        if crack_time:
            crack_html = f"""
                <h4 style='margin: 10px 0 4px; color:#00e676;'>⏱️ 破解时间估算</h4>
                <div style='margin-left:4px; color:#ffffff;'>
                    <div>假设尝试速度：<b>{attempts_per_second:,}</b> 次/秒</div>
                    <div>预计需要时间：<b>{crack_time_text}</b></div>
                    <div>总组合数：<b>{total_combinations}</b></div>
                </div>
            """

        html_report = f"""
        <div style="font-family:'Microsoft YaHei',Segoe UI,Arial; font-size:12pt;
                    background-color:#1b1b2f; color:#ffffff; padding:16px 18px;
                    border-radius:10px; border:1px solid #3f51b5;">
            <div style="font-size:14pt; font-weight:bold; color:#00e5ff; margin-bottom:8px;">
                🔍 密码分析报告
            </div>
            <div style="margin-bottom:12px; padding:8px 10px; border-radius:8px;
                        background:rgba(63,81,181,0.35);">
                <div style="margin-bottom:4px; color:#ffffff;">当前密码：<b style="color:#ffeb3b;">{pwd}</b></div>
                <div style="color:#ffffff;">长度：<b>{length}</b> 位</div>
            </div>

            <div style="margin-bottom:10px;">
                <h4 style="margin:0 0 4px; color:#4caf50;">📊 强度评估</h4>
                <div style="margin-left:4px;">
                    <div>强度等级：<b style="color:#4caf50;">{strength}</b>
                        <span style="color:#e0e0e0;">（{score}/{max_score} 分）</span>
                    </div>
                    <div style="color:#e0e0e0;">熵值：<b>{entropy}</b></div>
                </div>
            </div>

            <div style="margin-bottom:8px;">
                <h4 style="margin:0 0 4px; color:#ffa726;">📝 详细分析</h4>
                <ul style="margin:0 0 0 18px; padding:0; color:#ffffff;">
                    {feedback_items_html}
                </ul>
            </div>

            {pattern_html}
            {crack_html}
        </div>
        """

        self.result_text.clear()
        self.result_text.setHtml(html_report)

        dialog = QDialog(self)
        dialog.setWindowTitle("密码强度分析")
        dialog.setModal(True)
        dialog.resize(520, 520)

        layout = QVBoxLayout()
        dialog.setLayout(layout)

        text_widget = QTextEdit(dialog)
        text_widget.setReadOnly(True)
        text_widget.setPlainText(text_report_str)
        text_widget.setStyleSheet("""
            QTextEdit {
                background-color: #ffffff;
                color: #000000;
                font-size: 11pt;
                font-family: 'Microsoft YaHei', Segoe UI, Arial;
            }
        """)
        layout.addWidget(text_widget)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok, parent=dialog)
        button_box.accepted.connect(dialog.accept)
        button_box.setStyleSheet("""
            QPushButton {
                min-width: 80px;
                padding: 6px 14px;
                font-size: 10pt;
            }
        """)
        layout.addWidget(button_box)

        dialog.exec_()
    
    @pyqtSlot()
    def _create_crack_window_main_thread(self):
        if not self._pending_window_creation:
            return
        
        params = self._pending_window_creation
        self._pending_window_creation = None
        
        self.crack_window = self.crack_window_manager.create_crack_window(
            file_path=params['file_path'],
            crack_mode=params['crack_mode'],
            auto_start=params['auto_start'],
            **params['crack_params']
        )
        if self.crack_window:
            self.crack_window.show()
            self.crack_window.raise_()
            self.crack_window.activateWindow()
        if self.crack_window:
            self.crack_window.show()
            self.crack_window.raise_()
            self.crack_window.activateWindow()
        
        def on_crack_result(password, time_taken=0, attempts=0):
            if password:
                self.post_crack_update(password, time_taken, attempts)
                self.log(f"破解窗口返回结果: {password}")
            else:
                self.post_crack_update(None, 0, 0)
                self.log("破解窗口返回: 未找到密码")
        
        self.crack_window.result_callback = on_crack_result

    @pyqtSlot(str, str)
    def _append_log_safe(self, message: str, level: str):
        if not hasattr(self, 'log_text'):
            return

        timestamp = time.strftime("[%Y-%m-%d %H:%M:%S]")
        level_icons = {
            "INFO": "ℹ️", "WARNING": "⚠️", "ERROR": "❌",
            "SUCCESS": "✅", "DEBUG": "🔍"
        }
        icon = level_icons.get(level, "ℹ️")
        
        log_line = f"{timestamp} [{level}] {message}"
        log_entry = {
            'timestamp': timestamp, 'level': level,
            'message': message, 'full_line': log_line
        }
        
        if not hasattr(self, 'log_history'):
            self.log_history = []
        self.log_history.append(log_entry)
        if len(self.log_history) > 1000:
            self.log_history.pop(0)

        if "系统公告" in message:
            return

        color = {
            "INFO": "#3498db", "WARNING": "#f39c12", "ERROR": "#e74c3c",
            "SUCCESS": "#27ae60", "DEBUG": "#95a5a6"
        }.get(level, "#2c3e50")
        
        html_line = f'<span style="color: {color};">{icon} {log_line}</span>'
        self.log_text.append(html_line)

        scrollbar = self.log_text.verticalScrollBar()
        if scrollbar and scrollbar.value() >= scrollbar.maximum() - 50:
            scrollbar.setValue(scrollbar.maximum())

    def log(self, message: str, level: str = "INFO"):
        self.log_signal.emit(message, level)


    def show_queue_manager(self):
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QHBoxLayout, QListWidget, QPushButton, QLabel
        
        dialog = QDialog(self)
        dialog.setWindowTitle("批量破解队列管理器")
        dialog.setGeometry(200, 200, 600, 500)
        dialog.setModal(True)
        
        layout = QVBoxLayout()
        
        queue_list = QListWidget()
        queue_items = self.batch_manager.get_queue()
        for i, item in enumerate(queue_items):
            status_icon = {
                'pending': '⏳',
                'processing': '🔄',
                'completed': '✅',
                'failed': '❌'
            }.get(item.get('status', 'pending'), '⏳')
            queue_list.addItem(f"{status_icon} [{i+1}] {item.get('file_name', 'Unknown')} ({item.get('mode', 'unknown')})")
        
        layout.addWidget(QLabel(f"队列文件数: {len(queue_items)}"))
        layout.addWidget(queue_list)
        
        btn_layout = QHBoxLayout()
        remove_btn = QPushButton("移除选中")
        remove_btn.clicked.connect(lambda: self.remove_from_queue(queue_list.currentRow(), dialog))
        btn_layout.addWidget(remove_btn)
        
        clear_btn = QPushButton("清空队列")
        clear_btn.clicked.connect(lambda: self.clear_queue(dialog))
        btn_layout.addWidget(clear_btn)
        
        start_batch_btn = QPushButton("🚀 开始批量破解")
        start_batch_btn.clicked.connect(lambda: (dialog.close(), self.start_batch_crack()))
        start_batch_btn.setEnabled(len([q for q in queue_items if q.get('status') == 'pending']) > 0)
        btn_layout.addWidget(start_batch_btn)
        
        progress_btn = QPushButton("查看进度")
        progress_btn.clicked.connect(lambda: self.show_queue_progress(dialog))
        btn_layout.addWidget(progress_btn)
        
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dialog.close)
        btn_layout.addWidget(close_btn)
        
        layout.addLayout(btn_layout)
        dialog.setLayout(layout)
        dialog.exec_()
    
    def remove_from_queue(self, index: int, dialog):
        if self.batch_manager.remove_file(index):
            dialog.close()
            self.show_queue_manager()
            self.log(f"已从队列移除文件", "INFO")
    
    def clear_queue(self, dialog):
        reply = QMessageBox.question(self, "确认", "确定要清空整个队列吗？", 
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.batch_manager.clear_queue()
            dialog.close()
            self.log("队列已清空", "INFO")
    
    def show_queue_progress(self, parent_dialog):
        progress = self.batch_manager.get_progress()
        msg = f"""批量处理进度:
        
总计: {progress['total']} 个文件
已完成: {progress['completed']} 个
失败: {progress['failed']} 个
待处理: {progress['pending']} 个
处理中: {progress['processing']} 个

总体进度: {progress['progress_percent']}%
"""
        msg_box = QMessageBox(parent_dialog)
        msg_box.setWindowTitle("队列进度")
        msg_box.setText(msg)
        msg_box.setIcon(QMessageBox.Information)
        msg_box.setStandardButtons(QMessageBox.Ok)
        msg_box.setStyleSheet("""
            QMessageBox {
                background-color: #ffffff;
            }
            QMessageBox QLabel {
                color: #1a1a1a;
                font-size: 11pt;
                font-weight: 500;
                background-color: transparent;
                min-width: 300px;
            }
            QMessageBox QPushButton {
                background-color: #00b8d4;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-weight: bold;
                font-size: 10pt;
                min-width: 80px;
            }
            QMessageBox QPushButton:hover {
                background-color: #00d4ff;
            }
        """)
        msg_box.exec_()
    
    def start_batch_crack(self):
        queue_items = self.batch_manager.get_queue()
        pending_items = [item for item in queue_items if item.get('status') == 'pending']
        
        if not pending_items:
            self._create_message_box("提示", "队列中没有待处理的文件！", QMessageBox.Information).exec_()
            return
        
        if self.is_running:
            self._create_message_box("提示", "当前有破解任务正在进行中，请等待完成！", QMessageBox.Warning).exec_()
            return
        
        reply = QMessageBox.question(self, "确认", f"确定要开始批量破解吗？\n队列中共有 {len(pending_items)} 个文件待处理", 
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.log(f"开始批量破解，队列中共 {len(pending_items)} 个文件", "INFO")
            self._batch_crack_worker()
    
    def _batch_crack_worker(self):
        self.batch_cracking = True
        self.batch_current_index = 0
        self.batch_password_result = None
        self.batch_crack_window = None
        
        self._process_next_batch_file()
    
    def _process_next_batch_file(self):
        if not self.batch_cracking:
            return
        
        queue_items = self.batch_manager.get_queue()
        pending_items = [item for item in queue_items if item.get('status') == 'pending']
        
        if not pending_items:
            self.batch_cracking = False
            progress = self.batch_manager.get_progress()
            self._batch_crack_complete(progress['completed'], progress['failed'])
            return
        
        current_file = None
        for item in queue_items:
            if item.get('status') == 'pending':
                current_file = item
                break
        
        if not current_file:
            self.batch_cracking = False
            progress = self.batch_manager.get_progress()
            self._batch_crack_complete(progress['completed'], progress['failed'])
            return
        
        self.batch_manager.mark_processing()
        
        self.file_path = current_file['file_path']
        mode = current_file.get('mode', 'brute')
        params = current_file.get('params', {})
        
        if 'file_ext' not in params:
            params['file_ext'] = os.path.splitext(self.file_path)[1].lower()
        
        progress_info = self.batch_manager.get_progress()
        self.progress_label.setText(f"批量破解中: {current_file['file_name']} ({progress_info['progress_percent']:.1f}%)")
        self.progress_bar.setValue(int(progress_info['progress_percent']))
        
        self.log(f"开始破解队列文件 [{progress_info['completed'] + progress_info['failed'] + 1}/{progress_info['total']}]: {current_file['file_name']}", "INFO")
        
        self.batch_password_result = None
        
        try:
            self.batch_crack_window = self.crack_window_manager.create_crack_window(
                file_path=self.file_path,
                crack_mode=mode,
                auto_start=True,
                **params
            )
            
            def on_batch_result(password):
                if not self.batch_cracking:
                    return
                
                self.batch_password_result = password
                
                if password:
                    result = {
                        'success': True,
                        'password': password,
                        'mode': mode
                    }
                    self.batch_manager.mark_complete(result)
                    self.log(f"队列文件破解成功: {current_file['file_name']} -> {password}", "SUCCESS")
                    
                    result_data = {
                        'success': True,
                        'password': password,
                        'time_taken': 0,
                        'attempts': 0,
                        'mode': mode
                    }
                    progress_manager.save_crack_statistics(self.file_path, result_data)
                else:
                    error = "破解失败"
                    self.batch_manager.mark_failed(error)
                    self.log(f"队列文件破解失败: {current_file['file_name']} - {error}", "ERROR")
                
                QTimer.singleShot(1000, lambda: self._close_batch_window_and_continue())
            
            self.batch_crack_window.set_result_callback(on_batch_result)
            
            def on_window_closed():
                if not self.batch_cracking:
                    return
                
                if self.batch_password_result is None:
                    self.batch_manager.mark_failed("用户取消")
                    self.log(f"队列文件破解取消: {current_file['file_name']}", "WARNING")
                
                QTimer.singleShot(500, self._process_next_batch_file)
            
            self.batch_crack_window.finished.connect(on_window_closed)
            
        except Exception as e:
            self.log(f"批量破解出错: {e}", "ERROR")
            self.batch_manager.mark_failed(str(e))
            if self.batch_cracking:
                QTimer.singleShot(500, self._process_next_batch_file)
    
    def _close_batch_window_and_continue(self):
        if self.batch_crack_window:
            try:
                self.batch_crack_window.close()
            except:
                pass
            self.batch_crack_window = None
        
        if self.batch_cracking:
            QTimer.singleShot(300, self._process_next_batch_file)
    
    @pyqtSlot(str, int)
    def _update_batch_ui(self, file_name, progress_percent):
        self.progress_label.setText(f"批量破解中: {file_name} ({progress_percent}%)")
        self.progress_bar.setValue(progress_percent)
    
    @pyqtSlot()
    def _update_batch_progress(self):
        progress = self.batch_manager.get_progress()
        self.progress_bar.setValue(progress['progress_percent'])
    
    def stop_batch_crack(self):
        if self.batch_cracking:
            reply = QMessageBox.question(self, "确认", "确定要停止批量破解吗？", 
                                         QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.batch_cracking = False
                if self.batch_crack_window:
                    try:
                        self.batch_crack_window.close()
                    except:
                        pass
                    self.batch_crack_window = None
                self.log("批量破解已停止", "WARNING")
                self.reset_ui_after_crack()
    
    def _batch_crack_complete(self, completed, failed):
        self.batch_cracking = False
        self.log(f"批量破解完成！成功: {completed} 个, 失败: {failed} 个", "SUCCESS")
        self.progress_label.setText(f"批量破解完成: 成功 {completed} 个, 失败 {failed} 个")
        self.progress_bar.setValue(100)
        self.update_status(f"批量破解完成: 成功 {completed} 个, 失败 {failed} 个 | v1.1.0")
        self._create_message_box("批量破解完成", f"批量破解已完成！\n\n成功: {completed} 个\n失败: {failed} 个", QMessageBox.Information).exec_()
        self.reset_ui_after_crack()
    
    def _batch_crack_error(self, error_msg):
        self.batch_cracking = False
        self.log(f"批量破解出错: {error_msg}", "ERROR")
        self._create_message_box("批量破解错误", f"批量破解过程中发生错误：\n{error_msg}", QMessageBox.Critical).exec_()
        self.reset_ui_after_crack()
    
    def show_statistics(self):
        
        self.update_status("正在加载统计信息... | v1.1.3", return_to_default=False)
        stats = progress_manager.load_crack_statistics()
        
        total = stats.get('total_cracks', 0)
        successful = stats.get('successful_cracks', 0)
        failed = stats.get('failed_cracks', 0)
        success_rate = stats.get('success_rate', 0.0)
        
        if total == 0:
            msg = """📊 破解统计信息

暂无破解记录

提示：破解成功后会自动记录统计信息
"""
        else:
            success_rate = stats.get('success_rate', 0.0)
            success_probability = stats.get('success_probability', 0)
            msg = f"""📊 破解统计信息

总计破解次数: {total}
成功破解: {successful} ✓
失败破解: {failed} ✗
实际成功率: {success_rate}% 
估算成功概率: {success_probability}% (基于平均破解时间和尝试次数)

平均破解时间: {stats.get('average_time', 0):.2f} 秒
平均尝试次数: {stats.get('average_attempts', 0):,.0f} 次

总耗时: {stats.get('total_time', 0):.2f} 秒
总尝试次数: {stats.get('total_attempts', 0):,} 次

历史记录: {len(stats.get('crack_history', []))} 条
"""
        msg_box = QMessageBox(self)
        msg_box.setWindowTitle("破解统计")
        msg_box.setText(msg)
        msg_box.setIcon(QMessageBox.Information)
        msg_box.setStandardButtons(QMessageBox.Ok)
        msg_box.setStyleSheet("""
            QMessageBox {
                background-color: #ffffff;
            }
            QMessageBox QLabel {
                color: #2c3e50;
                font-size: 11pt;
                background-color: transparent;
                min-width: 350px;
                font-family: 'Consolas', 'Microsoft YaHei', monospace;
            }
            QMessageBox QPushButton {
                background-color: #00b8d4;
                color: white;
                border: none;
                border-radius: 6px;
                padding: 8px 20px;
                font-weight: bold;
                font-size: 10pt;
                min-width: 80px;
            }
            QMessageBox QPushButton:hover {
                background-color: #00d4ff;
            }
        """)
        msg_box.exec_()
        self.update_status("统计信息已显示 | v1.1.3")

    def show_classic_manager(self):

        stats = progress_manager.load_crack_statistics()
        history = stats.get('crack_history', [])

        dialog = QDialog(self)
        dialog.setWindowTitle("⭐ 经典管理 - 破解历史记录")
        dialog.resize(880, 520)
        dialog.setStyleSheet("""
            QDialog {
                background-color: #f5f5f5;
            }
        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)
        dialog.setLayout(layout)

        stats_info = stats
        total_records = len(history)
        success_count = sum(1 for r in history if r.get('success', False))
        success_rate = stats.get('success_rate', (success_count / total_records * 100) if total_records > 0 else 0)
        
        stats_widget = QWidget()
        stats_layout = QHBoxLayout()
        stats_layout.setContentsMargins(0, 0, 0, 0)
        stats_widget.setLayout(stats_layout)
        
        stats_text = f"📊 总记录数: {total_records} | ✅ 成功: {success_count} | ❌ 失败: {total_records - success_count} | 📈 实际成功率: {success_rate:.1f}%"
        stats_label = QLabel(stats_text)
        stats_label.setStyleSheet("""
            QLabel {
                color: #1a1a1a;
                font-weight: bold;
                font-size: 10pt;
                padding: 6px;
                background-color: #ffffff;
                border-radius: 6px;
                border: 1px solid #e0e0e0;
            }
        """)
        stats_layout.addWidget(stats_label)
        stats_layout.addStretch()
        
        layout.addWidget(stats_widget)
        
        filter_widget = QWidget()
        filter_layout = QHBoxLayout()
        filter_layout.setContentsMargins(0, 0, 0, 0)
        filter_widget.setLayout(filter_layout)
        
        search_label = QLabel("🔍 搜索:")
        search_label.setStyleSheet("""
            QLabel {
                color: #1a1a1a;
                font-size: 10pt;
                font-weight: 500;
                padding: 4px 0px;
            }
        """)
        filter_layout.addWidget(search_label)
        
        search_input = QLineEdit()
        search_input.setPlaceholderText("输入文件名、密码或模式进行搜索...")
        search_input.setStyleSheet("""
            QLineEdit {
                background-color: #ffffff;
                color: #1a1a1a;
                padding: 6px 10px;
                border: 2px solid #7c3aed;
                border-radius: 6px;
                font-size: 10pt;
                font-weight: 400;
            }
            QLineEdit:focus {
                border: 2px solid #8b5cf6;
                background-color: #faf5ff;
            }
            QLineEdit::placeholder {
                color: #999999;
                font-size: 10pt;
            }
        """)
        filter_layout.addWidget(search_input, stretch=2)
        
        result_filter = QComboBox()
        result_filter.addItems(["全部结果", "仅成功", "仅失败"])
        result_filter.setStyleSheet("""
            QComboBox {
                background-color: #ffffff;
                color: #1a1a1a;
                padding: 6px 10px;
                border: 2px solid #7c3aed;
                border-radius: 6px;
                font-size: 10pt;
                font-weight: 500;
                min-width: 100px;
            }
            QComboBox:hover {
                background-color: #faf5ff;
                border: 2px solid #8b5cf6;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 6px solid #7c3aed;
                width: 0;
                height: 0;
            }
            QComboBox QAbstractItemView {
                background-color: #ffffff;
                color: #1a1a1a;
                border: 2px solid #7c3aed;
                border-radius: 6px;
                selection-background-color: #7c3aed;
                selection-color: #ffffff;
                padding: 4px;
            }
            QComboBox QAbstractItemView::item {
                padding: 6px 10px;
                font-size: 10pt;
                min-height: 24px;
            }
            QComboBox QAbstractItemView::item:hover {
                background-color: #e9d5ff;
                color: #1a1a1a;
            }
            QComboBox QAbstractItemView::item:selected {
                background-color: #7c3aed;
                color: #ffffff;
            }
        """)
        filter_layout.addWidget(result_filter)
        
        mode_filter = QComboBox()
        mode_filter.addItems(["全部模式", "暴力破解", "字典破解", "AI智能破解", "GPU加速破解"])
        mode_filter.setStyleSheet("""
            QComboBox {
                background-color: #ffffff;
                color: #1a1a1a;
                padding: 6px 10px;
                border: 2px solid #7c3aed;
                border-radius: 6px;
                font-size: 10pt;
                font-weight: 500;
                min-width: 120px;
            }
            QComboBox:hover {
                background-color: #faf5ff;
                border: 2px solid #8b5cf6;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 5px solid transparent;
                border-right: 5px solid transparent;
                border-top: 6px solid #7c3aed;
                width: 0;
                height: 0;
            }
            QComboBox QAbstractItemView {
                background-color: #ffffff;
                color: #1a1a1a;
                border: 2px solid #7c3aed;
                border-radius: 6px;
                selection-background-color: #7c3aed;
                selection-color: #ffffff;
                padding: 4px;
            }
            QComboBox QAbstractItemView::item {
                padding: 6px 10px;
                font-size: 10pt;
                min-height: 24px;
            }
            QComboBox QAbstractItemView::item:hover {
                background-color: #e9d5ff;
                color: #1a1a1a;
            }
            QComboBox QAbstractItemView::item:selected {
                background-color: #7c3aed;
                color: #ffffff;
            }
        """)
        filter_layout.addWidget(mode_filter)
        
        layout.addWidget(filter_widget)

        table = QTableWidget(dialog)
        table.setColumnCount(7)
        table.setHorizontalHeaderLabels([
            "时间", "文件名", "结果", "密码", "模式", "耗时(秒)", "尝试次数"
        ])

        all_records = list(history)[::-1]
        filtered_records = all_records.copy()
        
        def apply_filters():
            nonlocal filtered_records
            search_text = search_input.text().lower()
            result_type = result_filter.currentText()
            mode_type = mode_filter.currentText()
            
            filtered_records = []
            for record in all_records:
                if search_text:
                    file_name = record.get('file_name', '').lower()
                    password = record.get('password', '').lower()
                    mode = record.get('mode', '')
                    mode_names = {
                        'brute': '暴力破解',
                        'dict': '字典破解',
                        'ai': 'AI智能破解',
                        'gpu': 'GPU加速破解'
                    }
                    mode_name = mode_names.get(mode, mode).lower()
                    
                    if search_text not in file_name and search_text not in password and search_text not in mode_name:
                        continue
                
                if result_type == "仅成功" and not record.get('success', False):
                    continue
                if result_type == "仅失败" and record.get('success', False):
                    continue
                
                if mode_type != "全部模式":
                    mode = record.get('mode', '')
                    mode_names = {
                        'brute': '暴力破解',
                        'dict': '字典破解',
                        'ai': 'AI智能破解',
                        'gpu': 'GPU加速破解'
                    }
                    if mode_names.get(mode, mode) != mode_type:
                        continue
                
                filtered_records.append(record)
            
            table.setRowCount(len(filtered_records))
            for row, record in enumerate(filtered_records):
                populate_table_row(table, row, record)
        
        def populate_table_row(tbl, row, record):
            file_name = record.get('file_name', '')
            file_path = record.get('file_path', '')
            ts = record.get('timestamp', '')
            success = record.get('success', False)
            password = record.get('password', '')
            time_taken = record.get('time_taken', 0)
            attempts = record.get('attempts', 0)
            mode = record.get('mode', 'unknown')
            
            item_time = QTableWidgetItem(ts.replace("T", " ")[:19])
            item_time.setData(Qt.UserRole, record)
            tbl.setItem(row, 0, item_time)
            
            item_file = QTableWidgetItem(file_name)
            item_file.setToolTip(file_path)
            item_file.setData(Qt.UserRole, file_path)
            tbl.setItem(row, 1, item_file)
            
            result_text = "成功" if success else "失败"
            item_result = QTableWidgetItem(result_text)
            item_result.setForeground(Qt.green if success else Qt.red)
            tbl.setItem(row, 2, item_result)
            
            display_pwd = password if len(password) <= 12 else (password[:8] + "...")
            item_pwd = QTableWidgetItem(display_pwd or "(未找到)")
            item_pwd.setData(Qt.UserRole, password)
            tbl.setItem(row, 3, item_pwd)
            
            mode_names = {
                'brute': '暴力破解',
                'dict': '字典破解',
                'ai': 'AI智能破解',
                'gpu': 'GPU加速破解'
            }
            item_mode = QTableWidgetItem(mode_names.get(mode, mode))
            tbl.setItem(row, 4, item_mode)
            
            item_time_taken = QTableWidgetItem(f"{time_taken:.2f}")
            tbl.setItem(row, 5, item_time_taken)
            
            item_attempts = QTableWidgetItem(f"{attempts:,}")
            tbl.setItem(row, 6, item_attempts)
        
        search_input.textChanged.connect(apply_filters)
        result_filter.currentTextChanged.connect(apply_filters)
        mode_filter.currentTextChanged.connect(apply_filters)
        
        records = filtered_records
        table.setRowCount(len(records))

        for row, record in enumerate(records):
            populate_table_row(table, row, record)

        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeToContents)
        table.setSelectionBehavior(QTableWidget.SelectRows)
        table.setSelectionMode(QTableWidget.SingleSelection)
        table.setAlternatingRowColors(True)
        table.setSortingEnabled(True)
        table.setStyleSheet("""
            QTableWidget {
                gridline-color: #e0e0e0;
            }
            QHeaderView::section {
                background-color: #f5f5f5;
                padding: 4px;
                border: 1px solid #d0d0d0;
                font-weight: bold;
            }
        """)
        layout.addWidget(table)

        def show_record_details(row):
            if row < 0:
                return
            item_time = table.item(row, 0)
            if not item_time:
                return
            record = item_time.data(Qt.UserRole) or {}
            
            mode_names = {
                'brute': '暴力破解',
                'dict': '字典破解',
                'ai': 'AI智能破解',
                'gpu': 'GPU加速破解'
            }
            mode_display = mode_names.get(record.get('mode', ''), record.get('mode', 'unknown'))
            result_color = 'green' if record.get('success') else 'red'
            result_text = '✅ 成功' if record.get('success') else '❌ 失败'
            
            details_text = f"""
            <h3>📋 破解记录详细信息</h3>
            <table style="width:100%; border-collapse: collapse;">
            <tr><td style="padding: 5px; font-weight: bold;">时间:</td><td style="padding: 5px;">{record.get('timestamp', '').replace('T', ' ')[:19]}</td></tr>
            <tr><td style="padding: 5px; font-weight: bold;">文件名:</td><td style="padding: 5px;">{record.get('file_name', '')}</td></tr>
            <tr><td style="padding: 5px; font-weight: bold;">文件路径:</td><td style="padding: 5px;">{record.get('file_path', '')}</td></tr>
            <tr><td style="padding: 5px; font-weight: bold;">结果:</td><td style="padding: 5px; color: {result_color};">{result_text}</td></tr>
            <tr><td style="padding: 5px; font-weight: bold;">密码:</td><td style="padding: 5px; font-family: monospace;">{record.get('password', '(未找到)')}</td></tr>
            <tr><td style="padding: 5px; font-weight: bold;">破解模式:</td><td style="padding: 5px;">{mode_display}</td></tr>
            <tr><td style="padding: 5px; font-weight: bold;">耗时:</td><td style="padding: 5px;">{record.get('time_taken', 0):.2f} 秒</td></tr>
            <tr><td style="padding: 5px; font-weight: bold;">尝试次数:</td><td style="padding: 5px;">{record.get('attempts', 0):,}</td></tr>
            </table>
            """
            
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("记录详细信息")
            msg_box.setTextFormat(Qt.RichText)
            msg_box.setText(details_text)
            msg_box.setStyleSheet("""
                QMessageBox {
                    background-color: #ffffff;
                }
                QMessageBox QLabel {
                    color: #2c3e50;
                    font-size: 10pt;
                }
            """)
            msg_box.exec_()
        
        table.cellDoubleClicked.connect(show_record_details)
        
        btn_layout = QHBoxLayout()

        copy_pwd_btn = QPushButton("📋 复制密码")
        open_folder_btn = QPushButton("📁 打开文件夹")
        delete_btn = QPushButton("🗑️ 删除记录")
        export_btn = QPushButton("💾 导出记录")
        clear_btn = QPushButton("🗑️ 清空统计")
        close_btn = QPushButton("❌ 关闭")

        btn_layout.addWidget(copy_pwd_btn)
        btn_layout.addWidget(open_folder_btn)
        btn_layout.addWidget(delete_btn)
        btn_layout.addWidget(export_btn)
        btn_layout.addStretch()
        btn_layout.addWidget(clear_btn)
        btn_layout.addWidget(close_btn)

        layout.addLayout(btn_layout)

        def get_current_record():
            row = table.currentRow()
            if row < 0:
                self._create_message_box("提示", "请先在列表中选择一条记录。", QMessageBox.Information).exec_()
                return None, row
            item_time = table.item(row, 0)
            if not item_time:
                return None, row
            return item_time.data(Qt.UserRole) or {}, row

        def copy_password():
            record, row = get_current_record()
            if record is None:
                return
            password = record.get('password', '')
            if not password:
                self._create_message_box("提示", "该记录没有可复制的密码。", QMessageBox.Information).exec_()
                return
            clipboard = QApplication.clipboard()
            clipboard.setText(password)
            self._create_message_box("复制成功", f"密码已复制到剪贴板：\n{password}", QMessageBox.Information).exec_()

        def open_folder():
            record, row = get_current_record()
            if record is None:
                return
            file_path = record.get('file_path', '')
            if not file_path or not os.path.exists(file_path):
                self._create_message_box("提示", "找不到该文件，可能已被移动或删除。", QMessageBox.Warning).exec_()
                return
            folder = os.path.dirname(os.path.abspath(file_path))
            try:
                if os.name == 'nt':
                    os.startfile(folder)
                else:
                    import subprocess
                    subprocess.Popen(['xdg-open', folder])
            except Exception as e:
                self._create_message_box("打开失败", f"无法打开文件夹：\n{str(e)}", QMessageBox.Warning).exec_()

        def clear_statistics():
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("清空统计")
            msg_box.setText("确定要清空所有破解统计和经典记录吗？\n此操作不可恢复。")
            msg_box.setIcon(QMessageBox.Warning)
            msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            msg_box.setDefaultButton(QMessageBox.No)
            msg_box.setStyleSheet("""
                QMessageBox {
                    background-color: #ffffff;
                }
                QMessageBox QLabel {
                    color: #2c3e50;
                    font-size: 11pt;
                    background-color: transparent;
                    min-width: 320px;
                }
                QMessageBox QPushButton {
                    background-color: #7c3aed;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    padding: 6px 18px;
                    font-weight: bold;
                    font-size: 10pt;
                    min-width: 72px;
                }
                QMessageBox QPushButton:hover {
                    background-color: #8b5cf6;
                }
            """)
            reply = msg_box.exec_()
            if reply == QMessageBox.Yes:
                if progress_manager.clear_statistics():
                    table.setRowCount(0)
                    self._create_message_box("完成", "统计信息已清空。", QMessageBox.Information).exec_()
                else:
                    self._create_message_box("错误", "清空统计信息失败。", QMessageBox.Critical).exec_()

        def delete_record():
            record, row = get_current_record()
            if record is None:
                return
            
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("删除记录")
            msg_box.setText(f"确定要删除这条记录吗？\n文件: {record.get('file_name', '')}\n时间: {record.get('timestamp', '').replace('T', ' ')[:19]}")
            msg_box.setIcon(QMessageBox.Warning)
            msg_box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            msg_box.setDefaultButton(QMessageBox.No)
            msg_box.setStyleSheet("""
                QMessageBox {
                    background-color: #ffffff;
                }
                QMessageBox QLabel {
                    color: #2c3e50;
                    font-size: 11pt;
                }
                QMessageBox QPushButton {
                    background-color: #7c3aed;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    padding: 6px 18px;
                    font-weight: bold;
                }
                QMessageBox QPushButton:hover {
                    background-color: #8b5cf6;
                }
            """)
            reply = msg_box.exec_()
            
            if reply == QMessageBox.Yes:
                stats = progress_manager.load_crack_statistics()
                history = stats.get('crack_history', [])
                timestamp = record.get('timestamp', '')
                file_path = record.get('file_path', '')
                history = [r for r in history if not (r.get('timestamp') == timestamp and r.get('file_path') == file_path)]
                stats['crack_history'] = history
                
                stats['total_cracks'] = len(history)
                stats['successful_cracks'] = sum(1 for r in history if r.get('success', False))
                stats['failed_cracks'] = len(history) - stats['successful_cracks']
                stats['total_time'] = sum(r.get('time_taken', 0) for r in history)
                stats['total_attempts'] = sum(r.get('attempts', 0) for r in history)
                
                import json
                from utils.progress_manager import STATS_DIR
                stats_file = os.path.join(STATS_DIR, "crack_statistics.json")
                with open(stats_file, 'w', encoding='utf-8') as f:
                    json.dump(stats, f, indent=4, ensure_ascii=False)
                
                all_records.clear()
                all_records.extend(list(history)[::-1])
                apply_filters()
                self._create_message_box("完成", "记录已删除。", QMessageBox.Information).exec_()
        
        def export_records():
            if not filtered_records:
                self._create_message_box("提示", "没有可导出的记录。", QMessageBox.Information).exec_()
                return
            
            file_path, file_type = QFileDialog.getSaveFileName(
                dialog, "导出记录", "", "CSV文件 (*.csv);;JSON文件 (*.json);;所有文件 (*.*)"
            )
            
            if not file_path:
                return
            
            try:
                if file_type == "CSV文件 (*.csv)" or file_path.endswith('.csv'):
                    import csv
                    with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                        writer = csv.writer(f)
                        writer.writerow(['时间', '文件名', '文件路径', '结果', '密码', '模式', '耗时(秒)', '尝试次数'])
                        for record in filtered_records:
                            mode_names = {
                                'brute': '暴力破解',
                                'dict': '字典破解',
                                'ai': 'AI智能破解',
                                'gpu': 'GPU加速破解'
                            }
                            mode = mode_names.get(record.get('mode', ''), record.get('mode', ''))
                            writer.writerow([
                                record.get('timestamp', '').replace('T', ' ')[:19],
                                record.get('file_name', ''),
                                record.get('file_path', ''),
                                '成功' if record.get('success') else '失败',
                                record.get('password', ''),
                                mode,
                                f"{record.get('time_taken', 0):.2f}",
                                record.get('attempts', 0)
                            ])
                else:
                    import json
                    with open(file_path, 'w', encoding='utf-8') as f:
                        json.dump(filtered_records, f, indent=4, ensure_ascii=False)
                
                self._create_message_box("导出成功", f"已成功导出 {len(filtered_records)} 条记录到：\n{file_path}", QMessageBox.Information).exec_()
            except Exception as e:
                self._create_message_box("导出失败", f"导出记录时出错：\n{str(e)}", QMessageBox.Critical).exec_()
        
        copy_pwd_btn.clicked.connect(copy_password)
        open_folder_btn.clicked.connect(open_folder)
        delete_btn.clicked.connect(delete_record)
        export_btn.clicked.connect(export_records)
        clear_btn.clicked.connect(clear_statistics)
        close_btn.clicked.connect(dialog.accept)

        dialog.exec_()
    
    def _build_gpu_health_summary(self, report: dict) -> tuple[str, str, str]:
        try:
            hc = report.get("hashcat", {}) if isinstance(report, dict) else {}
            available = bool(hc.get("available"))
            device_info = str(hc.get("device_info") or "")
            errors = hc.get("errors") or []
            errors_text = "\n".join(str(x) for x in errors)

            if not available:
                return (
                    "RED",
                    "🔴 GPU不可用",
                    "未检测到可用的 hashcat 可执行文件。\n请确认 hashcat.exe 路径与程序配置。"
                )

            if "No devices found" in device_info or "No OpenCL" in device_info or "No CUDA" in device_info:
                return (
                    "RED",
                    "🔴 GPU不可用",
                    "未发现可用GPU设备或OpenCL/CUDA运行时异常。\n请更新显卡驱动并安装OpenCL运行库。"
                )

            if "Falling back to OpenCL runtime" in device_info or "Failed to initialize NVIDIA RTC library" in device_info:
                return (
                    "YELLOW",
                    "🟡 GPU可用（存在兼容告警）",
                    "已检测到GPU并可使用OpenCL运行。\n但CUDA工具链不完整（通常不影响基本GPU破解）。"
                )

            if "Type...........: GPU" in device_info and not errors_text.strip():
                return (
                    "GREEN",
                    "🟢 GPU环境正常",
                    "已成功识别GPU设备，未发现明显错误，可正常使用GPU加速破解。"
                )

            return (
                "YELLOW",
                "🟡 GPU状态待确认",
                "已导出诊断信息，但状态不完全明确。\n建议将诊断文件发送给开发者进一步分析。"
            )
        except Exception:
            return (
                "YELLOW",
                "🟡 GPU状态待确认",
                "诊断文件已导出，但判读阶段发生异常。\n请将文件发送给开发者。"
            )

    def _build_gpu_quick_advice(self, level: str, title: str, summary: str, save_path: str) -> str:
        common_tail = f"\n诊断文件：{save_path}\n请把该文件发给开发者以便进一步排障。"

        if level == "GREEN":
            return (
                f"GPU诊断结论：{title}\n"
                f"说明：{summary}\n"
                "建议：当前GPU环境正常，可直接尝试GPU加速破解。若个别文件失败，请提供样本文件类型与模式参数。"
                + common_tail
            )

        if level == "RED":
            return (
                f"GPU诊断结论：{title}\n"
                f"说明：{summary}\n"
                "建议：请先检查hashcat路径、更新显卡驱动并安装OpenCL运行库；修复后重新导出诊断。"
                + common_tail
            )

        return (
            f"GPU诊断结论：{title}\n"
            f"说明：{summary}\n"
            "建议：GPU可用但存在兼容告警。通常可继续使用OpenCL进行GPU破解；如需更佳兼容性，建议更新NVIDIA驱动与CUDA工具链。"
            + common_tail
        )

    def export_gpu_diagnostics(self):
        try:
            from datetime import datetime
            save_path, _ = QFileDialog.getSaveFileName(
                self,
                "导出GPU诊断信息",
                f"gpu_diagnostics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                "JSON 文件 (*.json)"
            )
            if not save_path:
                return

            ok, msg = hashcat_engine.export_gpu_diagnostics(save_path)
            if ok:
                self.log(f"✅ GPU诊断文件已导出：{save_path}", "SUCCESS")

                level = "YELLOW"
                title = "🟡 GPU状态待确认"
                summary = "诊断文件已导出。"
                try:
                    with open(save_path, "r", encoding="utf-8") as f:
                        report = json.load(f)
                    level, title, summary = self._build_gpu_health_summary(report)
                except Exception as parse_e:
                    self.log(f"⚠ 诊断判读失败（不影响导出）: {parse_e}", "WARNING")

                if level == "GREEN":
                    self.log("🟢 GPU诊断结果：环境正常", "SUCCESS")
                elif level == "RED":
                    self.log("🔴 GPU诊断结果：不可用", "ERROR")
                else:
                    self.log("🟡 GPU诊断结果：可用但存在兼容告警/待确认", "WARNING")

                quick_advice = self._build_gpu_quick_advice(level, title, summary, save_path)
                try:
                    QApplication.clipboard().setText(quick_advice)
                    self.log("📋 已自动复制排障建议到剪贴板", "INFO")
                except Exception as cp_e:
                    self.log(f"⚠ 复制排障建议失败: {cp_e}", "WARNING")

                save_dir = os.path.dirname(save_path)
                save_name = os.path.basename(save_path)
                self._create_message_box(
                    "导出成功",
                    f"GPU诊断文件已生成：\n目录：{save_dir}\n文件：{save_name}\n\n{title}\n{summary}\n\n已自动复制排障建议到剪贴板。\n可直接发送给用户或开发者。",
                    QMessageBox.Information
                ).exec_()
            else:
                self.log(f"❌ GPU诊断导出失败：{msg}", "ERROR")
                self._create_message_box("导出失败", f"导出GPU诊断失败：\n{msg}", QMessageBox.Warning).exec_()
        except Exception as e:
            self.log(f"❌ 导出GPU诊断异常: {e}", "ERROR")
            self._create_message_box("导出失败", f"导出GPU诊断异常：\n{e}", QMessageBox.Warning).exec_()

    def show_disk_analysis_window(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('磁盘空间分析')
        dialog.resize(640, 420)
        dialog.setStyleSheet('''
            QDialog { background-color: #1a2332; }
            QLabel { color: #e9f2ff; font-size: 10pt; }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2b63c8, stop:1 #1f4e8f);
                color: white; border: none; border-radius: 6px; padding: 8px 16px; font-size: 10pt;
            }
            QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3570d9, stop:1 #2560a0); }
            QProgressBar { background-color: #2d3748; border-radius: 4px; height: 20px; }
            QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #38a169, stop:1 #48bb78); border-radius: 4px; }
        ''')
        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        header_label = QLabel('📊 磁盘空间分析')
        header_label.setStyleSheet('font-size: 14pt; font-weight: bold; color: #60a5fa;')
        layout.addWidget(header_label)

        drives = []
        try:
            import psutil
            for part in psutil.disk_partitions(all=False):
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    total = usage.total
                    used = usage.used
                    free = usage.free
                    percent = usage.percent
                    drives.append({
                        'device': part.device,
                        'mountpoint': part.mountpoint,
                        'total': total,
                        'used': used,
                        'free': free,
                        'percent': percent
                    })
                except:
                    continue
        except Exception as e:
            QMessageBox.warning(dialog, '错误', f'获取磁盘信息失败: {e}')
            return

        for d in drives:
            frame = QFrame()
            frame.setStyleSheet('QFrame { background-color: #1e293b; border-radius: 8px; padding: 12px; }')
            f_layout = QVBoxLayout(frame)

            name_label = QLabel(f"📁 {d['mountpoint']} ({d['device']})")
            name_label.setStyleSheet('font-weight: bold; font-size: 11pt;')
            f_layout.addWidget(name_label)

            def format_size(bytes):
                if bytes < 1024:
                    return f'{bytes} B'
                elif bytes < 1024*1024:
                    return f'{bytes/1024:.2f} KB'
                elif bytes < 1024*1024*1024:
                    return f'{bytes/(1024*1024):.2f} MB'
                else:
                    return f'{bytes/(1024*1024*1024):.2f} GB'

            info_label = QLabel(f"总容量: {format_size(d['total'])} | 已用: {format_size(d['used'])} | 可用: {format_size(d['free'])}")
            info_label.setStyleSheet('font-size: 9pt; color: #94a3b8;')
            f_layout.addWidget(info_label)

            progress = QProgressBar()
            progress.setValue(int(d['percent']))
            if d['percent'] > 90:
                progress.setStyleSheet('QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #dc2626, stop:1 #ef4444); }')
            elif d['percent'] > 70:
                progress.setStyleSheet('QProgressBar::chunk { background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #d97706, stop:1 #f59e0b); }')
            f_layout.addWidget(progress)

            percent_label = QLabel(f'使用率: {d["percent"]:.1f}%')
            percent_label.setAlignment(Qt.AlignRight)
            percent_label.setStyleSheet('font-size: 9pt;')
            f_layout.addWidget(percent_label)

            layout.addWidget(frame)

        btn_close = QPushButton('关闭')
        btn_close.clicked.connect(dialog.accept)
        layout.addWidget(btn_close)

        dialog.exec_()

    def show_process_manager_window(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('进程管理')
        dialog.resize(720, 500)
        dialog.setStyleSheet('''
            QDialog { background-color: #1a2332; }
            QLabel { color: #e9f2ff; font-size: 10pt; }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2b63c8, stop:1 #1f4e8f);
                color: white; border: none; border-radius: 6px; padding: 8px 16px; font-size: 10pt;
            }
            QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3570d9, stop:1 #2560a0); }
            QLineEdit { background-color: #2d3748; color: #e9f2ff; border: 1px solid #4a5568; border-radius: 6px; padding: 6px; }
        ''')
        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        header_label = QLabel('⚙️ 进程管理')
        header_label.setStyleSheet('font-size: 14pt; font-weight: bold; color: #60a5fa;')
        layout.addWidget(header_label)

        search_row = QHBoxLayout()
        search_row.addWidget(QLabel('搜索：'))
        search_edit = QLineEdit()
        search_edit.setPlaceholderText('输入进程名搜索')
        search_row.addWidget(search_edit, 1)
        btn_refresh = QPushButton('刷新')
        search_row.addWidget(btn_refresh)
        layout.addLayout(search_row)

        table = QTableWidget()
        table.setColumnCount(6)
        table.setHorizontalHeaderLabels(['PID', '进程名', 'CPU%', '内存', '状态', '用户名'])
        table.setStyleSheet('''
            QTableWidget { background-color: #1e293b; color: #e5e7eb; border: 1px solid #334155; border-radius: 8px; font-size: 9pt; }
            QHeaderView::section { background-color: #2d3748; color: #e9f2ff; border: 1px solid #4a5568; padding: 6px; }
        ''')
        layout.addWidget(table, 1)

        btn_row = QHBoxLayout()
        btn_end = QPushButton('结束进程')
        btn_end.setStyleSheet('QPushButton { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #c53030, stop:1 #9b2c2c); }')
        btn_row.addStretch()
        btn_row.addWidget(btn_end)
        btn_row.addWidget(QPushButton('关闭'))
        layout.addLayout(btn_row)

        def load_processes(filter_text=''):
            table.setRowCount(0)
            try:
                import psutil
                processes = []
                for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_info', 'status', 'username']):
                    try:
                        info = proc.info
                        if filter_text and filter_text.lower() not in info['name'].lower():
                            continue
                        mem = info['memory_info'].rss / (1024 * 1024) if info['memory_info'] else 0
                        processes.append((info['pid'], info['name'], info['cpu_percent'], mem, info['status'], info['username'] or ''))
                    except:
                        continue
                for i, (pid, name, cpu, mem, status, user) in enumerate(processes):
                    table.insertRow(i)
                    table.setItem(i, 0, QTableWidgetItem(str(pid)))
                    table.setItem(i, 1, QTableWidgetItem(name))
                    table.setItem(i, 2, QTableWidgetItem(f'{cpu:.1f}'))
                    table.setItem(i, 3, QTableWidgetItem(f'{mem:.2f} MB'))
                    table.setItem(i, 4, QTableWidgetItem(status))
                    table.setItem(i, 5, QTableWidgetItem(user))
            except Exception as e:
                QMessageBox.warning(dialog, '错误', f'获取进程列表失败: {e}')

        load_processes()

        search_edit.textChanged.connect(load_processes)
        btn_refresh.clicked.connect(lambda: load_processes(search_edit.text()))

        def end_process():
            selected = table.selectedItems()
            if not selected:
                QMessageBox.warning(dialog, '提示', '请选择要结束的进程')
                return
            row = selected[0].row()
            pid = int(table.item(row, 0).text())
            name = table.item(row, 1).text()
            if QMessageBox.question(dialog, '确认', f'确定要结束进程 {name} (PID: {pid})？') == QMessageBox.Yes:
                try:
                    import psutil
                    proc = psutil.Process(pid)
                    proc.terminate()
                    load_processes(search_edit.text())
                    QMessageBox.information(dialog, '提示', '进程已结束')
                except Exception as e:
                    QMessageBox.warning(dialog, '错误', f'结束进程失败: {e}')

        btn_end.clicked.connect(end_process)
        layout.itemAt(layout.count()-1).itemAt(1).widget().clicked.connect(dialog.accept)

        dialog.exec_()

    def show_system_info_window(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('系统信息查看')
        dialog.resize(720, 240)
        dialog.setStyleSheet('''
            QDialog { background-color: #1a2332; }
            QLabel { color: #e9f2ff; font-size: 10pt; }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2b63c8, stop:1 #1f4e8f);
                color: white; border: none; border-radius: 6px; padding: 8px 16px; font-size: 10pt;
            }
            QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3570d9, stop:1 #2560a0); }
            .info-card { background-color: #1e293b; border-radius: 8px; padding: 10px; }
            .info-label { color: #94a3b8; font-size: 9pt; min-width: 80px; }
            .info-value { color: #60a5fa; font-size: 10pt; font-weight: bold; }
        ''')
        layout = QVBoxLayout(dialog)
        layout.setSpacing(10)
        layout.setContentsMargins(16, 12, 16, 12)

        header_label = QLabel('📋 系统信息')
        header_label.setStyleSheet('font-size: 12pt; font-weight: bold; color: #60a5fa;')
        layout.addWidget(header_label)

        import platform, psutil

        grid = QGridLayout()
        grid.setSpacing(10)

        grid.addWidget(QLabel('🖥️ 系统'), 0, 0)
        grid.addWidget(QLabel(platform.system()), 0, 1)
        grid.addWidget(QLabel('📊 版本'), 0, 2)
        grid.addWidget(QLabel(platform.version()), 0, 3)
        grid.addWidget(QLabel('🔧 架构'), 0, 4)
        grid.addWidget(QLabel(platform.machine()), 0, 5)

        grid.addWidget(QLabel('⚙️ CPU核心'), 1, 0)
        grid.addWidget(QLabel(f'{psutil.cpu_count(logical=False)}物理/{psutil.cpu_count(logical=True)}逻辑'), 1, 1)
        grid.addWidget(QLabel('📈 CPU频率'), 1, 2)
        grid.addWidget(QLabel(f'{psutil.cpu_freq().current:.0f} MHz'), 1, 3)
        grid.addWidget(QLabel('🔥 CPU使用率'), 1, 4)
        grid.addWidget(QLabel(f'{psutil.cpu_percent()}%'), 1, 5)

        grid.addWidget(QLabel('💾 总内存'), 2, 0)
        grid.addWidget(QLabel(f'{psutil.virtual_memory().total/(1024**3):.1f} GB'), 2, 1)
        grid.addWidget(QLabel('📉 已用'), 2, 2)
        grid.addWidget(QLabel(f'{psutil.virtual_memory().used/(1024**3):.1f} GB'), 2, 3)
        grid.addWidget(QLabel('✅ 可用'), 2, 4)
        grid.addWidget(QLabel(f'{psutil.virtual_memory().available/(1024**3):.1f} GB'), 2, 5)

        grid.addWidget(QLabel('🌐 主机名'), 3, 0)
        grid.addWidget(QLabel(platform.node()), 3, 1)
        grid.addWidget(QLabel('📡 IPv4'), 3, 2)
        ipv4 = ', '.join([addr.address for addr in psutil.net_if_addrs().get('以太网', []) + psutil.net_if_addrs().get('WLAN', []) if addr.family == 2])
        grid.addWidget(QLabel(ipv4[:40] + '...' if len(ipv4) > 40 else ipv4), 3, 3)
        grid.addWidget(QLabel('⏰ 开机'), 3, 4)
        grid.addWidget(QLabel(time.strftime('%m-%d %H:%M', time.localtime(psutil.boot_time()))), 3, 5)

        layout.addLayout(grid)

        btn_close = QPushButton('关闭')
        btn_close.clicked.connect(dialog.accept)
        layout.addWidget(btn_close)

        dialog.exec_()

    def show_base64_tool_window(self):
        import base64
        dialog = QDialog(self)
        dialog.setWindowTitle('Base64编解码')
        dialog.resize(560, 400)
        dialog.setStyleSheet('''
            QDialog { background-color: #1a2332; }
            QLabel { color: #e9f2ff; font-size: 10pt; }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2b63c8, stop:1 #1f4e8f);
                color: white; border: none; border-radius: 6px; padding: 8px 16px; font-size: 10pt;
            }
            QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3570d9, stop:1 #2560a0); }
            QCheckBox { color: #e9f2ff; }
        ''')
        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        layout.addWidget(QLabel('输入：'))
        input_edit = QTextEdit()
        input_edit.setStyleSheet('QTextEdit { background-color: #1e293b; color: #e5e7eb; border: 1px solid #334155; border-radius: 8px; padding: 8px; font-family: Consolas, monospace; font-size: 10pt; }')
        layout.addWidget(input_edit, 1)

        url_safe_cb = QCheckBox('URL安全模式 (Base64URL)')
        layout.addWidget(url_safe_cb)

        btn_row = QHBoxLayout()
        btn_encode = QPushButton('编码 →')
        btn_decode = QPushButton('← 解码')
        btn_clear = QPushButton('清空')
        btn_copy = QPushButton('复制结果')
        btn_row.addWidget(btn_encode)
        btn_row.addWidget(btn_decode)
        btn_row.addWidget(btn_clear)
        btn_row.addWidget(btn_copy)
        layout.addLayout(btn_row)

        layout.addWidget(QLabel('输出：'))
        output_edit = QTextEdit()
        output_edit.setReadOnly(True)
        output_edit.setStyleSheet('QTextEdit { background-color: #1e293b; color: #e5e7eb; border: 1px solid #334155; border-radius: 8px; padding: 8px; font-family: Consolas, monospace; font-size: 10pt; }')
        layout.addWidget(output_edit, 1)

        def do_encode():
            text = input_edit.toPlainText()
            if not text:
                output_edit.setText('')
                return
            try:
                data = text.encode('utf-8')
                if url_safe_cb.isChecked():
                    result = base64.urlsafe_b64encode(data).decode('ascii')
                else:
                    result = base64.b64encode(data).decode('ascii')
                output_edit.setText(result)
            except Exception as e:
                output_edit.setText(f'编码失败：{e}')

        def do_decode():
            text = input_edit.toPlainText().strip()
            if not text:
                output_edit.setText('')
                return
            try:
                if url_safe_cb.isChecked():
                    data = base64.urlsafe_b64decode(text)
                else:
                    data = base64.b64decode(text)
                try:
                    decoded = data.decode('utf-8')
                    if all(c.isprintable() or c in '\n\r\t' for c in decoded):
                        output_edit.setText(decoded)
                    else:
                        output_edit.setText(f'[二进制数据 - {len(data)} 字节]\n十六进制：{data.hex()}')
                except UnicodeDecodeError:
                    output_edit.setText(f'[二进制数据 - {len(data)} 字节]\n十六进制：{data.hex()}')
            except Exception as e:
                output_edit.setText(f'解码失败：{e}')

        btn_encode.clicked.connect(do_encode)
        btn_decode.clicked.connect(do_decode)
        btn_clear.clicked.connect(lambda: (input_edit.setText(''), output_edit.setText('')))
        btn_copy.clicked.connect(lambda: QApplication.clipboard().setText(output_edit.toPlainText()))
        dialog.exec_()

    def show_aes_tool_window(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('AES加解密')
        dialog.resize(560, 460)
        dialog.setStyleSheet('''
            QDialog { background-color: #1a2332; }
            QLabel { color: #e9f2ff; font-size: 10pt; }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2b63c8, stop:1 #1f4e8f);
                color: white; border: none; border-radius: 6px; padding: 8px 16px; font-size: 10pt;
            }
            QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3570d9, stop:1 #2560a0); }
            QLineEdit, QComboBox { background-color: #2d3748; color: #e9f2ff; border: 1px solid #4a5568; border-radius: 6px; padding: 6px; font-size: 10pt; }
        ''')
        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        layout.addWidget(QLabel('AES密钥（16/24/32字符对应128/192/256位）：'))
        key_edit = QLineEdit()
        key_edit.setPlaceholderText('输入密钥或点击生成随机密钥')
        layout.addWidget(key_edit)

        btn_gen_key = QPushButton('生成随机密钥')
        layout.addWidget(btn_gen_key)

        layout.addWidget(QLabel('IV向量（16字节，留空则自动生成）：'))
        iv_edit = QLineEdit()
        iv_edit.setPlaceholderText('手动输入IV或留空自动生成')
        iv_edit.setStyleSheet('font-family: Consolas, monospace;')
        layout.addWidget(iv_edit)

        iv_display = QLabel('')
        iv_display.setStyleSheet('font-family: Consolas, monospace; color: #60a5fa; font-size: 9pt;')
        layout.addWidget(iv_display)

        layout.addWidget(QLabel('输入文本：'))
        input_edit = QTextEdit()
        input_edit.setStyleSheet('QTextEdit { background-color: #1e293b; color: #e5e7eb; border: 1px solid #334155; border-radius: 8px; padding: 8px; font-family: Consolas, monospace; font-size: 10pt; }')
        layout.addWidget(input_edit, 1)

        btn_row = QHBoxLayout()
        btn_encrypt = QPushButton('加密')
        btn_decrypt = QPushButton('解密')
        btn_row.addWidget(btn_encrypt)
        btn_row.addWidget(btn_decrypt)
        layout.addLayout(btn_row)

        layout.addWidget(QLabel('输出：'))
        output_edit = QTextEdit()
        output_edit.setReadOnly(True)
        output_edit.setStyleSheet('QTextEdit { background-color: #1e293b; color: #e5e7eb; border: 1px solid #334155; border-radius: 8px; padding: 8px; font-family: Consolas, monospace; font-size: 10pt; }')
        layout.addWidget(output_edit, 1)

        def gen_key():
            import secrets
            key_edit.setText(secrets.token_hex(16))

        def pad(data):
            block_size = 16
            pad_len = block_size - len(data) % block_size
            return data + bytes([pad_len] * pad_len)

        def unpad(data):
            return data[:-data[-1]]

        def aes_encrypt(key, plaintext):
            from Crypto.Cipher import AES
            import base64
            key = key.encode('utf-8')[:32].ljust(32, b'\0')
            iv_hex = iv_edit.text().strip()
            if iv_hex:
                try:
                    iv = bytes.fromhex(iv_hex)
                    if len(iv) != 16:
                        return '错误：IV必须是16字节（32个十六进制字符）'
                except ValueError:
                    return '错误：IV必须是十六进制格式'
            else:
                iv = os.urandom(16)
                iv_edit.setText(iv.hex())
            iv_display.setText(f'当前IV: {iv.hex()}')
            cipher = AES.new(key, AES.MODE_CBC, iv)
            encrypted = cipher.encrypt(pad(plaintext.encode('utf-8')))
            return base64.b64encode(encrypted).decode('ascii')

        def aes_decrypt(key, ciphertext):
            from Crypto.Cipher import AES
            import base64
            key = key.encode('utf-8')[:32].ljust(32, b'\0')
            iv_hex = iv_edit.text().strip()
            if not iv_hex:
                return '错误：请输入或生成IV向量'
            try:
                iv = bytes.fromhex(iv_hex)
                if len(iv) != 16:
                    return '错误：IV必须是16字节（32个十六进制字符）'
            except ValueError:
                return '错误：IV必须是十六进制格式'
            try:
                encrypted = base64.b64decode(ciphertext)
                cipher = AES.new(key, AES.MODE_CBC, iv)
                decrypted = cipher.decrypt(encrypted)
                return unpad(decrypted).decode('utf-8')
            except binascii.Error:
                return '错误：无效的Base64编码'
            except ValueError as e:
                return f'错误：{e}'
            except Exception as e:
                return f'解密失败：{e}'

        btn_gen_key.clicked.connect(gen_key)
        btn_encrypt.clicked.connect(lambda: output_edit.setText(aes_encrypt(key_edit.text(), input_edit.toPlainText()) if key_edit.text() else '请输入密钥'))
        btn_decrypt.clicked.connect(lambda: output_edit.setText(aes_decrypt(key_edit.text(), input_edit.toPlainText()) if key_edit.text() else '请输入密钥'))
        dialog.exec_()

    def show_hash_tool_window(self):
        import hashlib
        dialog = QDialog(self)
        dialog.setWindowTitle('哈希生成器')
        dialog.resize(640, 520)
        dialog.setStyleSheet('''
            QDialog { background-color: #1a2332; }
            QLabel { color: #e9f2ff; font-size: 10pt; }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #2b63c8, stop:1 #1f4e8f);
                color: white; border: none; border-radius: 6px; padding: 8px 16px; font-size: 10pt;
            }
            QPushButton:hover { background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #3570d9, stop:1 #2560a0); }
            QCheckBox { color: #e9f2ff; }
        ''')
        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        layout.addWidget(QLabel('输入文本：'))
        input_edit = QTextEdit()
        input_edit.setStyleSheet('QTextEdit { background-color: #1e293b; color: #e5e7eb; border: 1px solid #334155; border-radius: 8px; padding: 8px; font-family: Consolas, monospace; font-size: 10pt; }')
        layout.addWidget(input_edit, 1)

        file_cb = QCheckBox('从文件计算（选择文件代替文本输入）')
        layout.addWidget(file_cb)

        btn_row = QHBoxLayout()
        btn_compute = QPushButton('计算哈希')
        btn_clear = QPushButton('清空')
        btn_copy = QPushButton('复制全部')
        btn_row.addWidget(btn_compute)
        btn_row.addWidget(btn_clear)
        btn_row.addWidget(btn_copy)
        layout.addLayout(btn_row)

        layout.addWidget(QLabel('哈希结果：'))
        result_widget = QWidget()
        result_widget.setStyleSheet('background-color: #1e293b; border-radius: 8px;')
        result_layout = QVBoxLayout(result_widget)
        result_layout.setSpacing(6)

        hash_algos = [
            ('MD5', hashlib.md5),
            ('SHA-1', hashlib.sha1),
            ('SHA-224', hashlib.sha224),
            ('SHA-256', hashlib.sha256),
            ('SHA-384', hashlib.sha384),
            ('SHA-512', hashlib.sha512),
            ('SHA3-256', hashlib.sha3_256),
            ('SHA3-512', hashlib.sha3_512),
            ('BLAKE2b', hashlib.blake2b)
        ]

        hash_labels = {}
        for name, func in hash_algos:
            row = QHBoxLayout()
            label = QLabel(f'{name}:')
            label.setFixedWidth(100)
            value = QLabel('--')
            value.setStyleSheet('color: #60a5fa; font-family: Consolas, monospace;')
            row.addWidget(label)
            row.addWidget(value)
            row.addStretch()
            result_layout.addLayout(row)
            hash_labels[name] = value

        layout.addWidget(result_widget, 1)

        def compute_hashes():
            if file_cb.isChecked():
                path, _ = QFileDialog.getOpenFileName(dialog, '选择文件')
                if not path:
                    return
                for name, func in hash_algos:
                    h = func()
                    with open(path, 'rb') as f:
                        while True:
                            chunk = f.read(8192)
                            if not chunk:
                                break
                            h.update(chunk)
                    hash_labels[name].setText(h.hexdigest())
            else:
                text = input_edit.toPlainText().encode('utf-8')
                for name, func in hash_algos:
                    hash_labels[name].setText(func(text).hexdigest())

        def do_clear():
            input_edit.setText('')
            for label in hash_labels.values():
                label.setText('--')

        def do_copy_all():
            lines = []
            for name in hash_algos:
                val = hash_labels[name[0]].text()
                if val and val != '--':
                    lines.append(f'{name[0]}: {val}')
            if lines:
                QApplication.clipboard().setText('\n'.join(lines))
                QMessageBox.information(dialog, '提示', '已复制全部哈希值')

        btn_compute.clicked.connect(compute_hashes)
        btn_clear.clicked.connect(do_clear)
        btn_copy.clicked.connect(do_copy_all)
        dialog.exec_()


if __name__ == "__main__":
    try:
        from utils.security_check import check_security, get_security_checker
        is_safe, check_results = check_security()
        if not is_safe:
            print(f"安全检测失败: {check_results}")
            import os
            os._exit(1)
        get_security_checker()
    except Exception as e:
        print(f"安全检查初始化失败: {e}")
    
    def exception_hook(exctype, value, traceback_obj):
        try:
            error_msg = f"未捕获的异常: {exctype.__name__}: {value}"
            pass
        except:
            pass
        sys.__excepthook__(exctype, value, traceback_obj)
    
    sys.excepthook = exception_hook

    try:
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    except Exception:
        pass
    
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    
    window = SuperCrackerApp()
    
    window.setAttribute(Qt.WA_QuitOnClose, True)

    window.show()
    
    original_close_event = getattr(window, 'closeEvent', None)
    
    def main_window_close_event(event):
        
        
        try:
            if hasattr(window, 'gpu_status_timer') and window.gpu_status_timer:
                window.gpu_status_timer.stop()
                window.gpu_status_timer.timeout.disconnect()
                window.gpu_status_timer = None
        except:
            pass
        
        try:
            if hasattr(window, 'auto_save_timer') and window.auto_save_timer:
                window.auto_save_timer.stop()
                window.auto_save_timer.timeout.disconnect()
        except:
            pass
        
        try:
            if hasattr(window, '_resize_timer') and window._resize_timer:
                window._resize_timer.stop()
                window._resize_timer.timeout.disconnect()
        except:
            pass
        
        try:
            if hasattr(window, 'stop_event'):
                window.stop_event.set()
            if hasattr(window, 'pause_event'):
                window.pause_event.set()
            if hasattr(window, 'is_running'):
                window.is_running = False
            if hasattr(window, 'is_paused'):
                window.is_paused = False
        except:
            pass
        
        try:
            if hasattr(window, 'gpu_accelerator') and window.gpu_accelerator:
                window.gpu_accelerator.stop_monitoring()
        except:
            pass
        
        if hasattr(window, 'crack_window_manager'):
            for crack_win in list(window.crack_window_manager.active_windows):
                try:
                    crack_win.is_closing = True
                    crack_win.close()
                except:
                    pass
        
        import threading
        import time
        all_threads = threading.enumerate()
        main_thread = threading.main_thread()
        for thread in all_threads:
            if thread != main_thread and thread.is_alive():
                try:
                    if hasattr(thread, 'daemon') and not thread.daemon:
                        thread.join(timeout=0.5)
                except:
                    pass
        
        try:
            app.processEvents()
        except:
            pass
        
        try:
            app.quit()
        except:
            pass
        
        if original_close_event:
            original_close_event(event)
        else:
            event.accept()
    
    window.closeEvent = main_window_close_event
    
    sys.exit(app.exec_())
   