from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QMessageBox, QGroupBox,
                             QFormLayout, QTextEdit)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from utils import config_manager


class PersonalizationDialog(QDialog):
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("个性化设置")
        self.setMinimumWidth(600)
        self.setMinimumHeight(400)
        self.init_ui()
        self.load_settings()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        hint_label = QLabel("💡 自定义您的程序信息，让程序真正属于您！")
        hint_label.setStyleSheet("""
            QLabel {
                background-color: #e3f2fd;
                color: #1976d2;
                padding: 10px;
                border-radius: 5px;
                font-size: 12pt;
                font-weight: bold;
            }
        """)
        layout.addWidget(hint_label)
        
        slogan_group = QGroupBox("主页面标语")
        slogan_group.setFont(QFont('Microsoft YaHei', 12, QFont.Bold))
        slogan_layout = QFormLayout()
        
        self.slogan_zh_edit = QLineEdit()
        self.slogan_zh_edit.setPlaceholderText("输入中文标语，例如：长风破浪会有时，直挂云帆济沧海")
        slogan_layout.addRow("主页面标语：", self.slogan_zh_edit)
        
        slogan_group.setLayout(slogan_layout)
        layout.addWidget(slogan_group)
        
        about_group = QGroupBox("关于页面信息")
        about_group.setFont(QFont('Microsoft YaHei', 12, QFont.Bold))
        about_layout = QFormLayout()
        
        self.author_edit = QLineEdit()
        self.author_edit.setPlaceholderText("输入作者名称，例如：DeZai")
        about_layout.addRow("作者：", self.author_edit)
        
        self.qq_edit = QLineEdit()
        self.qq_edit.setPlaceholderText("输入联系方式（可选）")
        about_layout.addRow("联系方式：", self.qq_edit)
        
        about_group.setLayout(about_layout)
        layout.addWidget(about_group)
        
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        
        reset_btn = QPushButton("恢复默认")
        reset_btn.setStyleSheet("""
            QPushButton {
                background-color: #ff9800;
                color: white;
                padding: 8px 20px;
                border-radius: 5px;
                font-size: 11pt;
            }
            QPushButton:hover {
                background-color: #f57c00;
            }
        """)
        reset_btn.clicked.connect(self.reset_to_default)
        button_layout.addWidget(reset_btn)
        
        cancel_btn = QPushButton("取消")
        cancel_btn.setStyleSheet("""
            QPushButton {
                background-color: #757575;
                color: white;
                padding: 8px 20px;
                border-radius: 5px;
                font-size: 11pt;
            }
            QPushButton:hover {
                background-color: #616161;
            }
        """)
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        save_btn = QPushButton("保存")
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196f3;
                color: white;
                padding: 8px 20px;
                border-radius: 5px;
                font-size: 11pt;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #1976d2;
            }
        """)
        save_btn.clicked.connect(self.save_settings)
        button_layout.addWidget(save_btn)
        
        layout.addLayout(button_layout)
        
        self.setStyleSheet("""
            QDialog {
                background-color: #fafafa;
            }
            QGroupBox {
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 15px;
                background-color: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
            QLineEdit {
                padding: 10px;
                border: 2px solid #e0e0e0;
                border-radius: 5px;
                font-size: 13pt;
                color: #1a1a1a;
                background-color: #ffffff;
            }
            QLineEdit:focus {
                border: 2px solid #2196f3;
            }
            QLabel {
                font-size: 13pt;
                color: #1a1a1a;
                font-weight: bold;
            }
        """)
        
    def load_settings(self):
        config = config_manager.load_config()
        personalization = config.get('personalization', {})
        
        self.slogan_zh_edit.setText(personalization.get('homepage_slogan_zh', '长风破浪会有时，直挂云帆济沧海'))
        self.author_edit.setText(personalization.get('about_author', 'DeZai'))
        self.qq_edit.setText(personalization.get('about_qq', ''))
        
    def save_settings(self):
        slogan_zh = self.slogan_zh_edit.text().strip()
        author = self.author_edit.text().strip()
        qq = self.qq_edit.text().strip()
        
        if not slogan_zh:
            QMessageBox.warning(self, "提示", "主页面标语不能为空！")
            self.slogan_zh_edit.setFocus()
            return
            
        if not author:
            QMessageBox.warning(self, "提示", "作者名称不能为空！")
            self.author_edit.setFocus()
            return
            
        if not qq:
            QMessageBox.warning(self, "提示", "QQ号码不能为空！")
            self.qq_edit.setFocus()
            return
        
        try:
            config_manager.set_config_value('personalization.homepage_slogan_zh', slogan_zh)
            config_manager.set_config_value('personalization.homepage_slogan_en', slogan_zh)
            config_manager.set_config_value('personalization.about_author', author)
            config_manager.set_config_value('personalization.about_qq', qq)
            
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("提示")
            msg_box.setText("个性化设置已保存！\n\n部分更改需要重启程序才能完全生效。")
            msg_box.setIcon(QMessageBox.Information)
            msg_box.setStandardButtons(QMessageBox.Ok)
            msg_box.setStyleSheet("""
                QMessageBox {
                    background-color: #ffffff;
                }
                QMessageBox QLabel {
                    min-width: 400px;
                    min-height: 100px;
                    color: #1a1a1a;
                    font-size: 16pt;
                    font-weight: bold;
                    background-color: #ffffff;
                    padding: 20px;
                }
                QMessageBox QPushButton {
                    background-color: #2196f3;
                    color: white;
                    border: none;
                    border-radius: 6px;
                    padding: 10px 30px;
                    font-weight: bold;
                    font-size: 13pt;
                    min-width: 100px;
                    min-height: 35px;
                }
                QMessageBox QPushButton:hover {
                    background-color: #1976d2;
                }
            """)
            msg_box.exec_()
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存设置失败：{str(e)}")
            
    def reset_to_default(self):
        reply = QMessageBox.question(
            self, 
            "确认", 
            "确定要恢复默认设置吗？\n这将清除您的自定义内容。",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            self.slogan_zh_edit.setText('长风破浪会有时，直挂云帆济沧海')
            self.author_edit.setText('DeZai')
            self.qq_edit.setText('')

