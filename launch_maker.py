#!/usr/bin/env python3
"""
Multi-Command Subprocess GUI Manager with ROS Integration
A PyQt6-based application for managing multiple terminal commands and subprocesses
"""

import sys
import subprocess
import os
import signal
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                            QHBoxLayout, QPushButton, QLineEdit, QTextEdit, 
                            QScrollArea, QFrame, QLabel, QSplitter, QTabWidget,
                            QMessageBox, QComboBox, QCheckBox, QSpinBox)
from PyQt6.QtCore import QThread, pyqtSignal, QTimer, Qt, QSize
from PyQt6.QtGui import QIcon, QFont, QPalette, QColor
import threading
import time
import json

class ConsoleWidget(QWidget):
    """Console widget for displaying all command outputs"""
    def __init__(self):
        super().__init__()
        self.setupUI()
        self.command_outputs = {}  # Store outputs for each command
        
    def setupUI(self):
        layout = QVBoxLayout()
        
        # Control buttons
        button_layout = QHBoxLayout()
        
        clear_button = QPushButton("Clear All")
        clear_button.clicked.connect(self.clear_console)
        clear_button.setStyleSheet("background-color: #FF9800; color: white; padding: 8px;")
        
        save_button = QPushButton("Save All Logs")
        save_button.clicked.connect(self.save_all_logs)
        save_button.setStyleSheet("background-color: #2196F3; color: white; padding: 8px;")
        
        button_layout.addWidget(clear_button)
        button_layout.addWidget(save_button)
        button_layout.addStretch()
        
        # Scrollable console area
        self.scroll_area = QScrollArea()
        self.scroll_widget = QWidget()
        self.scroll_layout = QVBoxLayout()
        self.scroll_widget.setLayout(self.scroll_layout)
        self.scroll_area.setWidget(self.scroll_widget)
        self.scroll_area.setWidgetResizable(True)
        
        # Main console output
        self.console_output = QTextEdit()
        self.console_output.setReadOnly(True)
        self.console_output.setFont(QFont("Courier", 9))
        self.console_output.setStyleSheet("background-color: #000; color: #00ff00; padding: 10px;")
        
        self.scroll_layout.addWidget(self.console_output)
        
        layout.addLayout(button_layout)
        layout.addWidget(self.scroll_area)
        
        self.setLayout(layout)
    
    def append_output(self, command_id, command_text, output):
        """Append output from a specific command"""
        timestamp = time.strftime("%H:%M:%S")
        formatted_output = f"[{timestamp}] [{command_text[:30]}...] {output}"
        
        self.console_output.append(formatted_output)
        
        # Store in command outputs
        if command_id not in self.command_outputs:
            self.command_outputs[command_id] = []
        self.command_outputs[command_id].append(formatted_output)
        
        # Auto-scroll to bottom
        cursor = self.console_output.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.console_output.setTextCursor(cursor)
    
    def clear_console(self):
        """Clear console output"""
        self.console_output.clear()
        self.command_outputs.clear()
    
    def save_all_logs(self):
        """Save all console logs to file"""
        try:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            filename = f"all_console_logs_{timestamp}.txt"
            with open(filename, 'w') as f:
                f.write("All Command Console Logs\n")
                f.write(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 50 + "\n\n")
                f.write(self.console_output.toPlainText())
            
            QMessageBox.information(self, "Success", f"All logs saved to {filename}")
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to save logs: {str(e)}")

