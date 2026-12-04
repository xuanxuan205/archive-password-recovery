import json
import os
from typing import Dict, List, Optional, Callable
from PyQt5.QtWidgets import (QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, 
                             QFrame, QGraphicsDropShadowEffect)
from PyQt5.QtCore import Qt, QPropertyAnimation, QEasingCurve, QPoint, pyqtSignal
from PyQt5.QtGui import QFont, QColor, QPainter, QPen, QBrush, QPainterPath


class GuideStep:
    def __init__(self, step_id: str, title: str, content: str, 
                 target_widget: Optional[QWidget] = None,
                 position: str = "bottom",
                 show_arrow: bool = True,
                 action_callback: Optional[Callable] = None):
        self.step_id = step_id
        self.title = title
        self.content = content
        self.target_widget = target_widget
        self.position = position
        self.show_arrow = show_arrow
        self.action_callback = action_callback


class GuideManager:
    
    def __init__(self, parent_widget: QWidget):
        self.parent_widget = parent_widget
        self.config_file = os.path.join("config", "guide_config.json")
        self.guide_steps: List[GuideStep] = []
        self.current_step_index = 0
        self.guide_overlay: Optional[GuideOverlay] = None
        self.completed_guides = self._load_completed_guides()
    
    def _load_completed_guides(self) -> set:
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    return set(data.get('completed_guides', []))
        except Exception:
            pass
        return set()
    
    def _save_completed_guides(self):
        try:
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump({'completed_guides': list(self.completed_guides)}, f, ensure_ascii=False, indent=2)
        except Exception:
            pass
    
    def add_step(self, step: GuideStep):
        self.guide_steps.append(step)
    
    def is_guide_completed(self, guide_id: str) -> bool:
        return guide_id in self.completed_guides
    
    def mark_guide_completed(self, guide_id: str):
        self.completed_guides.add(guide_id)
        self._save_completed_guides()
    
    def start_guide(self, guide_id: str = "main_guide"):
        if self.is_guide_completed(guide_id):
            return
        
        if not self.guide_steps:
            return
        
        self.current_step_index = 0
        self._show_current_step()
    
    def _show_current_step(self):
        if self.current_step_index >= len(self.guide_steps):
            self._finish_guide()
            return
        
        step = self.guide_steps[self.current_step_index]
        
        if self.guide_overlay:
            self.guide_overlay.close()
        
        self.guide_overlay = GuideOverlay(self.parent_widget, step, self)
        self.guide_overlay.show()
    
    def next_step(self):
        self.current_step_index += 1
        self._show_current_step()
    
    def previous_step(self):
        if self.current_step_index > 0:
            self.current_step_index -= 1
            self._show_current_step()
    
    def skip_guide(self):
        self._finish_guide()
    
    def _finish_guide(self):
        if self.guide_overlay:
            self.guide_overlay.close()
            self.guide_overlay = None
        self.mark_guide_completed("main_guide")


