
import time
import threading
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPlainTextEdit, 
                             QPushButton, QWidget, QFrame)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal, QObject
from PyQt5.QtGui import QFont, QColor, QTextCursor, QTextCharFormat
from .preview_manager import PasswordAttempt
from .data_queue import get_global_queue, CrackStats

class PreviewWorker(QObject):
    data_ready = pyqtSignal(list, CrackStats)
    
    def __init__(self):
        super().__init__()
        self._data_queue = get_global_queue()
        self._running = True
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
    
    def _run(self):
        while self._running:
            try:
                attempts = self._data_queue.get_attempts(count=50)
                stats = self._data_queue.get_stats()
                
                if attempts or stats:
                    self.data_ready.emit(attempts, stats)
            except Exception:
                pass
            time.sleep(0.01)
    
    def stop(self):
        self._running = False

class PreviewWindow(QDialog):
    def __init__(self, parent=None, preview_manager=None):
        super().__init__(parent)
        self.preview_manager = preview_manager
        self.setWindowTitle("🔍 密码恢复预览")
        self.setMinimumSize(1000, 600)
        self.resize(1100, 650)
        self._max_lines = 1000
        self._setup_style()
        self._create_widgets()
        
        self._scroll_at_bottom = True
        
        self._worker = PreviewWorker()
        self._worker.data_ready.connect(self._on_data_ready)
        
        self._pending_attempts = []
        self._pending_stats = None
        self._update_timer = QTimer(self)
        self._update_timer.timeout.connect(self._flush_updates)
        self._update_timer.start(16)
    
    def _setup_style(self):
        self.palette = {
            'bg': '#0a0a0f',
            'card': '#12121a',
            'card_hover': '#1a1a25',
            'border': '#1e1e2e',
            'border_highlight': '#2a2a3e',
            'text': '#c8e6c9',
            'text_dim': '#81c784',
            'text_dark': '#4caf50',
            'success': '#69f0ae',
            'success_bg': '#00e67622',
            'warning': '#ffd54f',
            'info': '#40c4ff',
            'header': '#1a1a25',
            'progress': '#4caf50',
            'scrollbar': '#2a2a3e',
            'scrollbar_handle': '#4caf50'
        }
        
        self.setStyleSheet(f"""
            QDialog {{ 
                background-color: {self.palette['bg']}; 
                border: 1px solid {self.palette['border']};
            }}
            QLabel {{ 
                color: {self.palette['text']}; 
                border: none; 
                background: transparent;
            }}
            QPushButton {{ 
                background-color: {self.palette['card']}; 
                color: {self.palette['text']}; 
                border: 1px solid {self.palette['border']}; 
                padding: 8px 20px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 11pt;
                border-radius: 6px;
            }}
            QPushButton:hover {{ 
                background-color: {self.palette['card_hover']}; 
                border-color: {self.palette['border_highlight']};
            }}
            QPushButton:pressed {{ 
                background-color: {self.palette['border_highlight']}; 
            }}
            QPlainTextEdit {{ 
                background-color: {self.palette['bg']}; 
                color: {self.palette['text']}; 
                border: 1px solid {self.palette['border']}; 
                font-family: 'Consolas', 'Courier New', monospace; 
                font-size: 10.5pt; 
                border-radius: 8px;
            }}
            QScrollBar:vertical {{ 
                background: {self.palette['bg']}; 
                width: 10px; 
                border-radius: 5px;
            }}
            QScrollBar::handle:vertical {{ 
                background: {self.palette['scrollbar']}; 
                border-radius: 5px;
                min-height: 30px;
            }}
            QScrollBar::handle:vertical:hover {{ 
                background: {self.palette['scrollbar_handle']}; 
            }}
            QFrame {{ 
                background-color: {self.palette['card']}; 
                border: 1px solid {self.palette['border']}; 
                border-radius: 8px;
            }}
        """)
    
    def _create_widgets(self):
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(12)
        self.setLayout(main_layout)
        
        self._create_header(main_layout)
        self._create_stats_bar(main_layout)
        self._create_log_area(main_layout)
        self._create_bottom_bar(main_layout)
    
    def _create_header(self, layout):
        header_frame = QFrame()
        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(15, 12, 15, 12)
        
        title_label = QLabel("🔍 密码恢复实时监控")
        title_font = QFont('Segoe UI', 14, QFont.Bold)
        title_label.setFont(title_font)
        title_label.setStyleSheet(f"color: {self.palette['success']};")
        
        status_label = QLabel("▶ 运行中")
        status_font = QFont('Segoe UI', 10)
        status_label.setFont(status_font)
        status_label.setStyleSheet(f"color: {self.palette['success']};")
        
        header_layout.addWidget(title_label)
        header_layout.addStretch()
        header_layout.addWidget(status_label)
        
        layout.addWidget(header_frame)
    
    def _create_stats_bar(self, layout):
        stats_frame = QFrame()
        stats_layout = QHBoxLayout(stats_frame)
        stats_layout.setContentsMargins(15, 10, 15, 10)
        stats_layout.setSpacing(8)
        
        stats_items = [
            ('total', '尝试次数', '0', self.palette['info']),
            ('success', '成功次数', '0', self.palette['success']),
            ('speed', '破解速度', '0 p/s', self.palette['warning']),
            ('time', '耗时', '00:00:00', self.palette['text_dim']),
            ('found', '已发现', '无', self.palette['text'])
        ]
        
        self.stats_labels = {}
        self.stats_values = {}
        
        for i, (key, label_text, default, color) in enumerate(stats_items):
            stat_widget = QFrame()
            stat_layout = QVBoxLayout(stat_widget)
            stat_layout.setContentsMargins(12, 8, 12, 8)
            stat_layout.setSpacing(3)
            
            label = QLabel(label_text)
            label.setFont(QFont('Segoe UI', 9))
            label.setStyleSheet(f"color: {self.palette['text_dim']};")
            
            value = QLabel(default)
            value.setFont(QFont('Segoe UI', 12, QFont.Bold))
            value.setStyleSheet(f"color: {color};")
            
            stat_layout.addWidget(label)
            stat_layout.addWidget(value)
            
            self.stats_labels[key] = label
            self.stats_values[key] = value
            stats_layout.addWidget(stat_widget)
            
            if i < len(stats_items) - 1:
                divider = QFrame()
                divider.setFixedWidth(1)
                divider.setStyleSheet(f"background-color: {self.palette['border']};")
                stats_layout.addWidget(divider)
        
        stats_layout.addStretch()
        layout.addWidget(stats_frame)
    
    def _create_log_area(self, layout):
        log_frame = QFrame()
        log_layout = QVBoxLayout(log_frame)
        log_layout.setContentsMargins(0, 0, 0, 0)
        
        log_header = QWidget()
        log_header_layout = QHBoxLayout(log_header)
        log_header_layout.setContentsMargins(15, 8, 15, 5)
        
        log_title = QLabel("📋 恢复日志")
        log_title.setFont(QFont('Segoe UI', 10, QFont.Bold))
        
        line_count = QLabel("0 行")
        line_count.setFont(QFont('Segoe UI', 9))
        line_count.setStyleSheet(f"color: {self.palette['text_dim']};")
        self.line_count_label = line_count
        
        log_header_layout.addWidget(log_title)
        log_header_layout.addStretch()
        log_header_layout.addWidget(line_count)
        
        log_layout.addWidget(log_header)
        
        column_header = QLabel("序号      密码              长度   字符集            方法         来源        耗时(ms)  状态")
        column_header.setFont(QFont('Consolas', 10))
        column_header.setStyleSheet(f"color: {self.palette['text_dim']}; padding: 0 15px;")
        
        divider = QFrame()
        divider.setFixedHeight(1)
        divider.setStyleSheet(f"background-color: {self.palette['border']};")
        
        log_layout.addWidget(column_header)
        log_layout.addWidget(divider)
        
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setFont(QFont('Consolas', 10))
        self.output.setMaximumBlockCount(self._max_lines)
        self.output.setCenterOnScroll(False)
        
        scrollbar = self.output.verticalScrollBar()
        scrollbar.valueChanged.connect(self._on_scroll_value_changed)
        
        log_layout.addWidget(self.output)
        layout.addWidget(log_frame)
    
    def _create_bottom_bar(self, layout):
        bottom_frame = QFrame()
        bottom_layout = QHBoxLayout(bottom_frame)
        bottom_layout.setContentsMargins(15, 10, 15, 10)
        
        bottom_layout.addStretch()
        
        export_btn = QPushButton("📥 导出报告")
        export_btn.clicked.connect(self._export_report)
        bottom_layout.addWidget(export_btn)
        
        clear_btn = QPushButton("🗑️ 清空日志")
        clear_btn.clicked.connect(self._clear)
        bottom_layout.addWidget(clear_btn)
        
        close_btn = QPushButton("✕ 关闭")
        close_btn.clicked.connect(self.close)
        bottom_layout.addWidget(close_btn)
        
        layout.addWidget(bottom_frame)
    
    def _on_scroll_value_changed(self, value):
        scrollbar = self.output.verticalScrollBar()
        self._scroll_at_bottom = (value >= scrollbar.maximum() - 10)
    
    def _on_data_ready(self, attempts, stats):
        if attempts:
            self._pending_attempts.extend(attempts)
        if stats:
            self._pending_stats = stats
    
    def _flush_updates(self):
        try:
            if self._pending_attempts:
                self._append_attempts(self._pending_attempts)
                self._pending_attempts.clear()
            
            if self._pending_stats:
                self._update_stats(self._pending_stats)
                self._pending_stats = None
            
        except Exception:
            pass
    
    def _append_attempts(self, attempts):
        cursor = self.output.textCursor()
        cursor.movePosition(QTextCursor.End)
        
        format_num = QTextCharFormat()
        format_num.setForeground(QColor(self.palette['text_dim']))
        
        format_pwd = QTextCharFormat()
        format_pwd.setForeground(QColor(self.palette['text']))
        
        format_len = QTextCharFormat()
        format_len.setForeground(QColor(self.palette['warning']))
        
        format_charset = QTextCharFormat()
        format_charset.setForeground(QColor('#ff9800'))
        
        format_method = QTextCharFormat()
        format_method.setForeground(QColor(self.palette['info']))
        
        format_source = QTextCharFormat()
        format_source.setForeground(QColor('#9c27b0'))
        
        format_time = QTextCharFormat()
        format_time.setForeground(QColor(self.palette['text_dark']))
        
        format_success = QTextCharFormat()
        format_success.setForeground(QColor(self.palette['success']))
        
        format_fail = QTextCharFormat()
        format_fail.setForeground(QColor('#f44336'))
        
        for att in attempts:
            cursor.insertText(f"[{att.attempt_number:>6}] ", format_num)
            cursor.insertText(f"{att.password:<16} ", format_pwd)
            cursor.insertText(f"{att.length:>4} ", format_len)
            cursor.insertText(f"{att.charset[:16]:<16} ", format_charset)
            cursor.insertText(f"{att.method:<12} ", format_method)
            cursor.insertText(f"{att.source:<10} ", format_source)
            cursor.insertText(f"{att.duration_ms:>6.1f}ms ", format_time)
            
            if att.success:
                cursor.insertText("✅\n", format_success)
            else:
                cursor.insertText("❌\n", format_fail)
        
        self.output.setTextCursor(cursor)
        self.line_count_label.setText(f"{self.output.document().blockCount()} 行")
        
        if self._scroll_at_bottom:
            scrollbar = self.output.verticalScrollBar()
            scrollbar.setValue(scrollbar.maximum())
    
    def _update_stats(self, stats: CrackStats):
        self.stats_values['total'].setText(f"{stats.total_attempts:,}")
        self.stats_values['success'].setText(f"{stats.success_count}")
        self.stats_values['speed'].setText(f"{stats.avg_speed:.0f} p/s")
        
        h = int(stats.duration // 3600)
        m = int((stats.duration % 3600) // 60)
        s = int(stats.duration % 60)
        self.stats_values['time'].setText(f"{h:02d}:{m:02d}:{s:02d}")
        
        if stats.found_password:
            self.stats_values['found'].setText(f"✅ {stats.found_password}")
            self.stats_values['found'].setStyleSheet(f"color: {self.palette['success']}; font-weight: bold;")
        else:
            self.stats_values['found'].setText("无")
            self.stats_values['found'].setStyleSheet(f"color: {self.palette['text']};")
    
    def _export_report(self):
        if not self.preview_manager:
            return
        
        stats = self.preview_manager.get_statistics()
        attempts = self.preview_manager.get_all_attempts()
        
        report = f"{'═'*70}\n"
        report += "          密码恢复详细报告\n"
        report += f"{'═'*70}\n\n"
        report += f"📊 统计信息:\n"
        report += f"  ├─ 总尝试次数: {stats['total_attempts']:,}\n"
        report += f"  ├─ 成功次数: {stats['success_count']}\n"
        report += f"  ├─ 平均速度: {stats['avg_speed']:.0f} 密码/秒\n"
        report += f"  └─ 已发现密码: {stats['found_password'] or '未找到'}\n\n"
        report += f"{'═'*70}\n"
        report += f"{'序号':>8} {'密码':<20} {'方法':<12} {'来源':<10} {'耗时':>8} {'状态'}\n"
        report += f"{'─'*70}\n"
        
        for a in attempts[-100:]:
            status = "✅" if a.success else "❌"
            report += f"{a.attempt_number:>8} {a.password:<20} {a.method:<12} {a.source:<10} {a.duration_ms:>8.1f}ms {status}\n"
        
        report += f"\n{'═'*70}\n"
        report += f"  报告生成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        report += f"{'═'*70}\n"
        
        try:
            from datetime import datetime
            fn = f"password_crack_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            with open(fn, 'w', encoding='utf-8') as f:
                f.write(report)
        except:
            pass
    
    def _clear(self):
        if self.preview_manager:
            self.preview_manager.clear()
        self.output.clear()
        self.line_count_label.setText("0 行")
    
    def closeEvent(self, event):
        self._worker.stop()
        self._update_timer.stop()
        event.accept()