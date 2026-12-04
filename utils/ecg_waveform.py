from PyQt5.QtWidgets import QWidget, QFileDialog, QMessageBox
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QPainter, QPen, QColor, QFont, QPixmap
import time
from collections import deque
import csv
import os


class ECGWaveformWidget(QWidget):
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.max_points = 200
        self.speed_data = deque(maxlen=self.max_points)
        self.attempts_data = deque(maxlen=self.max_points)
        self.gpu_temp_data = deque(maxlen=self.max_points)
        self.gpu_usage_data = deque(maxlen=self.max_points)
        self.memory_data = deque(maxlen=self.max_points)
        self.time_data = deque(maxlen=self.max_points)
        
        self.current_speed = 0.0
        self.current_attempts = 0
        self.current_gpu_temp = 0.0
        self.current_gpu_usage = 0.0
        self.current_memory = 0.0
        
        self.max_speed = 1000.0
        self.max_attempts = 10000
        self.max_gpu_temp = 100.0
        self.max_gpu_usage = 100.0
        self.max_memory = 100.0
        
        self.peak_speed = 0.0
        self.peak_speed_time = None
        
        self.time_scale = 1.0
        self.scroll_offset = 0
        
        self.speed_color = QColor(0, 255, 0)
        self.attempts_color = QColor(0, 255, 255)
        self.gpu_temp_color = QColor(255, 100, 0)
        self.gpu_usage_color = QColor(255, 0, 255)
        self.memory_color = QColor(255, 255, 0)
        self.grid_color = QColor(0, 100, 0)
        self.bg_color = QColor(10, 10, 10)
        self.peak_color = QColor(255, 0, 0)
        
        self.show_speed = True
        self.show_attempts = True
        self.show_gpu_temp = True
        self.show_gpu_usage = True
        self.show_memory = False
        
        self.update_timer = QTimer(self)
        self.update_timer.timeout.connect(self.update)
        self.update_timer.start(100)
        
        self.setMinimumHeight(250)
        self.setMinimumWidth(400)
        
        self.last_update_time = time.time()
        
        self.setMouseTracking(True)
    
    def add_data_point(self, speed: float, attempts: int, gpu_temp: float = None, 
                      gpu_usage: float = None, memory: float = None):
        current_time = time.time()
        
        self.current_speed = speed
        self.current_attempts = attempts
        
        if speed > self.peak_speed:
            self.peak_speed = speed
            self.peak_speed_time = current_time
        
        if gpu_temp is not None:
            self.current_gpu_temp = gpu_temp
            self.gpu_temp_data.append(gpu_temp)
        if gpu_usage is not None:
            self.current_gpu_usage = gpu_usage
            self.gpu_usage_data.append(gpu_usage)
        if memory is not None:
            self.current_memory = memory
            self.memory_data.append(memory)
        
        if speed > self.max_speed:
            self.max_speed = speed * 1.2
        if attempts > self.max_attempts:
            self.max_attempts = attempts * 1.2
        if gpu_temp is not None and gpu_temp > self.max_gpu_temp:
            self.max_gpu_temp = gpu_temp * 1.2
        if gpu_usage is not None and gpu_usage > self.max_gpu_usage:
            self.max_gpu_usage = min(gpu_usage * 1.2, 100)
        if memory is not None and memory > self.max_memory:
            self.max_memory = min(memory * 1.2, 100)
        
        self.speed_data.append(speed)
        self.attempts_data.append(attempts)
        self.time_data.append(current_time)
        
        self.update()
    
    def clear_data(self):
        self.speed_data.clear()
        self.attempts_data.clear()
        self.gpu_temp_data.clear()
        self.gpu_usage_data.clear()
        self.memory_data.clear()
        self.time_data.clear()
        self.current_speed = 0.0
        self.current_attempts = 0
        self.current_gpu_temp = 0.0
        self.current_gpu_usage = 0.0
        self.current_memory = 0.0
        self.max_speed = 1000.0
        self.max_attempts = 10000
        self.max_gpu_temp = 100.0
        self.max_gpu_usage = 100.0
        self.max_memory = 100.0
        self.peak_speed = 0.0
        self.peak_speed_time = None
        self.time_scale = 1.0
        self.scroll_offset = 0
        self.update()
    
    def wheelEvent(self, event):
        if event.modifiers() & Qt.ControlModifier:
            delta = event.angleDelta().y()
            if delta > 0:
                self.time_scale = min(self.time_scale * 1.1, 5.0)
            else:
                self.time_scale = max(self.time_scale / 1.1, 0.2)
            self.update()
        else:
            delta = event.angleDelta().y()
            self.scroll_offset += delta // 10
            self.scroll_offset = max(0, min(self.scroll_offset, self.max_points))
            self.update()
    
    def export_to_png(self, file_path: str = None):
        if file_path is None:
            file_path, _ = QFileDialog.getSaveFileName(
                self, "保存波形图", "", "PNG图片 (*.png);;所有文件 (*)"
            )
            if not file_path:
                return False
        
        pixmap = QPixmap(self.size())
        pixmap.fill(self.bg_color)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        
        self._paint_waveform(painter, pixmap.width(), pixmap.height())
        
        painter.end()
        
        success = pixmap.save(file_path, "PNG")
        if success:
            QMessageBox.information(self, "成功", f"波形图已保存到：\n{file_path}")
        else:
            QMessageBox.warning(self, "失败", "保存波形图失败")
        return success
    
    def export_to_csv(self, file_path: str = None):
        if file_path is None:
            file_path, _ = QFileDialog.getSaveFileName(
                self, "保存数据", "", "CSV文件 (*.csv);;所有文件 (*)"
            )
            if not file_path:
                return False
        
        try:
            with open(file_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['时间', '破解速度(pwd/s)', '尝试次数', 'GPU温度(°C)', 
                               'GPU使用率(%)', '内存使用率(%)'])
                
                min_len = min(len(self.speed_data), len(self.attempts_data), 
                            len(self.gpu_temp_data), len(self.gpu_usage_data),
                            len(self.memory_data), len(self.time_data))
                
                for i in range(min_len):
                    writer.writerow([
                        self.time_data[i] if i < len(self.time_data) else '',
                        self.speed_data[i] if i < len(self.speed_data) else '',
                        self.attempts_data[i] if i < len(self.attempts_data) else '',
                        self.gpu_temp_data[i] if i < len(self.gpu_temp_data) else '',
                        self.gpu_usage_data[i] if i < len(self.gpu_usage_data) else '',
                        self.memory_data[i] if i < len(self.memory_data) else ''
                    ])
            
            QMessageBox.information(self, "成功", f"数据已保存到：\n{file_path}")
            return True
        except Exception as e:
            QMessageBox.warning(self, "失败", f"保存数据失败：{str(e)}")
            return False
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        rect = self.rect()
        width = rect.width()
        height = rect.height()
        
        painter.fillRect(rect, self.bg_color)
        
        self._draw_grid(painter, width, height)
        
        self._paint_waveform(painter, width, height)
        
        self._draw_labels(painter, width, height)
    
    def _paint_waveform(self, painter, width, height):
        visible_points = int(self.max_points / self.time_scale)
        start_idx = max(0, len(self.speed_data) - visible_points - self.scroll_offset)
        end_idx = len(self.speed_data) - self.scroll_offset
        
        if end_idx <= start_idx or start_idx < 0:
            return
        
        visible_data = end_idx - start_idx
        if visible_data < 2:
            return
        
        point_spacing = width / max(visible_data - 1, 1)
        
        if self.show_speed and len(self.speed_data) > start_idx:
            self._draw_channel(painter, width, height, 
                             list(self.speed_data)[start_idx:end_idx],
                             self.speed_color, self.max_speed, 
                             point_spacing, height * 0.15, height * 0.35)
        
        if self.show_attempts and len(self.attempts_data) > start_idx:
            self._draw_channel(painter, width, height,
                             list(self.attempts_data)[start_idx:end_idx],
                             self.attempts_color, self.max_attempts,
                             point_spacing, height * 0.4, height * 0.6)
        
        if self.show_gpu_temp and len(self.gpu_temp_data) > start_idx:
            self._draw_channel(painter, width, height,
                             list(self.gpu_temp_data)[start_idx:end_idx],
                             self.gpu_temp_color, self.max_gpu_temp,
                             point_spacing, height * 0.65, height * 0.85)
        
        if self.show_gpu_usage and len(self.gpu_usage_data) > start_idx:
            self._draw_channel(painter, width, height,
                             list(self.gpu_usage_data)[start_idx:end_idx],
                             self.gpu_usage_color, self.max_gpu_usage,
                             point_spacing, height * 0.65, height * 0.85, offset_y=20)
        
        if self.show_memory and len(self.memory_data) > start_idx:
            self._draw_channel(painter, width, height,
                             list(self.memory_data)[start_idx:end_idx],
                             self.memory_color, self.max_memory,
                             point_spacing, height * 0.65, height * 0.85, offset_y=40)
        
        if self.peak_speed > 0 and self.peak_speed_time:
            self._draw_peak_marker(painter, width, height, point_spacing, start_idx)
    
    def _draw_channel(self, painter, width, height, data, color, max_val, 
                     point_spacing, y_start, y_end, offset_y=0):
        if len(data) < 2:
            return
        
        pen = QPen(color, 2)
        painter.setPen(pen)
        
        points = []
        channel_height = y_end - y_start
        
        for i, value in enumerate(data):
            x = i * point_spacing
            normalized = min(value / max(max_val, 1), 1.0)
            y = y_end - (normalized * channel_height) + offset_y
            points.append((x, y))
        
        for i in range(len(points) - 1):
            painter.drawLine(
                int(points[i][0]), int(points[i][1]),
                int(points[i+1][0]), int(points[i+1][1])
            )
    
    def _draw_peak_marker(self, painter, width, height, point_spacing, start_idx):
        if self.peak_speed_time is None:
            return
        
        peak_idx = None
        for i, t in enumerate(self.time_data):
            if abs(t - self.peak_speed_time) < 0.1:
                peak_idx = i
                break
        
        if peak_idx is None or peak_idx < start_idx:
            return
        
        x = (peak_idx - start_idx) * point_spacing
        
        pen = QPen(self.peak_color, 1, Qt.DashLine)
        painter.setPen(pen)
        painter.drawLine(int(x), 0, int(x), height)
        
        font = QFont('Consolas', 8)
        painter.setFont(font)
        painter.setPen(QPen(self.peak_color, 1))
        peak_text = f"峰值: {self.peak_speed:.1f}"
        painter.drawText(int(x) + 5, 15, peak_text)
    
    def _draw_grid(self, painter, width, height):
        pen = QPen(self.grid_color, 1, Qt.DashLine)
        painter.setPen(pen)
        
        for i in range(6):
            y = int(height * i / 5)
            painter.drawLine(0, y, width, y)
        
        for i in range(11):
            x = int(width * i / 10)
            painter.drawLine(x, 0, x, height)
    
    def _draw_waveform(self, painter, width, height):
        if len(self.speed_data) < 2:
            return
        
        data_count = len(self.speed_data)
        if data_count < 2:
            return
        
        point_spacing = width / max(data_count - 1, 1)
        
        pen = QPen(self.speed_color, 2)
        painter.setPen(pen)
        
        points_speed = []
        for i, speed in enumerate(self.speed_data):
            x = i * point_spacing
            normalized = min(speed / max(self.max_speed, 1), 1.0)
            y = height - (normalized * height * 0.4) - height * 0.1
            points_speed.append((x, y))
        
        for i in range(len(points_speed) - 1):
            painter.drawLine(
                int(points_speed[i][0]), int(points_speed[i][1]),
                int(points_speed[i+1][0]), int(points_speed[i+1][1])
            )
        
        pen = QPen(self.attempts_color, 2)
        painter.setPen(pen)
        
        points_attempts = []
        for i, attempts in enumerate(self.attempts_data):
            x = i * point_spacing
            normalized = min(attempts / max(self.max_attempts, 1), 1.0)
            y = height - (normalized * height * 0.4) - height * 0.5
            points_attempts.append((x, y))
        
        for i in range(len(points_attempts) - 1):
            painter.drawLine(
                int(points_attempts[i][0]), int(points_attempts[i][1]),
                int(points_attempts[i+1][0]), int(points_attempts[i+1][1])
            )
        
        pen = QPen(self.grid_color, 1, Qt.SolidLine)
        painter.setPen(pen)
        center_y = height // 2
        painter.drawLine(0, center_y, width, center_y)
    
    def _draw_labels(self, painter, width, height):
        font = QFont('Consolas', 8)
        painter.setFont(font)
        
        y_pos = 15
        line_height = 15
        
        pen = QPen(QColor(0, 255, 0), 1)
        painter.setPen(pen)
        painter.drawText(10, y_pos, "📊 实时状态监控")
        y_pos += line_height + 5
        
        if self.show_speed:
            pen = QPen(self.speed_color, 1)
            painter.setPen(pen)
            speed_text = f"速度: {self.current_speed:.1f} pwd/s"
            painter.drawText(10, y_pos, speed_text)
            y_pos += line_height
        
        if self.show_attempts:
            pen = QPen(self.attempts_color, 1)
            painter.setPen(pen)
            attempts_text = f"尝试: {self.current_attempts:,}"
            painter.drawText(10, y_pos, attempts_text)
            y_pos += line_height
        
        if self.show_gpu_temp:
            pen = QPen(self.gpu_temp_color, 1)
            painter.setPen(pen)
            temp_text = f"GPU温度: {self.current_gpu_temp:.1f}°C"
            painter.drawText(10, y_pos, temp_text)
            y_pos += line_height
        
        if self.show_gpu_usage:
            pen = QPen(self.gpu_usage_color, 1)
            painter.setPen(pen)
            usage_text = f"GPU使用率: {self.current_gpu_usage:.1f}%"
            painter.drawText(10, y_pos, usage_text)
            y_pos += line_height
        
        if self.show_memory:
            pen = QPen(self.memory_color, 1)
            painter.setPen(pen)
            memory_text = f"内存: {self.current_memory:.1f}%"
            painter.drawText(10, y_pos, memory_text)
            y_pos += line_height
        
        pen = QPen(QColor(100, 100, 100), 1)
        painter.setPen(pen)
        scale_text = f"缩放: {self.time_scale:.1f}x"
        painter.drawText(width - 120, height - 20, scale_text)
        
        if self.show_speed:
            max_speed_text = f"Max速度: {self.max_speed:.0f}"
            painter.drawText(width - 120, 15, max_speed_text)