class GuideOverlay(QWidget):
    
    def __init__(self, parent: QWidget, step: GuideStep, manager: GuideManager):
        super().__init__(parent)
        self.step = step
        self.manager = manager
        self.highlight_rect = None
        
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        
        parent_geometry = parent.geometry()
        self.setGeometry(parent_geometry)
        
        if step.target_widget:
            widget_geometry = step.target_widget.geometry()
            global_pos = step.target_widget.mapToGlobal(QPoint(0, 0))
            parent_pos = parent.mapToGlobal(QPoint(0, 0))
            self.highlight_rect = {
                'x': global_pos.x() - parent_pos.x(),
                'y': global_pos.y() - parent_pos.y(),
                'width': widget_geometry.width(),
                'height': widget_geometry.height()
            }
        
        self._create_tooltip()
        
        self._add_animation()
    
    def _create_tooltip(self):
        if self.highlight_rect:
            if self.step.position == "bottom":
                tooltip_x = self.highlight_rect['x'] + self.highlight_rect['width'] // 2 - 200
                tooltip_y = self.highlight_rect['y'] + self.highlight_rect['height'] + 20
            elif self.step.position == "top":
                tooltip_x = self.highlight_rect['x'] + self.highlight_rect['width'] // 2 - 200
                tooltip_y = self.highlight_rect['y'] - 180
            elif self.step.position == "right":
                tooltip_x = self.highlight_rect['x'] + self.highlight_rect['width'] + 20
                tooltip_y = self.highlight_rect['y'] + self.highlight_rect['height'] // 2 - 90
            else:
                tooltip_x = self.highlight_rect['x'] - 420
                tooltip_y = self.highlight_rect['y'] + self.highlight_rect['height'] // 2 - 90
        else:
            tooltip_x = self.width() // 2 - 200
            tooltip_y = self.height() // 2 - 100
        
        tooltip_x = max(10, min(tooltip_x, self.width() - 410))
        tooltip_y = max(10, min(tooltip_y, self.height() - 200))
        
        self.tooltip_x = tooltip_x
        self.tooltip_y = tooltip_y
    
    def _add_animation(self):
        self.opacity = 0.0
        self.animation = QPropertyAnimation(self, b"windowOpacity")
        self.animation.setDuration(300)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setEasingCurve(QEasingCurve.InOutQuad)
        self.animation.start()
    
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        painter.fillRect(self.rect(), QColor(0, 0, 0, 180))
        
        if self.highlight_rect:
            highlight_path = QPainterPath()
            highlight_path.addRoundedRect(
                self.highlight_rect['x'] - 5,
                self.highlight_rect['y'] - 5,
                self.highlight_rect['width'] + 10,
                self.highlight_rect['height'] + 10,
                8, 8
            )
            
            full_path = QPainterPath()
            full_path.addRect(self.rect().x(), self.rect().y(), self.rect().width(), self.rect().height())
            
            mask_path = full_path - highlight_path
            
            painter.fillPath(mask_path, QColor(0, 0, 0, 180))
            
            pen = QPen(QColor(139, 92, 246), 3)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(
                self.highlight_rect['x'] - 5,
                self.highlight_rect['y'] - 5,
                self.highlight_rect['width'] + 10,
                self.highlight_rect['height'] + 10,
                8, 8
            )
        
        self._draw_tooltip(painter)
    
    def _draw_tooltip(self, painter: QPainter):
        tooltip_width = 400
        tooltip_height = 180
        
        tooltip_rect = QPainterPath()
        tooltip_rect.addRoundedRect(
            self.tooltip_x, self.tooltip_y,
            tooltip_width, tooltip_height,
            12, 12
        )
        
        gradient = QBrush(QColor(30, 27, 46))
        painter.fillPath(tooltip_rect, gradient)
        
        pen = QPen(QColor(139, 92, 246), 2)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(
            self.tooltip_x, self.tooltip_y,
            tooltip_width, tooltip_height,
            12, 12
        )
        
        painter.setPen(QColor(233, 213, 255))
        font = QFont('Microsoft YaHei', 11, QFont.Bold)
        painter.setFont(font)
        
        title_rect = painter.fontMetrics().boundingRect(
            self.tooltip_x + 20, self.tooltip_y + 20,
            tooltip_width - 40, 30,
            Qt.AlignLeft | Qt.AlignTop,
            self.step.title
        )
        painter.drawText(title_rect, Qt.AlignLeft | Qt.AlignTop, self.step.title)
        
        font.setBold(False)
        font.setPointSize(10)
        painter.setFont(font)
        content_rect = painter.fontMetrics().boundingRect(
            self.tooltip_x + 20, self.tooltip_y + 50,
            tooltip_width - 40, tooltip_height - 80,
            Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap,
            self.step.content
        )
        painter.drawText(content_rect, Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, self.step.content)
        
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            if self.highlight_rect:
                if (self.highlight_rect['x'] <= event.x() <= self.highlight_rect['x'] + self.highlight_rect['width'] and
                    self.highlight_rect['y'] <= event.y() <= self.highlight_rect['y'] + self.highlight_rect['height']):
                    if self.step.action_callback:
                        self.step.action_callback()
                    self.manager.next_step()
                    return
            
            self.manager.next_step()
    
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.manager.skip_guide()
        elif event.key() == Qt.Key_Right or event.key() == Qt.Key_Return:
            self.manager.next_step()
        elif event.key() == Qt.Key_Left:
            self.manager.previous_step()