class ProcessThread(QThread):
    """Thread for running subprocess commands"""
    output_signal = pyqtSignal(str, str)  # command_id, output
    finished_signal = pyqtSignal(str)     # command_id
    error_signal = pyqtSignal(str, str)   # command_id, error
    
    def __init__(self, command_id, command, working_dir=None):
        super().__init__()
        self.command_id = command_id
        self.command = command
        self.working_dir = working_dir or os.getcwd()
        self.process = None
        self.running = False
        
    def run(self):
        try:
            self.running = True
            # Use bash login shell to properly load all environment
            full_command = f"bash -l -c '{self.command}'"
            
            # Get the current environment and ensure ROS is properly set up
            env = os.environ.copy()
            
            self.process = subprocess.Popen(
                full_command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1,
                cwd=self.working_dir,
                env=env,
                preexec_fn=os.setsid  # Create new process group
            )
            
            # Read output line by line
            for line in iter(self.process.stdout.readline, ''):
                if not self.running:
                    break
                self.output_signal.emit(self.command_id, line.rstrip())
            
            self.process.wait()
            if self.running:
                self.finished_signal.emit(self.command_id)
                
        except Exception as e:
            self.error_signal.emit(self.command_id, str(e))
        finally:
            self.running = False
    
    def stop(self):
        self.running = False
        if self.process:
            try:
                # Kill entire process group
                os.killpg(os.getpgid(self.process.pid), signal.SIGTERM)
                self.process.wait(timeout=3)
            except (subprocess.TimeoutExpired, ProcessLookupError):
                try:
                    os.killpg(os.getpgid(self.process.pid), signal.SIGKILL)
                except ProcessLookupError:
                    pass

class CommandWidget(QFrame):
    """Widget for individual command management"""
    remove_requested = pyqtSignal(object)
    console_output = pyqtSignal(str, str, str)  # command_id, command_text, output
    
    def __init__(self, command="", command_id=None, working_dir=""):
        super().__init__()
        self.command_id = command_id or str(time.time())
        self.process_thread = None
        self.is_running = False
        
        self.setupUI()
        self.command_input.setText(command)
        if working_dir:
            self.dir_input.setText(working_dir)
        
    def setupUI(self):
        self.setFrameStyle(QFrame.Shape.Box)
        self.setLineWidth(1)
        
        layout = QVBoxLayout()
        
        # Top row - command input and controls
        top_layout = QHBoxLayout()
        
        self.command_input = QLineEdit()
        self.command_input.setPlaceholderText("Enter command here...")
        
        self.play_button = QPushButton("▶")
        self.play_button.setFixedSize(QSize(40, 30))
        self.play_button.clicked.connect(self.toggle_command)
        self.play_button.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
        
        self.remove_button = QPushButton("✕")
        self.remove_button.setFixedSize(QSize(30, 30))
        self.remove_button.clicked.connect(lambda: self.remove_requested.emit(self))
        self.remove_button.setStyleSheet("background-color: #f44336; color: white; font-weight: bold;")
        
        # Working directory selector
        self.dir_input = QLineEdit()
        self.dir_input.setText(os.getcwd())
        self.dir_input.setPlaceholderText("Working directory...")
        
        top_layout.addWidget(QLabel("Cmd:"))
        top_layout.addWidget(self.command_input, 3)
        top_layout.addWidget(QLabel("Dir:"))
        top_layout.addWidget(self.dir_input, 1)
        top_layout.addWidget(self.play_button)
        top_layout.addWidget(self.remove_button)
        
        # Output area
        self.output_area = QTextEdit()
        self.output_area.setMaximumHeight(150)
        self.output_area.setReadOnly(True)
        self.output_area.setFont(QFont("Courier", 9))
        self.output_area.setStyleSheet("background-color: #1e1e1e; color: #ffffff;")
        
        layout.addLayout(top_layout)
        layout.addWidget(self.output_area)
        
        self.setLayout(layout)
    
    def get_config(self):
        """Get command configuration for saving"""
        return {
            'command': self.command_input.text(),
            'working_dir': self.dir_input.text(),
            'command_id': self.command_id
        }
    
    def toggle_command(self):
        if self.is_running:
            self.stop_command()
        else:
            self.start_command()
    
    def start_command(self):
        command = self.command_input.text().strip()
        if not command:
            return
            
        working_dir = self.dir_input.text().strip() or os.getcwd()
        
        self.output_area.clear()
        self.output_area.append(f"Starting: {command}")
        self.output_area.append(f"Working directory: {working_dir}")
        self.output_area.append("-" * 50)
        
        self.process_thread = ProcessThread(self.command_id, command, working_dir)
        self.process_thread.output_signal.connect(self.append_output)
        self.process_thread.finished_signal.connect(self.on_finished)
        self.process_thread.error_signal.connect(self.on_error)
        
        self.process_thread.start()
        self.is_running = True
        self.play_button.setText("⏹")
        self.play_button.setStyleSheet("background-color: #f44336; color: white; font-weight: bold;")
        
    def stop_command(self):
        if self.process_thread and self.is_running:
            self.process_thread.stop()
            self.process_thread.wait(3000)  # Wait up to 3 seconds
        
        self.is_running = False
        self.play_button.setText("▶")
        self.play_button.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
        self.output_area.append("\n--- Process stopped ---")
    
    def append_output(self, command_id, output):
        if command_id == self.command_id:
            self.output_area.append(output)
            # Send to console tab
            command_text = self.command_input.text() or "Empty Command"
            self.console_output.emit(command_id, command_text, output)
            # Auto-scroll to bottom
            cursor = self.output_area.textCursor()
            cursor.movePosition(cursor.MoveOperation.End)
            self.output_area.setTextCursor(cursor)
    
    def on_finished(self, command_id):
        if command_id == self.command_id:
            self.is_running = False
            self.play_button.setText("▶")
            self.play_button.setStyleSheet("background-color: #4CAF50; color: white; font-weight: bold;")
            self.output_area.append("\n--- Process finished ---")
    
    def on_error(self, command_id, error):
        if command_id == self.command_id:
            self.output_area.append(f"\nERROR: {error}")
            self.on_finished(command_id)

