import sys
from PyQt5.QtWidgets import (QDialog, QWidget, QVBoxLayout, QHBoxLayout, QLabel, 
                             QPushButton, QProgressBar, QTextEdit, QPlainTextEdit, QMessageBox, QMainWindow, QSystemTrayIcon, QApplication, QScrollArea, QFrame, QShortcut)
from PyQt5.QtCore import Qt, QTimer, QThread, pyqtSignal, QObject, QMetaObject, Q_ARG
from PyQt5.QtGui import QFont, QTextCharFormat, QColor, QClipboard, QKeySequence
import threading
import time
import os
import zipfile
from typing import Optional, Callable
import queue

from utils.preview_manager import PreviewManager

class LogUpdater(QObject):
    
    def __init__(self, log_widget):
        super().__init__()
        self.log_widget = log_widget
        self.log_lines = []
        self.max_lines = 500
        self.lock = threading.Lock()
        self.pending_update = False
        
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self._do_update)
        self.update_timer.start(200)
    
    def _do_update(self):
        try:
            new_lines = []
            with self.lock:
                if self.log_lines:
                    new_lines = self.log_lines[:]
                    self.log_lines.clear()
                    self.pending_update = False
            if new_lines:
                current_text = self.log_widget.toPlainText()
                if current_text:
                    updated_text = current_text + '\n' + '\n'.join(new_lines)
                else:
                    updated_text = '\n'.join(new_lines)
                lines = updated_text.split('\n')
                if len(lines) > self.max_lines:
                    updated_text = '\n'.join(lines[-self.max_lines:])
                self.log_widget.setPlainText(updated_text)
                scrollbar = self.log_widget.verticalScrollBar()
                if scrollbar:
                    scrollbar.setValue(scrollbar.maximum())
        except:
            pass
    
    def add_log(self, message):
        try:
            with self.lock:
                self.log_lines.append(message.rstrip())
                self.pending_update = True
        except:
            pass

