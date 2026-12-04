from PyQt5.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QProgressBar
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPainter, QColor, QFont
import psutil
import platform


class PerformanceMonitorWidget(QWidget):
    
    def __init__(self, parent=None, gpu_accelerator=None):
        super().__init__(parent)
        
        self.gpu_accelerator = gpu_accelerator
        
        self.cpu_usage = 0.0
        self.memory_usage = 0.0
        self.gpu_temp = 0.0
        self.gpu_usage = 0.0
        
        self.setup_ui()
        
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self.update_performance)
        self.update_timer.start(1000)
        
        self.update_performance()
    
    def setup_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(8)
        layout.setContentsMargins(10, 10, 10, 10)
        self.setLayout(layout)
        
        title = QLabel("⚡ 实时性能监控")
        title.setFont(QFont('Consolas', 10, QFont.Bold))
        title.setStyleSheet("color: #00ff00;")
        layout.addWidget(title)
        
        cpu_layout = QHBoxLayout()
        cpu_label = QLabel("CPU使用率:")
        cpu_label.setStyleSheet("color: #00ff00; font-size: 9pt;")
        cpu_label.setMinimumWidth(100)
        cpu_layout.addWidget(cpu_label)
        
        self.cpu_bar = QProgressBar()
        self.cpu_bar.setRange(0, 100)
        self.cpu_bar.setValue(0)
        self.cpu_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #00aa00;
                border-radius: 4px;
                background-color: #1a1a1a;
                text-align: center;
                color: #00ff00;
                font-weight: bold;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #00ff00, stop:1 #00cc00);
            }
        """)
        cpu_layout.addWidget(self.cpu_bar, stretch=1)
        
        self.cpu_value = QLabel("0%")
        self.cpu_value.setStyleSheet("color: #00ff00; font-size: 9pt; min-width: 40px;")
        cpu_layout.addWidget(self.cpu_value)
        layout.addLayout(cpu_layout)
        
        mem_layout = QHBoxLayout()
        mem_label = QLabel("内存使用:")
        mem_label.setStyleSheet("color: #00ff00; font-size: 9pt;")
        mem_label.setMinimumWidth(100)
        mem_layout.addWidget(mem_label)
        
        self.mem_bar = QProgressBar()
        self.mem_bar.setRange(0, 100)
        self.mem_bar.setValue(0)
        self.mem_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #00aa00;
                border-radius: 4px;
                background-color: #1a1a1a;
                text-align: center;
                color: #ffff00;
                font-weight: bold;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #ffff00, stop:1 #ffcc00);
            }
        """)
        mem_layout.addWidget(self.mem_bar, stretch=1)
        
        self.mem_value = QLabel("0%")
        self.mem_value.setStyleSheet("color: #ffff00; font-size: 9pt; min-width: 40px;")
        mem_layout.addWidget(self.mem_value)
        layout.addLayout(mem_layout)
        
        gpu_temp_layout = QHBoxLayout()
        gpu_temp_label = QLabel("GPU温度:")
        gpu_temp_label.setStyleSheet("color: #00ff00; font-size: 9pt;")
        gpu_temp_label.setMinimumWidth(100)
        gpu_temp_layout.addWidget(gpu_temp_label)
        
        self.gpu_temp_bar = QProgressBar()
        self.gpu_temp_bar.setRange(0, 100)
        self.gpu_temp_bar.setValue(0)
        self.gpu_temp_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #00aa00;
                border-radius: 4px;
                background-color: #1a1a1a;
                text-align: center;
                color: #ff6600;
                font-weight: bold;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #ff6600, stop:0.7 #ff3300, stop:1 #ff0000);
            }
        """)
        gpu_temp_layout.addWidget(self.gpu_temp_bar, stretch=1)
        
        self.gpu_temp_value = QLabel("N/A")
        self.gpu_temp_value.setStyleSheet("color: #ff6600; font-size: 9pt; min-width: 50px;")
        gpu_temp_layout.addWidget(self.gpu_temp_value)
        layout.addLayout(gpu_temp_layout)
        
        gpu_usage_layout = QHBoxLayout()
        gpu_usage_label = QLabel("GPU使用率:")
        gpu_usage_label.setStyleSheet("color: #00ff00; font-size: 9pt;")
        gpu_usage_label.setMinimumWidth(100)
        gpu_usage_layout.addWidget(gpu_usage_label)
        
        self.gpu_usage_bar = QProgressBar()
        self.gpu_usage_bar.setRange(0, 100)
        self.gpu_usage_bar.setValue(0)
        self.gpu_usage_bar.setStyleSheet("""
            QProgressBar {
                border: 1px solid #00aa00;
                border-radius: 4px;
                background-color: #1a1a1a;
                text-align: center;
                color: #ff00ff;
                font-weight: bold;
            }
            QProgressBar::chunk {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #ff00ff, stop:1 #cc00cc);
            }
        """)
        gpu_usage_layout.addWidget(self.gpu_usage_bar, stretch=1)
        
        self.gpu_usage_value = QLabel("N/A")
        self.gpu_usage_value.setStyleSheet("color: #ff00ff; font-size: 9pt; min-width: 50px;")
        gpu_usage_layout.addWidget(self.gpu_usage_value)
        layout.addLayout(gpu_usage_layout)
        
        self.setStyleSheet("""
            QWidget {
                background-color: #0a0a0a;
                border: 1px solid #00aa00;
                border-radius: 4px;
            }
        """)
    
    def update_performance(self):
        try:
            self.cpu_usage = psutil.cpu_percent(interval=0.1)
            self.cpu_bar.setValue(int(self.cpu_usage))
            self.cpu_value.setText(f"{self.cpu_usage:.1f}%")
            
            memory = psutil.virtual_memory()
            self.memory_usage = memory.percent
            self.mem_bar.setValue(int(self.memory_usage))
            self.mem_value.setText(f"{self.memory_usage:.1f}%")
            
            if self.gpu_accelerator and hasattr(self.gpu_accelerator, 'current_temperature'):
                self.gpu_temp = self.gpu_accelerator.current_temperature
                self.gpu_usage = self.gpu_accelerator.current_usage
                
                temp_value = int(self.gpu_temp)
                self.gpu_temp_bar.setValue(min(temp_value, 100))
                self.gpu_temp_value.setText(f"{self.gpu_temp:.1f}°C")
                
                usage_value = int(self.gpu_usage)
                self.gpu_usage_bar.setValue(usage_value)
                self.gpu_usage_value.setText(f"{self.gpu_usage:.1f}%")
            else:
                self.gpu_temp_value.setText("N/A")
                self.gpu_usage_value.setText("N/A")
                self.gpu_temp_bar.setValue(0)
                self.gpu_usage_bar.setValue(0)
        except Exception as e:
            pass
    
    def get_performance_data(self):
        return {
            'cpu_usage': self.cpu_usage,
            'memory_usage': self.memory_usage,
            'gpu_temp': self.gpu_temp,
            'gpu_usage': self.gpu_usage
        }