class ROSTopicWidget(QWidget):
    """Widget for ROS topic management"""
    def __init__(self):
        super().__init__()
        self.setupUI()
        self.refresh_topics()
        
    def setupUI(self):
        layout = QVBoxLayout()
        
        # Refresh button
        refresh_button = QPushButton("🔄 Refresh ROS Topics")
        refresh_button.clicked.connect(self.refresh_topics)
        refresh_button.setStyleSheet("background-color: #2196F3; color: white; padding: 10px;")
        
        # Topics list
        self.topics_area = QTextEdit()
        self.topics_area.setReadOnly(True)
        self.topics_area.setFont(QFont("Courier", 9))
        
        layout.addWidget(refresh_button)
        layout.addWidget(QLabel("Available ROS Topics:"))
        layout.addWidget(self.topics_area)
        
        self.setLayout(layout)
    
    def refresh_topics(self):
        try:
            # Run ros2 topic list command
            result = subprocess.run(
                "bash -c 'source ~/.bashrc && ros2 topic list'",
                shell=True,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                topics = result.stdout.strip()
                self.topics_area.setPlainText(topics)
            else:
                self.topics_area.setPlainText(f"Error: {result.stderr}")
                
        except subprocess.TimeoutExpired:
            self.topics_area.setPlainText("Timeout: ROS2 not responding")
        except Exception as e:
            self.topics_area.setPlainText(f"Error: {str(e)}")

class PresetCommandsWidget(QWidget):
    """Widget for managing preset commands"""
    command_selected = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.presets = {
            "ROS2 Core": "ros2 daemon start",
            "RViz2": "rviz2",
            "Gazebo": "gazebo",
            "RQT": "rqt",
            "Colcon Build": "colcon build",
            "Colcon Build Symlink": "colcon build --symlink-install",
            "List Topics": "ros2 topic list",
            "List Nodes": "ros2 node list",
            "TF Tree": "ros2 run tf2_tools view_frames",
            "Robot State Publisher": "ros2 run robot_state_publisher robot_state_publisher",
        }
        self.setupUI()
        
    def setupUI(self):
        layout = QVBoxLayout()
        
        layout.addWidget(QLabel("Quick Commands:"))
        
        # Colcon build special button
        colcon_button = QPushButton("🔨 Colcon Build")
        colcon_button.clicked.connect(lambda: self.command_selected.emit("colcon build --symlink-install"))
        colcon_button.setStyleSheet("background-color: #4CAF50; color: white; padding: 10px; font-weight: bold;")
        layout.addWidget(colcon_button)
        
        # RViz2 special button
        rviz_button = QPushButton("🚀 Launch RViz2")
        rviz_button.clicked.connect(lambda: self.command_selected.emit("rviz2"))
        rviz_button.setStyleSheet("background-color: #FF9800; color: white; padding: 10px; font-weight: bold;")
        layout.addWidget(rviz_button)
        
        # Other preset commands
        for name, command in self.presets.items():
            if name not in ["RViz2", "Colcon Build", "Colcon Build Symlink"]:  # Skip special buttons
                button = QPushButton(name)
                button.clicked.connect(lambda checked, cmd=command: self.command_selected.emit(cmd))
                button.setStyleSheet("padding: 5px; margin: 2px;")
                layout.addWidget(button)
        
        layout.addStretch()
        self.setLayout(layout)

class MainWindow(QMainWindow):
    """Main application window"""
    def __init__(self):
        super().__init__()
        self.command_widgets = []
        self.config_file = "command_history.json"
        self.console_widget = None
        self.setupUI()
        self.setWindowTitle("Multi-Command Subprocess Manager")
        self.setGeometry(100, 100, 1200, 800)
        self.load_commands()  # Load saved commands
        
    def setupUI(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Create splitter for main layout
        main_splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Left panel for controls and presets
        left_panel = QWidget()
        left_layout = QVBoxLayout()
        
        # Add command button
        add_button = QPushButton("➕ Add New Command")
        add_button.clicked.connect(self.add_command)
        add_button.setStyleSheet("background-color: #4CAF50; color: white; padding: 10px; font-weight: bold;")
        
        # Batch controls
        batch_layout = QHBoxLayout()
        start_all_button = QPushButton("▶ Start All")
        start_all_button.clicked.connect(self.start_all_commands)
        start_all_button.setStyleSheet("background-color: #2196F3; color: white; padding: 5px;")
        
        stop_all_button = QPushButton("⏹ Stop All")
        stop_all_button.clicked.connect(self.stop_all_commands)
        stop_all_button.setStyleSheet("background-color: #f44336; color: white; padding: 5px;")
        
        batch_layout.addWidget(start_all_button)
        batch_layout.addWidget(stop_all_button)
        
        # Source bashrc button
        source_button = QPushButton("📁 Source ~/.bashrc")
        source_button.clicked.connect(self.source_bashrc)
        source_button.setStyleSheet("background-color: #9C27B0; color: white; padding: 5px;")
        
        left_layout.addWidget(add_button)
        left_layout.addLayout(batch_layout)
        left_layout.addWidget(source_button)
        
        # Preset commands
        preset_widget = PresetCommandsWidget()
        preset_widget.command_selected.connect(self.add_preset_command)
        left_layout.addWidget(preset_widget)
        
        left_panel.setLayout(left_layout)
        left_panel.setMaximumWidth(300)
        
        # Right panel with tabs
        right_panel = QTabWidget()
        
        # Commands tab
        commands_tab = QWidget()
        commands_layout = QVBoxLayout()
        
        # Scroll area for commands
        self.scroll_area = QScrollArea()
        self.scroll_widget = QWidget()
        self.scroll_layout = QVBoxLayout()
        self.scroll_widget.setLayout(self.scroll_layout)
        self.scroll_area.setWidget(self.scroll_widget)
        self.scroll_area.setWidgetResizable(True)
        
        commands_layout.addWidget(self.scroll_area)
        commands_tab.setLayout(commands_layout)
        
        # ROS Topics tab
        ros_widget = ROSTopicWidget()
        
        # Console tab
        self.console_widget = ConsoleWidget()
        
        right_panel.addTab(commands_tab, "Commands")
        right_panel.addTab(ros_widget, "ROS Topics")
        right_panel.addTab(self.console_widget, "Console")
        
        # Add panels to splitter
        main_splitter.addWidget(left_panel)
        main_splitter.addWidget(right_panel)
        main_splitter.setSizes([300, 900])
        
        # Main layout
        main_layout = QHBoxLayout()
        main_layout.addWidget(main_splitter)
        central_widget.setLayout(main_layout)
    
    def load_commands(self):
        """Load commands from JSON file"""
        try:
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    commands_data = json.load(f)
                
                # Clear existing commands first
                for widget in self.command_widgets[:]:
                    self.remove_command(widget)
                
                # Load saved commands
                for cmd_data in commands_data:
                    widget = CommandWidget(
                        command=cmd_data.get('command', ''),
                        command_id=cmd_data.get('command_id'),
                        working_dir=cmd_data.get('working_dir', '')
                    )
                    widget.remove_requested.connect(self.remove_command)
                    widget.console_output.connect(self.console_widget.append_output)
                    self.command_widgets.append(widget)
                    self.scroll_layout.addWidget(widget)
                
                # If no commands were loaded, add one empty command
                if not self.command_widgets:
                    self.add_command()
            else:
                # Add initial command widget if no config file exists
                self.add_command()
        except Exception as e:
            print(f"Error loading commands: {e}")
            # Add initial command widget if loading fails
            if not self.command_widgets:
                self.add_command()
    
    def save_commands(self):
        """Save current commands to JSON file"""
        try:
            commands_data = []
            for widget in self.command_widgets:
                config = widget.get_config()
                # Only save if command is not empty
                if config['command'].strip():
                    commands_data.append(config)
            
            with open(self.config_file, 'w') as f:
                json.dump(commands_data, f, indent=2)
        except Exception as e:
            print(f"Error saving commands: {e}")
    
    def add_command(self, command=""):
        # Handle case where command might be a boolean from button signal
        if isinstance(command, bool):
            command = ""
        widget = CommandWidget(command)
        widget.remove_requested.connect(self.remove_command)
        widget.console_output.connect(self.console_widget.append_output)
        self.command_widgets.append(widget)
        self.scroll_layout.addWidget(widget)
        # Auto-save when adding new command
        self.save_commands()
        return widget
    
    def add_preset_command(self, command):
        widget = self.add_command(command)
        # Auto-focus the new command
        widget.command_input.setFocus()
    
    def remove_command(self, widget):
        if len(self.command_widgets) > 1:  # Keep at least one command
            widget.stop_command()
            self.command_widgets.remove(widget)
            self.scroll_layout.removeWidget(widget)
            widget.deleteLater()
            # Auto-save when removing command
            self.save_commands()
    
    def start_all_commands(self):
        for widget in self.command_widgets:
            if not widget.is_running:
                widget.start_command()
    
    def stop_all_commands(self):
        for widget in self.command_widgets:
            if widget.is_running:
                widget.stop_command()
    
    def source_bashrc(self):
        try:
            # Add a temporary command to source bashrc
            widget = self.add_command("echo 'Bashrc sourced successfully'")
            widget.start_command()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"Failed to source bashrc: {str(e)}")
    
    def closeEvent(self, event):
        """Clean up when closing the application"""
        # Save commands before closing
        self.save_commands()
        
        self.stop_all_commands()
        # Wait a bit for processes to stop
        QApplication.processEvents()
        time.sleep(1)
        event.accept()

def main():
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyle('Fusion')
    
    # Dark theme
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(53, 53, 53))
    palette.setColor(QPalette.ColorRole.WindowText, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Base, QColor(25, 25, 25))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(53, 53, 53))
    palette.setColor(QPalette.ColorRole.ToolTipBase, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.ToolTipText, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Text, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.Button, QColor(53, 53, 53))
    palette.setColor(QPalette.ColorRole.ButtonText, Qt.GlobalColor.white)
    palette.setColor(QPalette.ColorRole.BrightText, Qt.GlobalColor.red)
    palette.setColor(QPalette.ColorRole.Link, QColor(42, 130, 218))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
    palette.setColor(QPalette.ColorRole.HighlightedText, Qt.GlobalColor.black)
    app.setPalette(palette)
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == '__main__':
    main()