class CrackWindow(QDialog):
    
    def __init__(self, parent=None, file_path: str = None, crack_mode: str = "brute", auto_start: bool = True, **kwargs):
        if parent is None:
            from PyQt5.QtWidgets import QApplication
            app = QApplication.instance()
            if app:
                for widget in app.topLevelWidgets():
                    if isinstance(widget, QMainWindow) and widget.isVisible():
                        parent = widget
                        break
        super().__init__(parent)
        self.setModal(False)
        self.setAttribute(Qt.WA_QuitOnClose, False)
        self.parent = parent
        self.file_path = file_path
        self.crack_mode = crack_mode
        self.kwargs = kwargs
        self.auto_start = auto_start
        self.is_running = False
        self.is_paused = False
        self._ui_updates_suspended = False
        self.found_password = None
        self.crack_time_taken = 0
        self.crack_attempts = 0
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.message_queue = queue.Queue()
        self.is_closing = False
        self.log_buffer = []
        self.log_buffer_lock = threading.Lock()
        self.start_time = None
        self.total_attempts = 0
        self.last_update_time = time.time()
        self.last_attempts = 0
        self._last_progress_percent = -1
        self._last_progress_status = ""
        self._last_progress_emit_ts = 0.0
        self._last_stats_emit_ts = 0.0
        self._smoothed_speed = 0.0
        self.preview_manager = PreviewManager()
        self.setup_green_theme()
        self.create_widgets()
        self.setWindowTitle("🔓 密码破解进行中...")
        self.setGeometry(200, 200, 760, 820)
        self.setMinimumSize(680, 520)
        QTimer.singleShot(0, self._auto_adapt_to_screen)
        try:
            if os.path.exists("icon.ico"):
                from PyQt5.QtGui import QIcon
                self.setWindowIcon(QIcon("icon.ico"))
        except:
            pass
        self.center_window()
        self._setup_window_shortcuts()
        self.message_timer = QTimer(self)
        self.message_timer.timeout.connect(self.process_messages)
        self.message_timer.start(50)
        if self.auto_start and self.file_path:
            self.log_message("破解窗口已创建，正在立即启动破解...", "INFO")
            QTimer.singleShot(0, self.start_crack)

    def setup_green_theme(self):
        self.green_colors = {
            'bg_dark': '#0a0a0a',
            'bg_medium': '#1a1a1a',
            'bg_light': '#2a2a2a',
            'text_green': '#00ff00',
            'text_light_green': '#00cc00',
            'text_bright_green': '#00ff88',
            'accent_green': '#00ff44',
            'border_green': '#00aa00'
        }
        self.setStyleSheet(f"""
            QDialog {{ background-color: {self.green_colors['bg_dark']}; }}
            QLabel {{ background-color: {self.green_colors['bg_dark']}; color: {self.green_colors['text_green']}; }}
            QPushButton {{ background-color: {self.green_colors['bg_medium']}; color: {self.green_colors['text_green']}; border: 1px solid {self.green_colors['border_green']}; padding: 5px 15px; font-weight: bold; }}
            QPushButton:hover {{ background-color: {self.green_colors['bg_light']}; }}
            QPushButton:disabled {{ color: #555; }}
            QTextEdit {{ background-color: {self.green_colors['bg_medium']}; color: {self.green_colors['text_green']}; border: 1px solid {self.green_colors['border_green']}; }}
            QProgressBar {{ border: 1px solid {self.green_colors['border_green']}; background-color: {self.green_colors['bg_medium']}; text-align: center; }}
            QProgressBar::chunk {{ background-color: {self.green_colors['accent_green']}; }}
            QGroupBox {{ color: {self.green_colors['text_green']}; border: 1px solid {self.green_colors['border_green']}; margin-top: 10px; font-weight: bold; }}
            QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 5px; }}
        """)

    def create_widgets(self):
        outer_layout = QVBoxLayout()
        outer_layout.setContentsMargins(6, 6, 6, 6)
        outer_layout.setSpacing(4)
        self.setLayout(outer_layout)
        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll_area.setStyleSheet(f"""
            QScrollArea {{
                background-color: {self.green_colors['bg_dark']};
                border: none;
            }}
            QScrollBar:vertical {{
                background: {self.green_colors['bg_medium']};
                width: 10px;
                border-radius: 5px;
            }}
            QScrollBar::handle:vertical {{
                background: {self.green_colors['border_green']};
                border-radius: 5px;
                min-height: 28px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {self.green_colors['accent_green']};
            }}
        """)
        outer_layout.addWidget(scroll_area)
        content_widget = QWidget()
        content_widget.setStyleSheet(f"background-color: {self.green_colors['bg_dark']};")
        scroll_area.setWidget(content_widget)
        main_layout = QVBoxLayout(content_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(3)
        title_label = QLabel("🔓 密码破解引擎启动中...")
        title_label.setFont(QFont('Consolas', 14, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet(f"color: {self.green_colors['text_bright_green']};")
        main_layout.addWidget(title_label)
        self.title_label = title_label
        if self.file_path:
            file_name = os.path.basename(self.file_path)
            file_info = QLabel(f"文件: {file_name}\n路径: {self.file_path}")
            file_info.setFont(QFont('Consolas', 9))
            file_info.setStyleSheet(f"color: {self.green_colors['text_light_green']};")
            file_info.setAlignment(Qt.AlignLeft)
            main_layout.addWidget(file_info)
        mode_text = self.get_mode_description()
        mode_info = QLabel(f"⚙️ 破解模式: {mode_text}")
        mode_info.setFont(QFont('Consolas', 9))
        mode_info.setStyleSheet(f"color: {self.green_colors['text_light_green']};")
        mode_info.setAlignment(Qt.AlignLeft)
        main_layout.addWidget(mode_info)

        self.hacker_frames = [
            "[破解引擎] (•_•)⌨  正在计算密码...",
            "[破解引擎] (•_•)⟋⌨ 正在计算密码...",
            "[破解引擎] (•_•)⟍⌨ 正在计算密码...",
        ]
        self.hacker_success_frame = "[破解引擎] (•‿•) ✅ 恢复密码成功"
        self.hacker_anim_index = 0
        self.hacker_anim_timer = QTimer(self)
        self.hacker_anim_timer.timeout.connect(self._tick_hacker_animation)

        self.hacker_scene_label = QLabel(self.hacker_frames[0])
        self.hacker_scene_label.setFont(QFont('Consolas', 10, QFont.Bold))
        self.hacker_scene_label.setAlignment(Qt.AlignCenter)
        self.hacker_scene_label.setStyleSheet(
            f"color: {self.green_colors['text_bright_green']};"
            f"background-color: {self.green_colors['bg_medium']};"
            f"border: 1px solid {self.green_colors['border_green']};"
            "border-radius: 8px; padding: 6px;"
        )
        main_layout.addWidget(self.hacker_scene_label)

        progress_layout = QVBoxLayout()
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(2)
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setFixedHeight(16)
        progress_layout.addWidget(self.progress_bar)
        self.progress_text = QLabel("准备开始破解...")
        self.progress_text.setFont(QFont('Consolas', 9, QFont.Bold))
        self.progress_text.setAlignment(Qt.AlignCenter)
        self.progress_text.setStyleSheet(f"color: {self.green_colors['text_bright_green']};")
        progress_layout.addWidget(self.progress_text)
        stats_layout = QHBoxLayout()
        self.attempts_label = QLabel("尝试次数: 0")
        self.attempts_label.setFont(QFont('Consolas', 9))
        self.attempts_label.setStyleSheet(f"color: {self.green_colors['text_light_green']};")
        stats_layout.addWidget(self.attempts_label)
        self.speed_label = QLabel("破解速度: 0 pwd/s")
        self.speed_label.setFont(QFont('Consolas', 9))
        self.speed_label.setStyleSheet(f"color: {self.green_colors['text_light_green']};")
        stats_layout.addWidget(self.speed_label)
        self.time_label = QLabel("运行时间: 00:00:00")
        self.time_label.setFont(QFont('Consolas', 9))
        self.time_label.setStyleSheet(f"color: {self.green_colors['text_light_green']};")
        stats_layout.addWidget(self.time_label)
        stats_layout.addStretch()
        progress_layout.addLayout(stats_layout)
        main_layout.addLayout(progress_layout)
        ecg_label = QLabel(" 实时状态监控 - 心电图波形")
        ecg_label.setFont(QFont('Consolas', 10, QFont.Bold))
        ecg_label.setStyleSheet(f"color: {self.green_colors['text_green']};")
        main_layout.addWidget(ecg_label)
        from utils.ecg_waveform import ECGWaveformWidget
        self.ecg_widget = ECGWaveformWidget(self)
        self.ecg_widget.setMinimumHeight(140)
        self.ecg_widget.setStyleSheet(f"QWidget {{ background-color: {self.green_colors['bg_dark']}; border: 1px solid {self.green_colors['border_green']}; }}")
        main_layout.addWidget(self.ecg_widget)
        ecg_btn_layout = QHBoxLayout()
        ecg_btn_layout.setContentsMargins(0, 0, 0, 0)
        ecg_btn_layout.setSpacing(4)
        ecg_btn_layout.addStretch()
        export_png_btn = QPushButton("📷 导出PNG")
        export_png_btn.setFixedHeight(24)
        export_png_btn.clicked.connect(lambda: self.ecg_widget.export_to_png())
        ecg_btn_layout.addWidget(export_png_btn)
        export_csv_btn = QPushButton("📊 导出CSV")
        export_csv_btn.setFixedHeight(24)
        export_csv_btn.clicked.connect(lambda: self.ecg_widget.export_to_csv())
        ecg_btn_layout.addWidget(export_csv_btn)
        main_layout.addLayout(ecg_btn_layout)
        perf_label = QLabel(" 实时性能监控")
        perf_label.setFont(QFont('Consolas', 10, QFont.Bold))
        perf_label.setStyleSheet(f"color: {self.green_colors['text_green']};")
        main_layout.addWidget(perf_label)
        from utils.performance_monitor import PerformanceMonitorWidget
        gpu_accelerator = None
        if hasattr(self, 'kwargs') and 'gpu_accelerator' in self.kwargs:
            gpu_accelerator = self.kwargs['gpu_accelerator']
        self.perf_monitor = PerformanceMonitorWidget(self, gpu_accelerator)
        self.perf_monitor.setMinimumHeight(100)
        main_layout.addWidget(self.perf_monitor)
        control_layout = QHBoxLayout()
        self.start_btn = QPushButton("🚀 开始破解")
        self.start_btn.clicked.connect(self.start_crack)
        control_layout.addWidget(self.start_btn)
        self.pause_btn = QPushButton("⏸️ 暂停")
        self.pause_btn.clicked.connect(self.toggle_pause)
        self.pause_btn.setEnabled(False)
        control_layout.addWidget(self.pause_btn)
        self.stop_btn = QPushButton("⏹️ 停止")
        self.stop_btn.clicked.connect(self.stop_crack)
        self.stop_btn.setEnabled(False)
        control_layout.addWidget(self.stop_btn)
        self.preview_btn = QPushButton("🔍 预览详情")
        self.preview_btn.clicked.connect(self.show_preview_window)
        if self.crack_mode not in ['brute', 'ai']:
            self.preview_btn.setVisible(False)
        control_layout.addWidget(self.preview_btn)
        main_layout.addLayout(control_layout)
        log_label = QLabel("📝 破解日志")
        log_label.setFont(QFont('Consolas', 9, QFont.Bold))
        log_label.setStyleSheet(f"color: {self.green_colors['text_green']};")
        main_layout.addWidget(log_label)
        self.log_text = QPlainTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont('Consolas', 10))
        self.log_text.setLineWrapMode(QPlainTextEdit.NoWrap)
        self.log_text.setStyleSheet(f"""
            QPlainTextEdit {{
                background-color: {self.green_colors['bg_medium']};
                color: {self.green_colors['text_green']};
                border: 1px solid {self.green_colors['border_green']};
                border-radius: 8px;
                padding: 8px;
                selection-background-color: {self.green_colors['accent_green']};
                selection-color: #000000;
            }}
        """)
        main_layout.addWidget(self.log_text)
        self.log_updater = LogUpdater(self.log_text)
        self.log_updater.setParent(self)
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(6)
        bottom_layout.addStretch()
        self.fullscreen_btn = QPushButton("🖥️ 全屏/F11")
        self.fullscreen_btn.clicked.connect(self.toggle_fullscreen)
        bottom_layout.addWidget(self.fullscreen_btn)
        self.close_btn = QPushButton("❌ 关闭窗口")
        self.close_btn.clicked.connect(self.close_window)
        bottom_layout.addWidget(self.close_btn)
        main_layout.addLayout(bottom_layout)
        self.scroll_area = scroll_area
        QTimer.singleShot(0, self._refresh_scrollbar_policy)

    def _show_success_dialog(self, password: str, time_taken: float, attempts: int):
        dialog = QDialog(self)
        dialog.setWindowTitle("🎉 破解成功")
        dialog.resize(640, 520)
        dialog.setModal(True)
        dialog.setStyleSheet(f"""
            QDialog {{
                background-color: #08111d;
            }}
            QLabel#titleLabel {{
                color: #8fd3ff;
                font-size: 20px;
                font-weight: 800;
            }}
            QLabel#subLabel {{
                color: #9fb9d6;
                font-size: 11px;
            }}
            QFrame#card {{
                background: #0d1726;
                border: 1px solid #1f4e8f;
                border-radius: 16px;
            }}
            QLabel#fieldLabel {{
                color: #9fb9d6;
                font-size: 11px;
                font-weight: 700;
            }}
            QLabel#valueLabel {{
                color: #e6f2ff;
                font-size: 12px;
                font-family: 'Consolas';
            }}
            QLabel#passwordLabel {{
                color: #8bffb8;
                font-size: 16px;
                font-weight: 800;
                font-family: 'Consolas';
                letter-spacing: 0.5px;
            }}
            QTextEdit#summaryBox {{
                background-color: #0b1627;
                color: #d7e6ff;
                border: 1px solid #1f4e8f;
                border-radius: 10px;
                padding: 10px;
                font-family: 'Microsoft YaHei';
                font-size: 10pt;
            }}
            QPushButton {{
                background-color: #173152;
                color: #d7e6ff;
                border: 1px solid #2f6fd6;
                border-radius: 10px;
                padding: 9px 16px;
                font-weight: 700;
            }}
            QPushButton:hover {{
                background-color: #21456f;
                border-color: #4b8bff;
            }}
            QPushButton#primaryBtn {{
                background-color: #1f4e8f;
                color: white;
                border-color: #2f6fd6;
            }}
            QPushButton#primaryBtn:hover {{
                background-color: #2f6fd6;
            }}
        """)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)

        title = QLabel("破解成功")
        title.setObjectName("titleLabel")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        sub = QLabel("已找到可用密码，下面是完整结果信息")
        sub.setObjectName("subLabel")
        sub.setAlignment(Qt.AlignCenter)
        layout.addWidget(sub)

        card = QFrame()
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)
        card_layout.setSpacing(10)

        summary = QTextEdit()
        summary.setObjectName("summaryBox")
        summary.setReadOnly(True)
        summary.setFixedHeight(88)
        summary.setPlainText(
            f"破解已成功完成。\n"
            f"建议您立即复制并妥善保存密码，同时可根据下方详细信息回顾本次破解过程。"
        )
        card_layout.addWidget(summary)

        def add_field(name: str, value: str):
            field_row = QHBoxLayout()
            field_row.setSpacing(10)
            name_lb = QLabel(name)
            name_lb.setObjectName("fieldLabel")
            name_lb.setFixedWidth(90)
            value_lb = QLabel(value)
            value_lb.setObjectName("valueLabel")
            value_lb.setTextInteractionFlags(Qt.TextSelectableByMouse)
            value_lb.setWordWrap(True)
            field_row.addWidget(name_lb)
            field_row.addWidget(value_lb, stretch=1)
            card_layout.addLayout(field_row)

        add_field("密码", password)
        add_field("文件名", os.path.basename(self.file_path) if self.file_path else "未知")
        add_field("文件路径", self.file_path or "未知")
        add_field("文件类型", os.path.splitext(self.file_path)[1].upper().lstrip('.') if self.file_path else "未知")
        add_field("破解模式", self.get_mode_description())
        add_field("开始时间", time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(self.start_time or time.time())))
        add_field("完成时间", time.strftime('%Y-%m-%d %H:%M:%S'))
        add_field("耗时", f"{time_taken:.1f} 秒")
        add_field("尝试次数", f"{attempts:,}")
        add_field("平均速度", f"{(attempts / time_taken if time_taken > 0 else 0.0):.1f} pwd/s")

        layout.addWidget(card)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)
        btn_row.addStretch()

        copy_btn = QPushButton("复制密码")
        copy_btn.setObjectName("primaryBtn")

        def on_copy_password():
            clipboard = QApplication.clipboard()
            password_text = str(password).strip()
            clipboard.setText(password_text)
            if clipboard.text().strip() == password_text:
                QMessageBox.information(dialog, "复制成功", "密码已成功复制到剪贴板。")
            else:
                QMessageBox.warning(dialog, "复制失败", "密码复制失败，请手动复制。")

        copy_btn.clicked.connect(on_copy_password)
        btn_row.addWidget(copy_btn)

        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(dialog.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)
        dialog.exec_()

    def get_mode_description(self):
        mode_descriptions = {
            'brute': '暴力破解模式',
            'dict': '字典破解模式',
            'ai': 'AI智能破解',
            'hybrid': '混合破解模式',
            'gpu': 'GPU加速破解',
            'distributed': '分布式破解'
        }
        return mode_descriptions.get(self.crack_mode, '未知破解模式')

    def center_window(self):
        frame_geometry = self.frameGeometry()
        screen = self.screen().availableGeometry().center()
        frame_geometry.moveCenter(screen)
        self.move(frame_geometry.topLeft())

    def _setup_window_shortcuts(self):
        try:
            self.fullscreen_shortcut = QShortcut(QKeySequence("F11"), self)
            self.fullscreen_shortcut.activated.connect(self.toggle_fullscreen)
            self.exit_fullscreen_shortcut = QShortcut(QKeySequence("Esc"), self)
            self.exit_fullscreen_shortcut.activated.connect(self.exit_fullscreen)
        except Exception:
            pass

    def toggle_fullscreen(self):
        try:
            if self.windowState() & Qt.WindowFullScreen:
                self.showNormal()
                self._auto_adapt_to_screen()
            else:
                self.showFullScreen()
        except Exception:
            pass

    def exit_fullscreen(self):
        try:
            if self.windowState() & Qt.WindowFullScreen:
                self.showNormal()
                self._auto_adapt_to_screen()
        except Exception:
            pass

    def resizeEvent(self, event):
        super().resizeEvent(event)
        try:
            QTimer.singleShot(0, self._refresh_scrollbar_policy)
        except Exception:
            pass

    def _auto_adapt_to_screen(self):
        try:
            screen = self.screen()
            if screen is None:
                return
            available = screen.availableGeometry()
            frame = self.frameGeometry()
            max_width = max(600, available.width() - 24)
            max_height = max(480, available.height() - 24)

            needs_resize = frame.width() > max_width or frame.height() > max_height
            if needs_resize:
                self.resize(min(frame.width(), max_width), min(frame.height(), max_height))

            x = max(available.left(), min(self.x(), available.right() - self.width()))
            y = max(available.top(), min(self.y(), available.bottom() - self.height()))
            self.move(x, y)

            QTimer.singleShot(0, self._refresh_scrollbar_policy)
        except Exception:
            pass

    def _refresh_scrollbar_policy(self):
        try:
            if not hasattr(self, 'scroll_area') or not self.scroll_area:
                return
            content = self.scroll_area.widget()
            if content is None:
                return
            viewport = self.scroll_area.viewport().size()
            hint = content.sizeHint()
            needs_v_scroll = hint.height() > max(0, viewport.height() - 8)
            needs_h_scroll = hint.width() > max(0, viewport.width() - 8)

            self.scroll_area.setVerticalScrollBarPolicy(
                Qt.ScrollBarAsNeeded if needs_v_scroll else Qt.ScrollBarAlwaysOff
            )
            self.scroll_area.setHorizontalScrollBarPolicy(
                Qt.ScrollBarAsNeeded if needs_h_scroll else Qt.ScrollBarAlwaysOff
            )
        except Exception:
            pass

    def _tick_hacker_animation(self):
        try:
            if not getattr(self, 'is_running', False):
                return
            if getattr(self, 'is_paused', False):
                if hasattr(self, 'hacker_scene_label') and self.hacker_scene_label:
                    self.hacker_scene_label.setText("[破解引擎] (•_•) 暂停中...")
                return
            if hasattr(self, 'hacker_scene_label') and self.hacker_scene_label:
                self.hacker_anim_index = (self.hacker_anim_index + 1) % len(self.hacker_frames)
                self.hacker_scene_label.setText(self.hacker_frames[self.hacker_anim_index])
        except Exception:
            pass

    def _set_hacker_success(self):
        try:
            if hasattr(self, 'hacker_anim_timer') and self.hacker_anim_timer and self.hacker_anim_timer.isActive():
                self.hacker_anim_timer.stop()
            if hasattr(self, 'hacker_scene_label') and self.hacker_scene_label:
                self.hacker_scene_label.setText(self.hacker_success_frame)
                self.hacker_scene_label.setStyleSheet(
                    "color: #8bffb8; background-color: #102016; border: 1px solid #36a55f; border-radius: 8px; padding: 6px;"
                )
        except Exception:
            pass

    def log_message(self, message: str, level: str = "INFO"):
        if self.is_closing:
            return
        timestamp = time.strftime("%H:%M:%S")
        level_colors = {
            "INFO": self.green_colors['text_green'],
            "SUCCESS": self.green_colors['text_bright_green'],
            "WARNING": "#ffff00",
            "ERROR": "#ff0000"
        }
        color = level_colors.get(level, self.green_colors['text_green'])
        formatted_message = f"[{timestamp}] {level}: {message}\n"
        if not self.is_closing:
            try:
                self.message_queue.put(("log", formatted_message, color), block=False)
            except:
                pass

    def update_progress(self, current: int, total: int, status: str = None):
        current_time = time.time()
        percentage = int((current / total) * 100) if total > 0 else 0

        if percentage != getattr(self, '_last_progress_percent', -1):
            self.message_queue.put(("progress_value", percentage))
            self._last_progress_percent = percentage

        if status:
            status_interval = 0.08 if status.startswith("尝试密码:") else 0.12
            if (status != getattr(self, '_last_progress_status', "") or
                (current_time - getattr(self, '_last_progress_emit_ts', 0.0)) >= status_interval):
                self.message_queue.put(("progress", status))
                self._last_progress_status = status
                self._last_progress_emit_ts = current_time

        self.total_attempts = current
        if self.start_time:
            elapsed_time = current_time - self.start_time
            dt = max(1e-6, (current_time - self.last_update_time))
            inst_speed = max(0.0, (current - self.last_attempts) / dt)
            prev_speed = getattr(self, '_smoothed_speed', 0.0)
            alpha = 0.25
            smoothed_speed = inst_speed if prev_speed <= 0 else (alpha * inst_speed + (1 - alpha) * prev_speed)
            self._smoothed_speed = smoothed_speed

            if (current_time - getattr(self, '_last_stats_emit_ts', 0.0)) >= 0.2:
                self.message_queue.put(("stats", {'attempts': current, 'speed': smoothed_speed, 'elapsed': elapsed_time}))
                self._last_stats_emit_ts = current_time

        self.last_update_time = current_time
        self.last_attempts = current

        if self.parent and hasattr(self.parent, 'progress_data'):
            if self.parent.progress_data is None:
                self.parent.progress_data = {
                    'file_path': self.file_path,
                    'mode': self.crack_mode,
                    'progress': percentage,
                    'current_position': current,
                    'total_combinations': total,
                    'timestamp': time.strftime('%Y-%m-%d %H:%M:%S'),
                    'started_at': time.strftime('%Y-%m-%d %H:%M:%S')
                }
            else:
                self.parent.progress_data['progress'] = percentage
                self.parent.progress_data['current_position'] = current
                self.parent.progress_data['total_combinations'] = total
                self.parent.progress_data['last_updated'] = time.strftime('%Y-%m-%d %H:%M:%S')

    def process_messages(self):
        if self.is_closing:
            return
        if getattr(self, '_ui_updates_suspended', False):
            return
        try:
            processed_count = 0
            max_messages_per_tick = 120
            while processed_count < max_messages_per_tick:
                try:
                    msg_type, *args = self.message_queue.get_nowait()
                    processed_count += 1
                    if self.is_closing:
                        break
                    if msg_type == "log":
                        message, color = args
                        plain_message = message.rstrip()
                        if self.is_closing:
                            break
                        try:
                            if hasattr(self, 'log_updater') and self.log_updater:
                                self.log_updater.add_log(plain_message)
                        except:
                            pass
                    elif msg_type == "progress_value":
                        if not self.is_closing:
                            value = args[0]
                            self.progress_bar.setValue(value)
                    elif msg_type == "progress":
                        if not self.is_closing:
                            status = args[0]
                            self.progress_text.setText(status)
                    elif msg_type == "stats":
                        if not self.is_closing:
                            stats = args[0]
                            attempts = stats['attempts']
                            speed = stats['speed']
                            self.attempts_label.setText(f"尝试次数: {attempts:,}")
                            self.speed_label.setText(f"破解速度: {speed:.1f} pwd/s")
                            elapsed = stats['elapsed']
                            hours = int(elapsed // 3600)
                            minutes = int((elapsed % 3600) // 60)
                            seconds = int(elapsed % 60)
                            self.time_label.setText(f"运行时间: {hours:02d}:{minutes:02d}:{seconds:02d}")
                            if hasattr(self, 'ecg_widget') and self.ecg_widget:
                                gpu_temp = None
                                gpu_usage = None
                                memory = None
                                if hasattr(self, 'kwargs') and 'gpu_accelerator' in self.kwargs:
                                    gpu_acc = self.kwargs['gpu_accelerator']
                                    if gpu_acc and hasattr(gpu_acc, 'current_temperature'):
                                        gpu_temp = gpu_acc.current_temperature
                                        gpu_usage = gpu_acc.current_usage
                                if hasattr(self, 'perf_monitor') and self.perf_monitor:
                                    perf_data = self.perf_monitor.get_performance_data()
                                    memory = perf_data.get('memory_usage')
                                self.ecg_widget.add_data_point(speed, attempts, gpu_temp, gpu_usage, memory)
                    elif msg_type == "result":
                        if not self.is_closing:
                            password = args[0]
                            time_taken = args[1] if len(args) > 1 else 0
                            attempts = args[2] if len(args) > 2 else 0
                            self.show_result(password, time_taken, attempts)
                    elif msg_type == "callback":
                        password = args[0]
                        time_taken = args[1] if len(args) > 1 else 0
                        attempts = args[2] if len(args) > 2 else 0
                        if hasattr(self, 'result_callback') and self.result_callback:
                            self.result_callback(password, time_taken, attempts)
                except queue.Empty:
                    break
        except Exception as e:
            print(f"消息处理错误: {e}")

    def show_result(self, password: str, time_taken: float = 0, attempts: int = 0):
        self.found_password = password
        self.crack_time_taken = time_taken
        self.crack_attempts = attempts
        self._set_hacker_success()
        self.log_message(f"密码破解成功: {password}", "SUCCESS")
        if self.parent and hasattr(self.parent, 'show_notification'):
            file_name = os.path.basename(self.file_path) if self.file_path else "文件"
            self.parent.show_notification(
                "🎉 破解成功！",
                f"文件: {file_name}\n密码: {password}\n耗时: {time_taken:.1f}秒 | 尝试: {attempts:,}次",
                QSystemTrayIcon.Information,
                8000
            )
        self._show_success_dialog(password, time_taken, attempts)
        if hasattr(self, 'result_callback') and self.result_callback:
            self.message_queue.put(("callback", password, time_taken, attempts))

    def start_crack(self):
        if not self.file_path or not os.path.exists(self.file_path):
            QMessageBox.critical(self, "错误", "请选择有效的文件")
            return
        self.is_running = True
        self.start_time = time.time()
        self.stop_event.clear()
        self.pause_event.clear()
        self.start_btn.setEnabled(False)
        self.pause_btn.setEnabled(True)
        self.stop_btn.setEnabled(True)
        self.found_password = None
        self.crack_time_taken = 0
        self.crack_attempts = 0
        if hasattr(self, 'ecg_widget') and self.ecg_widget:
            self.ecg_widget.clear_data()
        self.setWindowTitle("🔓 密码破解进行中...")
        if hasattr(self, 'title_label') and self.title_label:
            self.title_label.setText("🔓 密码破解引擎启动中...")
        try:
            if hasattr(self, 'progress_text') and self.progress_text:
                self.progress_text.setText("已启动（后台初始化中）…")
            self.message_queue.put(("progress", "已启动（后台初始化中）…"), block=False)
        except Exception:
            pass
        try:
            if hasattr(self, 'hacker_scene_label') and self.hacker_scene_label:
                self.hacker_scene_label.setText(self.hacker_frames[0])
                self.hacker_scene_label.setStyleSheet(
                    f"color: {self.green_colors['text_bright_green']};"
                    f"background-color: {self.green_colors['bg_medium']};"
                    f"border: 1px solid {self.green_colors['border_green']};"
                    "border-radius: 8px; padding: 6px;"
                )
            if hasattr(self, 'hacker_anim_timer') and self.hacker_anim_timer:
                self.hacker_anim_index = 0
                if not self.hacker_anim_timer.isActive():
                    self.hacker_anim_timer.start(280)
        except Exception:
            pass

        self.log_message("开始密码破解...", "INFO")
        self.log_message(f"文件: {os.path.basename(self.file_path)}", "INFO")
        self.log_message(f"模式: {self.crack_mode}", "INFO")
        if self.auto_start:
            self.log_message("自动启动模式已启用", "SUCCESS")
        self.crack_thread = threading.Thread(target=self.run_crack, daemon=True)
        self.crack_thread.start()

    def run_crack(self):
        try:
            try:
                self.message_queue.put(("progress", "正在初始化破解环境…"), block=False)
            except Exception:
                pass
            file_ext = self.kwargs.get('file_ext', '')
            if not file_ext and self.file_path:
                file_ext = os.path.splitext(self.file_path)[1].lower()
            else:
                file_ext = file_ext.lower() if file_ext else ''
            mode = self.crack_mode
            self.log_message(f"开始破解文件: {os.path.basename(self.file_path)}", "INFO")
            self.log_message(f"文件类型: {file_ext}", "INFO")
            self.log_message(f"破解模式: {mode}", "INFO")
            self.preview_manager.start_crack()
            params = {
                'min_length': self.kwargs.get('min_length', 1),
                'max_length': self.kwargs.get('max_length', 11),
                'charset': self.kwargs.get('charset', 'all'),
                'wordlist': self.kwargs.get('dict_file', ''),
                'log_callback': self.log_message,
                'progress_callback': self.update_progress,
                'stop_event': self.stop_event,
                'pause_event': self.pause_event,
                'progress_data': self.kwargs.get('progress_data'),
                'volume_mode': self.kwargs.get('volume_mode', False),
                'volume_files': self.kwargs.get('volume_files', []),
                'volume_entry_file': self.kwargs.get('volume_entry_file'),
                'preview_callback': self.preview_manager.record_attempt
            }
            if mode == "gpu" and 'gpu_accelerator' in self.kwargs:
                params['gpu_accelerator'] = self.kwargs.get('gpu_accelerator')
            if params.get('progress_data'):
                current_pos = params['progress_data'].get('current_position', 0)
                total = params['progress_data'].get('total_combinations', 0)
                if current_pos > 0:
                    self.log_message(f"[继续破解] 检测到保存的进度，将从位置 {current_pos}/{total} 继续破解", "INFO")
            password = None
            result = None
            if mode == 'gpu' and file_ext in ['.zip', '.rar', '.7z']:
                result = self._run_hashcat_then_verify(file_ext=file_ext, params=params)
                password = result.get('password') if result and result.get('success') else None
            elif mode == 'hybrid' and file_ext in ['.zip', '.rar', '.7z']:
                result = self._run_hybrid_then_brute(file_ext=file_ext, params=params)
                password = result.get('password') if result and result.get('success') else None
            else:
                if file_ext == '.zip':
                    from cracker.zip_cracker import crack as zip_crack
                    result = zip_crack(self.file_path, mode, **params)
                    password = result.get('password') if result.get('success') else None
                elif file_ext == '.rar':
                    from cracker.rar_cracker import crack as rar_crack
                    result = rar_crack(self.file_path, mode, **params)
                    password = result.get('password') if result.get('success') else None
                elif file_ext == '.7z':
                    from cracker.sevenz_cracker import crack as sevenz_crack
                    result = sevenz_crack(self.file_path, mode, **params)
                    password = result.get('password') if result.get('success') else None
                elif file_ext in ['.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx']:
                    from cracker.office_cracker import crack as office_crack
                    result = office_crack(self.file_path, mode, **params)
                    password = result.get('password') if result.get('success') else None
                elif file_ext == '.pdf':
                    from cracker.pdf_cracker import crack as pdf_crack
                    result = pdf_crack(self.file_path, mode, **params)
                    password = result.get('password') if result.get('success') else None
                else:
                    self.log_message(f"不支持的文件类型: {file_ext}", "ERROR")
                    return
            if password:
                time_taken = time.time() - self.start_time if self.start_time else 0
                attempts = getattr(self, 'total_attempts', 0)
                self.message_queue.put(("result", password, time_taken, attempts))
            else:
                time_taken = time.time() - self.start_time if self.start_time else 0
                attempts = getattr(self, 'total_attempts', 0)
                try:
                    if hasattr(self, 'attempts_label'):
                        self.attempts_label.setText(f"尝试次数: {attempts:,}")
                    if hasattr(self, 'time_label'):
                        hours, rem = divmod(time_taken, 3600)
                        minutes, seconds = divmod(rem, 60)
                        self.time_label.setText(f"运行时间: {int(hours):02d}:{int(minutes):02d}:{int(seconds):02d}")
                    if hasattr(self, 'speed_label'):
                        avg_speed = attempts / time_taken if time_taken > 0 else 0.0
                        self.speed_label.setText(f"平均速度: {avg_speed:.1f} pwd/s")
                    if hasattr(self, 'progress_text'):
                        self.progress_text.setText("❌ 未找到密码")
                except Exception:
                    pass
                self.log_message("未找到密码，破解失败", "WARNING")
                if self.parent and hasattr(self.parent, 'show_notification'):
                    file_name = os.path.basename(self.file_path) if self.file_path else "文件"
                    self.parent.show_notification(
                        "❌ 破解失败",
                        f"文件: {file_name}\n未能成功破解密码",
                        QSystemTrayIcon.Warning,
                        5000
                    )
        except Exception as e:
            self.log_message(f"破解过程出错: {e}", "ERROR")
            import traceback
            self.log_message(f"详细错误: {traceback.format_exc()}", "ERROR")
        finally:
            self.is_running = False
            self.start_btn.setEnabled(True)
            self.pause_btn.setEnabled(False)
            self.stop_btn.setEnabled(False)
            try:
                if hasattr(self, 'parent_app') and self.parent_app:
                    if hasattr(self.parent_app, 'reset_ui_after_crack'):
                        self.parent_app.reset_ui_after_crack()
            except Exception as e:
                print(f"通知主窗口重置状态失败: {e}")

    def _verify_candidate_password(self, file_ext: str, candidate_password: str) -> bool:
        try:
            if file_ext == '.7z':
                import py7zr
                import tempfile
                import shutil
                temp_dir = None
                try:
                    with py7zr.SevenZipFile(self.kwargs.get('volume_entry_file') or self.file_path, mode='r', password=candidate_password) as archive:
                        names = archive.getnames()
                        targets = [n for n in names if not n.endswith('/')]
                        if not targets:
                            return False
                        temp_dir = tempfile.mkdtemp(prefix='verify_7z_')
                        archive.extract(path=temp_dir, targets=[targets[0]])
                        return True
                except Exception:
                    return False
                finally:
                    if temp_dir and os.path.isdir(temp_dir):
                        shutil.rmtree(temp_dir, ignore_errors=True)
            if file_ext == '.rar':
                from cracker.rar_cracker import verify_rar_password
                return bool(verify_rar_password(self.file_path, candidate_password))
            if file_ext == '.zip':
                try:
                    with zipfile.ZipFile(self.file_path, 'r') as zf:
                        infos = [i for i in zf.infolist() if not i.is_dir()]
                        if not infos:
                            return False
                        with zf.open(infos[0], pwd=candidate_password.encode('utf-8')) as fp:
                            fp.read(1)
                        return True
                except Exception:
                    return False
        except Exception:
            return False
        return False

    def _run_hashcat_then_verify(self, file_ext: str, params: dict):
        try:
            from cracker.hashcat_engine import _engine
        except Exception as e:
            self.log_message(f"Hashcat引擎加载失败，回退原GPU流程: {e}", "WARNING")
            return self._fallback_gpu(file_ext, params)
        if not _engine.is_available():
            self.log_message("未检测到Hashcat，回退原GPU流程", "WARNING")
            return self._fallback_gpu(file_ext, params)
        crack_mode = 'dict' if params.get('wordlist') else 'brute'
        self.log_message("[方案A] 启动Hashcat候选密码搜索...", "INFO")
        hc_target = self.kwargs.get('volume_entry_file') if file_ext == '.7z' and self.kwargs.get('volume_entry_file') else self.file_path
        result = _engine.crack(
            file_path=hc_target,
            mode=crack_mode,
            wordlist=params.get('wordlist'),
            min_length=int(params.get('min_length', 1)),
            max_length=int(params.get('max_length', 8)),
            charset=params.get('charset', 'all'),
            log_callback=lambda msg: self.log_message(f"[Hashcat] {msg}", "INFO"),
            progress_callback=self.update_progress,
            stop_event=self.stop_event,
            pause_event=self.pause_event,
            file_ext_override=file_ext,
        )
        if not result or not result.get('success'):
            self.log_message("[方案A] Hashcat未命中密码，回退原GPU流程继续尝试", "WARNING")
            return self._fallback_gpu(file_ext, params)
        candidate = result.get('password', '')
        self.log_message(f"[方案A] Hashcat候选密码: {candidate}，开始严格终验...", "INFO")
        if self._verify_candidate_password(file_ext, candidate):
            self.log_message("[方案A] 终验通过，密码确认正确", "SUCCESS")
            return {'success': True, 'password': candidate}
        self.log_message("[方案A] 终验失败，候选密码无效，回退原GPU流程", "WARNING")
        return self._fallback_gpu(file_ext, params)

    def _run_hybrid_then_brute(self, file_ext: str, params: dict):
        self.log_message("[混合模式] 阶段1/2：开始字典破解...", "INFO")
        stage1_params = dict(params)
        stage1_mode = 'dict'
        if file_ext == '.zip':
            from cracker.zip_cracker import crack as zip_crack
            stage1_result = zip_crack(self.file_path, stage1_mode, **stage1_params)
        elif file_ext == '.rar':
            from cracker.rar_cracker import crack as rar_crack
            stage1_result = rar_crack(self.file_path, stage1_mode, **stage1_params)
        elif file_ext == '.7z':
            from cracker.sevenz_cracker import crack as sevenz_crack
            stage1_result = sevenz_crack(self.file_path, stage1_mode, **stage1_params)
        else:
            return {'success': False, 'message': '不支持的混合模式文件类型'}
        if stage1_result and stage1_result.get('success'):
            self.log_message("[混合模式] 字典阶段命中密码", "SUCCESS")
            return stage1_result
        self.log_message("[混合模式] 字典阶段未命中，自动进入阶段2/2：暴力破解...", "WARNING")
        stage2_params = dict(params)
        stage2_mode = 'brute'
        if file_ext == '.zip':
            from cracker.zip_cracker import crack as zip_crack
            return zip_crack(self.file_path, stage2_mode, **stage2_params)
        if file_ext == '.rar':
            from cracker.rar_cracker import crack as rar_crack
            return rar_crack(self.file_path, stage2_mode, **stage2_params)
        if file_ext == '.7z':
            from cracker.sevenz_cracker import crack as sevenz_crack
            return sevenz_crack(self.file_path, stage2_mode, **stage2_params)
        return {'success': False, 'message': '不支持的混合模式文件类型'}

    def _fallback_gpu(self, file_ext: str, params: dict):
        mode = 'gpu'
        if file_ext == '.zip':
            from cracker.zip_cracker import crack as zip_crack
            return zip_crack(self.file_path, mode, **params)
        if file_ext == '.rar':
            from cracker.rar_cracker import crack as rar_crack
            return rar_crack(self.file_path, mode, **params)
        if file_ext == '.7z':
            from cracker.sevenz_cracker import crack as sevenz_crack
            return sevenz_crack(self.file_path, mode, **params)
        return {'success': False, 'message': '不支持的回退文件类型'}

    def set_result_callback(self, callback):
        self.result_callback = callback
    def notify_result(self, password):
        pass
    def toggle_pause(self):
        if self.is_paused:
            self.pause_event.clear(); self.is_paused = False; self._ui_updates_suspended = False
            try:
                if hasattr(self, 'log_updater') and self.log_updater and hasattr(self.log_updater, 'update_timer'):
                    if not self.log_updater.update_timer.isActive():
                        self.log_updater.update_timer.start(300)
            except Exception:
                pass
            self.pause_btn.setText("⏸️ 暂停")
            try:
                if hasattr(self, 'progress_text') and self.progress_text:
                    self.progress_text.setText("已恢复运行…")
            except Exception:
                pass
            self.log_message("破解已恢复", "INFO")
        else:
            self.pause_event.set(); self.is_paused = True; self._ui_updates_suspended = True
            try:
                if hasattr(self, 'log_updater') and self.log_updater and hasattr(self.log_updater, 'update_timer'):
                    self.log_updater.update_timer.stop()
            except Exception:
                pass
            self.pause_btn.setText("▶️ 继续")
            try:
                if hasattr(self, 'progress_text') and self.progress_text:
                    self.progress_text.setText("已暂停（已停止界面输出）")
            except Exception:
                pass
            try:
                self._ui_updates_suspended = False
                self.log_message("破解已暂停（界面输出已停止）", "WARNING")
            finally:
                self._ui_updates_suspended = True
    def stop_crack(self):
        self.stop_event.set(); self.is_running = False; self.is_paused = False; self._ui_updates_suspended = True
        try:
            if hasattr(self, 'log_updater') and self.log_updater and hasattr(self.log_updater, 'update_timer'):
                self.log_updater.update_timer.stop()
        except Exception:
            pass
        try:
            while True:
                self.message_queue.get_nowait()
        except Exception:
            pass
        try:
            if hasattr(self, 'ecg_widget') and self.ecg_widget:
                self.ecg_widget.clear_data()
            if hasattr(self, 'progress_text') and self.progress_text:
                self.progress_text.setText("正在停止…（已停止界面输出）")
        except Exception:
            pass
        try:
            self.start_btn.setEnabled(True); self.pause_btn.setEnabled(False); self.stop_btn.setEnabled(False)
            self.setWindowTitle("⏹️ 密码破解已停止")
            if hasattr(self, 'title_label'):
                self.title_label.setText("⏹️ 密码破解已停止")
        except:
            pass
        try:
            if hasattr(self, 'parent_app') and self.parent_app:
                if hasattr(self.parent_app, 'reset_ui_after_crack'):
                    self.parent_app.reset_ui_after_crack()
        except Exception as e:
            print(f"通知主窗口重置状态失败: {e}")
        self.log_message("破解已停止", "WARNING")
    def copy_password(self):
        if not self.found_password:
            self.log_message("没有可复制的密码", "WARNING"); return
        try:
            from PyQt5.QtWidgets import QApplication
            from PyQt5.QtGui import QClipboard
            app = QApplication.instance()
            if not app:
                self.log_message("无法获取应用实例，复制失败", "ERROR"); return
            clipboard = app.clipboard()
            password_text = str(self.found_password).strip()
            if not password_text:
                self.log_message("密码为空，无法复制", "WARNING"); return
            clipboard.setText(password_text, QClipboard.Clipboard)
            copied_text = clipboard.text(QClipboard.Clipboard)
            if copied_text == password_text:
                self.log_message(f"密码已成功复制到剪贴板: {password_text}", "SUCCESS")
                msg_box = QMessageBox(self)
                msg_box.setWindowTitle("复制成功")
                msg_box.setText(f"密码已复制到剪贴板:\n{password_text}")
                msg_box.setIcon(QMessageBox.Information)
                msg_box.setStandardButtons(QMessageBox.Ok)
                msg_box.setModal(False)
                msg_box.setAttribute(Qt.WA_DeleteOnClose, True)
                msg_box.show(); QTimer.singleShot(3000, msg_box.close)
            else:
                self.log_message(f"复制验证失败，剪贴板内容不匹配", "ERROR")
                QMessageBox.warning(self, "复制失败", f"密码复制到剪贴板失败，请手动复制:\n{password_text}")
        except Exception as e:
            error_msg = f"复制密码失败: {str(e)}"
            self.log_message(error_msg, "ERROR")
            QMessageBox.critical(self, "复制错误", f"{error_msg}\n\n请手动复制密码: {self.found_password}")
    def analyze_password(self):
        if not self.found_password:
            return
        analysis = self.analyze_password_strength(self.found_password)
        from PyQt5.QtWidgets import QTextEdit as AnalysisTextEdit
        analysis_dialog = QDialog(self)
        analysis_dialog.setWindowTitle("🔍 密码强度分析")
        analysis_dialog.setFixedSize(500, 400)
        analysis_dialog.setStyleSheet(f"background-color: {self.green_colors['bg_dark']}; color: {self.green_colors['text_green']};")
        layout = QVBoxLayout(); analysis_dialog.setLayout(layout)
        analysis_text = AnalysisTextEdit(); analysis_text.setReadOnly(True); analysis_text.setFont(QFont('Consolas', 10))
        analysis_text.setStyleSheet(f"background-color: {self.green_colors['bg_medium']}; color: {self.green_colors['text_green']}; border: 1px solid {self.green_colors['border_green']};")
        analysis_text.append(f"密码: {self.found_password}\n"); analysis_text.append(f"长度: {len(self.found_password)} 字符\n"); analysis_text.append(f"强度等级: {analysis['strength_level']}\n"); analysis_text.append(f"强度分数: {analysis['strength_score']}/100\n"); analysis_text.append("\n详细分析:\n")
        for item in analysis['details']:
            analysis_text.append(f"• {item}\n")
        analysis_text.append(f"\n建议:\n{analysis['suggestion']}")
        layout.addWidget(analysis_text)
        close_btn = QPushButton("关闭"); close_btn.clicked.connect(analysis_dialog.accept); layout.addWidget(close_btn)
        analysis_dialog.exec_()
    def analyze_password_strength(self, password: str) -> dict:
        score = 0; details = []
        if len(password) >= 8:
            score += 20; details.append("密码长度≥8位 (+20分)")
        elif len(password) >= 6:
            score += 10; details.append("密码长度≥6位 (+10分)")
        else:
            details.append("密码长度过短 (-10分)"); score -= 10
        has_lower = any(c.islower() for c in password); has_upper = any(c.isupper() for c in password); has_digit = any(c.isdigit() for c in password); has_special = any(not c.isalnum() for c in password)
        if has_lower: score += 10; details.append("包含小写字母 (+10分)")
        if has_upper: score += 10; details.append("包含大写字母 (+10分)")
        if has_digit: score += 10; details.append("包含数字 (+10分)")
        if has_special: score += 15; details.append("包含特殊字符 (+15分)")
        unique_chars = len(set(password))
        if unique_chars >= len(password) * 0.8:
            score += 15; details.append("字符多样性高 (+15分)")
        elif unique_chars >= len(password) * 0.6:
            score += 10; details.append("字符多样性中等 (+10分)")
        else:
            details.append("字符重复较多 (-5分)"); score -= 5
        common_passwords = ['123456', 'password', '123456789', 'qwerty', 'admin']
        if password.lower() in common_passwords:
            score -= 30; details.append("使用常见密码 (-30分)")
        consecutive_count = 0
        for i in range(len(password) - 1):
            if ord(password[i+1]) - ord(password[i]) == 1:
                consecutive_count += 1
        if consecutive_count >= 3:
            score -= 10; details.append("包含连续字符 (-10分)")
        if score >= 80:
            strength_level = "非常强"; suggestion = "密码强度很高，建议继续使用。"
        elif score >= 60:
            strength_level = "强"; suggestion = "密码强度良好，可以考虑增加特殊字符。"
        elif score >= 40:
            strength_level = "中等"; suggestion = "密码强度一般，建议增加长度和字符类型。"
        elif score >= 20:
            strength_level = "弱"; suggestion = "密码强度较弱，建议重新设置更复杂的密码。"
        else:
            strength_level = "非常弱"; suggestion = "密码强度很低，强烈建议更换密码。"
        return {'strength_score': max(0, min(100, score)), 'strength_level': strength_level, 'details': details, 'suggestion': suggestion}
    def close_window(self):
        if self.is_running:
            reply = QMessageBox.question(self, "确认", "破解正在进行中，确定要关闭窗口吗？", QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.stop_crack(); QTimer.singleShot(300, lambda: self.close() if not self.is_closing else None)
            else:
                return
        else:
            self.close()
    def closeEvent(self, event):
        self.is_closing = True
        if hasattr(self, 'message_timer') and self.message_timer:
            try:
                self.message_timer.stop()
                try:
                    self.message_timer.timeout.disconnect()
                except:
                    pass
                self.message_timer = None
            except:
                pass
        if self.is_running:
            try:
                self.stop_event.set(); self.is_running = False; self.is_paused = False
            except:
                pass
        try:
            if hasattr(self, 'parent_app') and self.parent_app:
                if hasattr(self.parent_app, 'reset_ui_after_crack'):
                    self.parent_app.reset_ui_after_crack()
        except Exception as e:
            print(f"通知主窗口重置状态失败: {e}")
        try:
            while not self.message_queue.empty():
                try:
                    self.message_queue.get_nowait()
                except:
                    break
        except:
            pass
        try:
            with self.log_buffer_lock:
                self.log_buffer.clear()
        except:
            pass
        try:
            if hasattr(self, 'log_updater') and self.log_updater:
                try:
                    self.log_updater.log_signal.disconnect()
                except:
                    pass
                self.log_updater = None
        except:
            pass
        if hasattr(self, 'parent_app') and self.parent_app:
            if hasattr(self.parent_app, 'crack_window_manager'):
                try:
                    manager = self.parent_app.crack_window_manager
                    if self in manager.active_windows:
                        manager.active_windows.remove(self)
                except:
                    pass
        event.accept(); self.setAttribute(Qt.WA_QuitOnClose, False)
    def get_result(self) -> Optional[str]:
        return self.found_password
    def is_completed(self) -> bool:
        return self.found_password is not None or (not self.is_running and (not hasattr(self, 'crack_thread') or not self.crack_thread.is_alive()))
    
    def show_preview_window(self):
        try:
            from utils.preview_window import PreviewWindow
            if not hasattr(self, 'preview_window') or not self.preview_window.isVisible():
                self.preview_window = PreviewWindow(self, self.preview_manager)
                self.preview_window.show()
                self.preview_window.raise_()
            else:
                self.preview_window.activateWindow()
        except Exception as e:
            self.log_message(f"打开预览窗口失败: {e}", "ERROR")

class CrackWindowManager:
    def __init__(self, parent_app):
        self.parent_app = parent_app
        self.active_windows = []
    def create_crack_window(self, file_path: str, crack_mode: str = "brute", auto_start: bool = True, **kwargs):
        crack_window = CrackWindow(parent=self.parent_app, file_path=file_path, crack_mode=crack_mode, auto_start=auto_start, **kwargs)
        crack_window.setAttribute(Qt.WA_QuitOnClose, False)
        crack_window.setModal(False)
        crack_window.parent_app = self.parent_app
        def on_result(password, time_taken=0, attempts=0):
            if password and self.parent_app:
                self.parent_app.post_crack_update(password, time_taken, attempts)
        crack_window.set_result_callback(on_result)
        crack_window.show()
        crack_window.raise_()
        crack_window.activateWindow()
        self.active_windows.append(crack_window)
        return crack_window
