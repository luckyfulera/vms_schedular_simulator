from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox, QSpinBox, QGroupBox, QGridLayout, QScrollArea, QFrame, QMessageBox, QStackedWidget, QProgressBar, QSizePolicy
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer, QPropertyAnimation
from PyQt5.QtGui import QFont, QColor, QPalette
import sys
import random
import time
from threading import Thread
from pathlib import Path
import psutil
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
import numpy as np

# Add the project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

from src.models.vm import VM
from src.models.host import Host
from src.models.workload_generator import WorkloadGenerator
from src.models.metrics import MetricsCollector
from src.schedulers.scheduler import get_scheduler

class PerformanceMonitor:
    def __init__(self):
        self.vm_allocation_history = []
        self.host_utilization_history = []
        self.vm_migration_history = []
        self.energy_consumption_history = []
        self.max_history = 100
        
    def update_allocation(self, success):
        self.vm_allocation_history.append(1 if success else 0)
        if len(self.vm_allocation_history) > self.max_history:
            self.vm_allocation_history.pop(0)
    
    def update_host_utilization(self, hosts):
        """Update host utilization history with current values"""
        utilizations = []
        for host in hosts:
            cpu_util, mem_util = host.get_utilization()
            utilizations.append([cpu_util, mem_util])  # Store as list of [cpu, mem] pairs
        self.host_utilization_history.append(utilizations)
        if len(self.host_utilization_history) > self.max_history:
            self.host_utilization_history.pop(0)
    
    def add_migration(self, vm_id, from_host, to_host):
        self.vm_migration_history.append((time.time(), vm_id, from_host, to_host))
        if len(self.vm_migration_history) > self.max_history:
            self.vm_migration_history.pop(0)
            
    def update_energy_consumption(self, hosts, time_elapsed):
        total_energy = sum(host.calculate_energy_consumption(time_elapsed) for host in hosts)
        self.energy_consumption_history.append(total_energy)
        if len(self.energy_consumption_history) > self.max_history:
            self.energy_consumption_history.pop(0)

class ResourceMonitor:
    def __init__(self):
        self.cpu_history = []
        self.memory_history = []
        self.max_history = 50
        
    def update(self):
        cpu_percent = psutil.cpu_percent()
        memory_percent = psutil.virtual_memory().percent
        
        self.cpu_history.append(cpu_percent)
        self.memory_history.append(memory_percent)
        
        if len(self.cpu_history) > self.max_history:
            self.cpu_history.pop(0)
            self.memory_history.pop(0)
        
        return cpu_percent, memory_percent

# --- PyQt5 Main GUI ---
class VMSchedulerGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("VM Scheduler Simulator - Modern Edition")
        self.setGeometry(100, 100, 1400, 900)
        self.setStyleSheet("background-color: #232946; color: #eebbc3;")

        # --- Stacked widget for pages ---
        self.stacked_widget = QStackedWidget()
        self.setCentralWidget(self.stacked_widget)

        # --- Main simulation page ---
        self.simulation_page = QWidget()
        simulation_layout = QVBoxLayout()
        self.simulation_page.setLayout(simulation_layout)
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout()
        scroll_content.setLayout(scroll_layout)
        scroll_area.setWidget(scroll_content)
        simulation_layout.addWidget(scroll_area)

        # Title
        title = QLabel("VM Scheduler Simulator")
        title.setFont(QFont("Arial", 32, QFont.Bold))
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("color: #FFFFFF; background: #232946; padding: 30px; border-radius: 12px;")
        scroll_layout.addWidget(title)
        scroll_layout.addSpacing(18)

        # Control Panel Section
        control_header = QLabel("Control Panel")
        control_header.setFont(QFont("Arial", 18, QFont.Bold))
        control_header.setStyleSheet("color: #00adb5; padding: 8px;")
        scroll_layout.addWidget(control_header)
        control_group = QGroupBox()
        control_group.setStyleSheet("QGroupBox { background: #232946; color: #FFFFFF; border-radius: 8px; font-size: 16px; padding: 10px; }")
        control_layout = QHBoxLayout()
        control_group.setLayout(control_layout)
        scroll_layout.addWidget(control_group)
        scroll_layout.addSpacing(10)
        # Host count
        host_label = QLabel("Number of Hosts:")
        host_label.setToolTip("Set the number of physical hosts in the simulation.")
        control_layout.addWidget(host_label)
        self.host_count = QSpinBox()
        self.host_count.setRange(1, 10)
        self.host_count.setValue(2)
        self.host_count.setStyleSheet("background: #FFFFFF; color: #232946; font-weight: bold;")
        control_layout.addWidget(self.host_count)

        # VM count
        vm_label = QLabel("Number of VMs:")
        vm_label.setToolTip("Set the number of virtual machines.")
        control_layout.addWidget(vm_label)
        self.vm_count = QSpinBox()
        self.vm_count.setRange(1, 20)
        self.vm_count.setValue(5)
        self.vm_count.setStyleSheet("background: #FFFFFF; color: #232946; font-weight: bold;")
        control_layout.addWidget(self.vm_count)

        # Algorithm selection
        algo_label = QLabel("Algorithm:")
        algo_label.setToolTip("Choose the scheduling algorithm.")
        control_layout.addWidget(algo_label)
        self.algorithm = QComboBox()
        self.algorithms = ["Round Robin", "Best Fit", "Energy Aware", "Priority", "Workload Aware"]
        self.algorithm.addItems(self.algorithms)
        self.algorithm.setStyleSheet("background: #FFFFFF; color: #232946; font-weight: bold;")
        control_layout.addWidget(self.algorithm)

        # Workload type selection
        workload_label = QLabel("Workload Type:")
        workload_label.setToolTip("Select the type of workload for VMs.")
        control_layout.addWidget(workload_label)
        self.workload_type = QComboBox()
        self.workload_types = ["Normal", "CPU Intensive", "Memory Intensive", "Bursty"]
        self.workload_type.addItems(self.workload_types)
        self.workload_type.setStyleSheet("background: #FFFFFF; color: #232946; font-weight: bold;")
        control_layout.addWidget(self.workload_type)

        # Start/Stop buttons
        self.start_button = QPushButton("Start Simulation")
        self.start_button.setStyleSheet("background: #00adb5; color: #FFFFFF; font-weight: bold; padding: 8px 16px; border-radius: 6px;")
        self.stop_button = QPushButton("Stop")
        self.stop_button.setStyleSheet("background: #f76e6e; color: #FFFFFF; font-weight: bold; padding: 8px 16px; border-radius: 6px;")
        self.stop_button.setEnabled(False)
        control_layout.addWidget(self.start_button)
        control_layout.addWidget(self.stop_button)
        # Divider
        divider1 = QFrame()
        divider1.setFrameShape(QFrame.HLine)
        divider1.setFrameShadow(QFrame.Sunken)
        divider1.setStyleSheet("color: #393e46; background: #393e46; min-height: 2px;")
        scroll_layout.addWidget(divider1)
        scroll_layout.addSpacing(10)

        # Status label
        self.status_label = QLabel("Ready")
        self.status_label.setFont(QFont("Arial", 16, QFont.Bold))
        self.status_label.setStyleSheet("color: #00FFDD; background: #232946; padding: 12px; border-radius: 8px;")
        scroll_layout.addWidget(self.status_label)
        scroll_layout.addSpacing(10)

        # Resource Distribution Section
        resource_header = QLabel("Resource Distribution Overview")
        resource_header.setFont(QFont("Arial", 18, QFont.Bold))
        resource_header.setStyleSheet("color: #00adb5; padding: 8px;")
        scroll_layout.addWidget(resource_header)
        resource_group = QGroupBox()
        resource_group.setStyleSheet("QGroupBox { background: #232946; color: #FFFFFF; border-radius: 8px; font-size: 16px; padding: 10px; }")
        resource_layout = QVBoxLayout()
        resource_group.setLayout(resource_layout)
        scroll_layout.addWidget(resource_group)
        self.setup_resource_distribution_graph(resource_layout)
        scroll_layout.addSpacing(10)
        divider2 = QFrame()
        divider2.setFrameShape(QFrame.HLine)
        divider2.setFrameShadow(QFrame.Sunken)
        divider2.setStyleSheet("color: #393e46; background: #393e46; min-height: 2px;")
        scroll_layout.addWidget(divider2)
        scroll_layout.addSpacing(10)

        # Host Visualization Section
        vis_header = QLabel("Host Visualization")
        vis_header.setFont(QFont("Arial", 18, QFont.Bold))
        vis_header.setStyleSheet("color: #00adb5; padding: 8px;")
        scroll_layout.addWidget(vis_header)
        vis_group = QGroupBox()
        vis_group.setStyleSheet("QGroupBox { background: #232946; color: #FFFFFF; border-radius: 8px; font-size: 16px; padding: 10px; }")
        vis_layout = QVBoxLayout()
        vis_group.setLayout(vis_layout)
        scroll_layout.addWidget(vis_group)
        self.vis_label = QLabel("[Host Visualization Area]")
        self.vis_label.setFont(QFont("Arial", 13))
        self.vis_label.setAlignment(Qt.AlignCenter)
        self.vis_label.setStyleSheet("background: #FFFFFF; color: #232946; border-radius: 6px; padding: 24px;")
        vis_layout.addWidget(self.vis_label)
        scroll_layout.addSpacing(10)
        divider3 = QFrame()
        divider3.setFrameShape(QFrame.HLine)
        divider3.setFrameShadow(QFrame.Sunken)
        divider3.setStyleSheet("color: #393e46; background: #393e46; min-height: 2px;")
        scroll_layout.addWidget(divider3)
        scroll_layout.addSpacing(10)

        # Performance Graphs Section
        graphs_header = QLabel("Performance Graphs")
        graphs_header.setFont(QFont("Arial", 18, QFont.Bold))
        graphs_header.setStyleSheet("color: #00adb5; padding: 8px;")
        scroll_layout.addWidget(graphs_header)
        graphs_group = QGroupBox()
        graphs_group.setStyleSheet("QGroupBox { background: #232946; color: #FFFFFF; border-radius: 8px; font-size: 16px; padding: 10px; }")
        graphs_layout = QVBoxLayout()
        graphs_group.setLayout(graphs_layout)
        scroll_layout.addWidget(graphs_group)
        self.setup_graphs(graphs_layout)
        scroll_layout.addSpacing(10)
        divider4 = QFrame()
        divider4.setFrameShape(QFrame.HLine)
        divider4.setFrameShadow(QFrame.Sunken)
        divider4.setStyleSheet("color: #393e46; background: #393e46; min-height: 2px;")
        scroll_layout.addWidget(divider4)
        scroll_layout.addSpacing(10)

        # Performance Metrics Section
        metrics_header = QLabel("Performance Metrics")
        metrics_header.setFont(QFont("Arial", 18, QFont.Bold))
        metrics_header.setStyleSheet("color: #00adb5; padding: 8px;")
        scroll_layout.addWidget(metrics_header)
        metrics_group = QGroupBox()
        metrics_group.setStyleSheet("QGroupBox { background: #232946; color: #FFFFFF; border-radius: 8px; font-size: 16px; padding: 10px; }")
        metrics_layout = QHBoxLayout()
        metrics_group.setLayout(metrics_layout)
        scroll_layout.addWidget(metrics_group)
        self.metrics_labels = {}
        metrics = [
            ("CPU Utilization", "#00adb5"),
            ("Memory Utilization", "#f76e6e"),
            ("Fairness Index", "#f4eeff"),
            ("Average Latency", "#eebbc3"),
            ("Energy Efficiency", "#393e46"),
            ("Memory Usage Distribution", "#232946")
        ]
        for label, color in metrics:
            l = QLabel(f"{label}: --")
            l.setFont(QFont("Arial", 13, QFont.Bold))
            l.setStyleSheet(f"color: #FFFFFF; background: #232946; padding: 10px; border-radius: 6px;")
            metrics_layout.addWidget(l)
            self.metrics_labels[label] = l
        scroll_layout.addSpacing(18)
        # Navigation button to go to results (initially hidden)
        self.goto_results_btn = QPushButton("Go to Results")
        self.goto_results_btn.setStyleSheet("background: #00adb5; color: #FFFFFF; font-weight: bold; padding: 10px 20px; border-radius: 8px;")
        self.goto_results_btn.setVisible(False)
        self.goto_results_btn.clicked.connect(self.show_working_page)
        scroll_layout.addWidget(self.goto_results_btn)
        self.stacked_widget.addWidget(self.simulation_page)

        # --- Working page (progress/status) ---
        self.working_page = QWidget()
        working_layout = QVBoxLayout()
        self.working_page.setLayout(working_layout)
        working_label = QLabel("Simulation in Progress...")
        working_label.setFont(QFont("Arial", 22, QFont.Bold))
        working_label.setAlignment(Qt.AlignCenter)
        working_label.setStyleSheet("color: #FFFFFF; background: #232946; padding: 20px; border-radius: 10px;")
        working_layout.addWidget(working_label)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("QProgressBar {color: #232946; background: #FFFFFF; border-radius: 6px;} QProgressBar::chunk {background: #00adb5;}")
        working_layout.addWidget(self.progress_bar)
        self.working_status = QLabel("Initializing...")
        self.working_status.setFont(QFont("Arial", 14, QFont.Bold))
        self.working_status.setAlignment(Qt.AlignCenter)
        self.working_status.setStyleSheet("color: #00FFDD; background: #232946; padding: 8px; border-radius: 6px;")
        working_layout.addWidget(self.working_status)
        self.goto_output_btn = QPushButton("Go to Output")
        self.goto_output_btn.setStyleSheet("background: #00adb5; color: #FFFFFF; font-weight: bold; padding: 8px 16px; border-radius: 6px;")
        self.goto_output_btn.clicked.connect(self.show_output_page)
        self.goto_output_btn.setVisible(False)
        working_layout.addWidget(self.goto_output_btn)
        self.stacked_widget.addWidget(self.working_page)

        # --- Output/results page ---
        self.output_page = QWidget()
        output_layout = QVBoxLayout()
        self.output_page.setLayout(output_layout)
        output_label = QLabel("Simulation Output / Results")
        output_label.setFont(QFont("Arial", 22, QFont.Bold))
        output_label.setAlignment(Qt.AlignCenter)
        output_label.setStyleSheet("color: #FFFFFF; background: #232946; padding: 20px; border-radius: 10px;")
        output_layout.addWidget(output_label)
        # Output summary text
        self.output_text = QLabel("")
        self.output_text.setStyleSheet("color: #FFFFFF; background: #232946; padding: 20px; border-radius: 10px;")
        self.output_text.setWordWrap(True)
        output_layout.addWidget(self.output_text)
        # Output summary graphs
        self.output_fig, (self.output_ax1, self.output_ax2) = plt.subplots(1, 2, figsize=(12, 4))
        self.output_fig.subplots_adjust(wspace=0.3, left=0.05, right=0.95)
        self.output_canvas = FigureCanvas(self.output_fig)
        output_layout.addWidget(self.output_canvas)
        # Back button
        self.back_btn = QPushButton("Back to Simulation")
        self.back_btn.setStyleSheet("background: #f76e6e; color: #FFFFFF; font-weight: bold; padding: 8px 16px; border-radius: 6px;")
        self.back_btn.clicked.connect(self.show_simulation_page)
        output_layout.addWidget(self.back_btn)
        self.stacked_widget.addWidget(self.output_page)

        # --- Animation for transitions ---
        self.fade_anim = QPropertyAnimation(self.stacked_widget, b"windowOpacity")
        self.fade_anim.setDuration(400)

        # --- Simulation State ---
        self.is_running = False
        self.simulation_timer = QTimer(self)
        self.simulation_timer.timeout.connect(self.simulation_step)
        self.simulation_interval = 500  # ms
        self.iteration = 0
        self.vm_id_counter = 0
        self.hosts = []
        self.vms = []
        self.scheduler = None
        self.workload_generator = WorkloadGenerator()
        self.metrics_collector = MetricsCollector()
        self.performance_monitor = PerformanceMonitor()
        self.resource_monitor = ResourceMonitor()

        # Connect buttons to simulation logic
        self.start_button.clicked.connect(self.start_simulation)
        self.stop_button.clicked.connect(self.stop_simulation)

    def setup_resource_distribution_graph(self, layout):
        self.dist_fig, (self.dist_ax1, self.dist_ax2) = plt.subplots(1, 2, figsize=(12, 5), dpi=120)
        self.dist_fig.subplots_adjust(wspace=0.3, left=0.08, right=0.92, top=0.85, bottom=0.18)
        self.dist_ax1.set_title('CPU Distribution', fontsize=16, fontweight='bold')
        self.dist_ax2.set_title('Memory Distribution', fontsize=16, fontweight='bold')
        self.dist_canvas = FigureCanvas(self.dist_fig)
        self.dist_canvas.setMinimumHeight(380)
        self.dist_canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.dist_canvas)
        layout.addSpacing(18)
        layout.setContentsMargins(10, 10, 10, 10)

    def setup_graphs(self, layout):
        self.fig, ((self.ax1, self.ax2), (self.ax3, self.ax4)) = plt.subplots(2, 2, figsize=(13, 10), dpi=120)
        self.fig.subplots_adjust(hspace=0.5, wspace=0.3, left=0.08, right=0.95, top=0.92, bottom=0.10)
        self.ax1.set_title('VM Allocation Success Rate', pad=20, fontsize=15)
        self.ax2.set_title('Host Resource Utilization', pad=20, fontsize=15)
        self.ax3.set_title('VM Migrations Over Time', pad=20, fontsize=15)
        self.ax4.set_title('Energy Consumption & Efficiency', pad=20, fontsize=15)
        self.graph_canvas = FigureCanvas(self.fig)
        self.graph_canvas.setMinimumHeight(420)
        self.graph_canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.graph_canvas)
        layout.addSpacing(18)
        layout.setContentsMargins(10, 10, 10, 10)

    def start_simulation(self):
        self.status_label.setText("Simulation running...")
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.is_running = True
        self.initialize_simulation()
        self.simulation_timer.start(self.simulation_interval)
        self.goto_results_btn.setVisible(False)
        self.fade_to_page(self.working_page)

    def stop_simulation(self):
        self.status_label.setText("Simulation stopped.")
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.is_running = False
        self.simulation_timer.stop()
        self.goto_results_btn.setVisible(True)
        self.goto_output_btn.setVisible(True)
        self.fade_to_page(self.working_page)

    def initialize_simulation(self):
        self.hosts = [Host(i, total_memory=32, total_cpu=8) for i in range(self.host_count.value())]
        self.vms = self.workload_generator.generate_workload_batch(
            self.vm_count.value(),
            {self.workload_type.currentText().lower().replace(' ', '_'): 1.0}
        )
        self.scheduler = get_scheduler(self.algorithm.currentText().lower().replace(' ', '_'))
        self.performance_monitor = PerformanceMonitor()
        self.metrics_collector = MetricsCollector()
        self.iteration = 0
        self.vm_id_counter = len(self.vms)
        self.update_all_gui()

    def simulation_step(self):
        if not self.is_running:
            return
        self.iteration += 1
        time_elapsed = self.simulation_interval / 1000.0

        # Allocate VMs
        unallocated_vms = [vm for vm in self.vms if vm.host is None]
        allocation_attempted = False
        allocation_success = False
        for vm in unallocated_vms:
            host = self.scheduler.schedule(vm, self.hosts)
            allocation_attempted = True
            if host:
                success = host.add_vm(vm)
                self.performance_monitor.update_allocation(success)
                self.metrics_collector.record_allocation(success)
                if success:
                    allocation_success = True
                    self.status_label.setText(f"Scheduled VM{vm.vm_id} on Host{host.host_id}")
                else:
                    self.status_label.setText(f"Failed to schedule VM{vm.vm_id} (resources insufficient)")
            else:
                self.performance_monitor.update_allocation(False)
                self.metrics_collector.record_allocation(False)
                self.status_label.setText(f"Failed to schedule VM{vm.vm_id} (no host found)")

        # Add new VMs periodically
        if self.iteration % 10 == 0:
            self.add_new_vm(self.vm_id_counter)
            self.vm_id_counter += 1

        # Update monitoring data
        self.performance_monitor.update_host_utilization(self.hosts)
        self.performance_monitor.update_energy_consumption(self.hosts, time_elapsed)
        self.metrics_collector.record_host_utilization(self.hosts)
        self.metrics_collector.record_energy_consumption(self.hosts)
        self.metrics_collector.record_throughput(len([vm for vm in self.vms if vm.host is not None]))

        # Update GUI
        self.update_all_gui()

        # Stop if all VMs allocated or no progress
        if not unallocated_vms or (allocation_attempted and not allocation_success):
            self.stop_simulation()

        # Update working page progress
        percent = min(100, int((self.iteration / max(1, self.vm_count.value())) * 100))
        self.progress_bar.setValue(percent)
        self.working_status.setText(f"Iteration: {self.iteration} | Unallocated VMs: {len([vm for vm in self.vms if vm.host is None])}")

    def add_new_vm(self, vm_id):
        memory = random.randint(4, 16)
        cpu = random.randint(1, 4)
        new_vm = VM(vm_id, cpu, memory)
        self.vms.append(new_vm)

    def update_all_gui(self):
        self.update_resource_distribution()
        self.update_graphs()
        self.update_metrics_box()
        self.update_host_visualization()

    def update_resource_distribution(self):
        if not self.hosts:
            return
        total_cpu = sum(host.total_cpu for host in self.hosts)
        used_cpu = sum(sum(vm.cpu_required for vm in host.vms) for host in self.hosts)
        free_cpu = total_cpu - used_cpu
        total_mem = sum(host.total_memory for host in self.hosts)
        used_mem = sum(sum(vm.memory_required for vm in host.vms) for host in self.hosts)
        free_mem = total_mem - used_mem
        self.dist_ax1.clear()
        self.dist_ax2.clear()
        self.dist_ax1.set_title('CPU Distribution', fontsize=16, fontweight='bold')
        self.dist_ax2.set_title('Memory Distribution', fontsize=16, fontweight='bold')
        # CPU Pie
        if used_cpu > 0 and free_cpu > 0:
            cpu_data = [used_cpu, free_cpu]
            cpu_labels = [f'Used\n({used_cpu:.1f} cores)', f'Free\n({free_cpu:.1f} cores)']
            cpu_colors = ['#FF6B6B', '#4ECDC4']
            self.dist_ax1.pie(
                cpu_data, labels=cpu_labels, colors=cpu_colors, autopct='%1.1f%%', startangle=90,
                textprops={'fontsize': 13, 'fontweight': 'bold'},
                pctdistance=0.75, labeldistance=1.1
            )
        else:
            self.dist_ax1.text(0.5, 0.5, f"{'All Used' if used_cpu > 0 else 'All Free'}\n{used_cpu if used_cpu > 0 else free_cpu:.1f} cores",
                               fontsize=15, fontweight='bold', ha='center', va='center')
        # Memory Pie
        if used_mem > 0 and free_mem > 0:
            mem_data = [used_mem, free_mem]
            mem_labels = [f'Used\n({used_mem:.1f} GB)', f'Free\n({free_mem:.1f} GB)']
            mem_colors = ['#45B7D1', '#96CEB4']
            self.dist_ax2.pie(
                mem_data, labels=mem_labels, colors=mem_colors, autopct='%1.1f%%', startangle=90,
                textprops={'fontsize': 13, 'fontweight': 'bold'},
                pctdistance=0.75, labeldistance=1.1
            )
        else:
            self.dist_ax2.text(0.5, 0.5, f"{'All Used' if used_mem > 0 else 'All Free'}\n{used_mem if used_mem > 0 else free_mem:.1f} GB",
                               fontsize=15, fontweight='bold', ha='center', va='center')
        self.dist_canvas.draw()

    def update_graphs(self):
        # Allocation success rate graph
        self.ax1.clear()
        if self.performance_monitor.vm_allocation_history:
            x = list(range(len(self.performance_monitor.vm_allocation_history)))
            window_size = min(10, len(self.performance_monitor.vm_allocation_history))
            y = [sum(self.performance_monitor.vm_allocation_history[max(0, i-window_size+1):i+1])/window_size for i in range(len(self.performance_monitor.vm_allocation_history))]
            self.ax1.plot(x, y, 'b-', label='Success Rate', linewidth=2)
            self.ax1.set_ylim(0, 1.1)
            self.ax1.set_xlabel('Time (iterations)', fontsize=13)
            self.ax1.set_ylabel('Success Rate', fontsize=13)
            self.ax1.legend(fontsize=12)
        else:
            self.ax1.text(0.5, 0.5, 'No data yet', fontsize=14, ha='center', va='center')
        self.ax1.grid(True, linestyle='--', alpha=0.7)
        # Host utilization graph
        self.ax2.clear()
        if self.performance_monitor.host_utilization_history:
            self.ax2.set_ylim(0, 100)
            self.ax2.set_xlabel('Time (iterations)', fontsize=13)
            self.ax2.set_ylabel('Utilization (%)', fontsize=13)
            for idx, host_utils in enumerate(zip(*self.performance_monitor.host_utilization_history)):
                cpu = [u[0] for u in host_utils]
                mem = [u[1] for u in host_utils]
                self.ax2.plot(cpu, label=f'Host {idx} CPU', linestyle='-', alpha=0.7)
                self.ax2.plot(mem, label=f'Host {idx} MEM', linestyle='--', alpha=0.7)
            self.ax2.legend(fontsize=11)
        else:
            self.ax2.text(0.5, 0.5, 'No data yet', fontsize=14, ha='center', va='center')
        self.ax2.grid(True, linestyle='--', alpha=0.7)
        # VM migrations graph
        self.ax3.clear()
        if self.performance_monitor.vm_migration_history:
            times = [m[0] for m in self.performance_monitor.vm_migration_history]
            vms = [m[1] for m in self.performance_monitor.vm_migration_history]
            self.ax3.scatter(times, vms, c='#f76e6e', label='Migrations')
            self.ax3.set_xlabel('Time (s)', fontsize=13)
            self.ax3.set_ylabel('VM ID', fontsize=13)
            self.ax3.legend(fontsize=11)
        else:
            self.ax3.text(0.5, 0.5, 'No data yet', fontsize=14, ha='center', va='center')
        self.ax3.grid(True, linestyle='--', alpha=0.7)
        # Energy consumption and efficiency graph
        self.ax4.clear()
        if self.performance_monitor.energy_consumption_history:
            x = list(range(len(self.performance_monitor.energy_consumption_history)))
            energy_data = self.performance_monitor.energy_consumption_history
            self.ax4.plot(x, energy_data, 'g-', label='Energy', linewidth=2)
            self.ax4.set_xlabel('Time (iterations)', fontsize=13)
            self.ax4.set_ylabel('Energy (W)', fontsize=13, color='g')
            total_vms = sum(1 for vm in self.vms if vm.host is not None)
            efficiency_data = [total_vms / max(0.1, e) for e in energy_data]
            ax4_eff = self.ax4.twinx()
            ax4_eff.set_ylabel('Efficiency (VMs/W)', color='b', fontsize=13)
            ax4_eff.plot(x, efficiency_data, 'b--', label='Efficiency', linewidth=1.5)
            self.ax4.legend(loc='upper left', fontsize=11)
        else:
            self.ax4.text(0.5, 0.5, 'No data yet', fontsize=14, ha='center', va='center')
        self.ax4.grid(True, linestyle='--', alpha=0.7)
        self.graph_canvas.draw()

    def update_metrics_box(self):
        summary = self.metrics_collector.get_summary()
        avg_util = summary.get("average_utilization", {})
        cpu_util = avg_util.get(0, 0.0)
        mem_util = avg_util.get(1, 0.0)
        self.metrics_labels["CPU Utilization"].setText(f"CPU Utilization: {cpu_util:.1f}%")
        self.metrics_labels["Memory Utilization"].setText(f"Memory Utilization: {mem_util:.1f}%")
        fairness = summary.get("fairness_index", 1.0)
        self.metrics_labels["Fairness Index"].setText(f"Fairness Index: {fairness:.2f}")
        latency = summary.get("average_waiting_time", 0.0)
        self.metrics_labels["Average Latency"].setText(f"Average Latency: {latency:.2f}")
        efficiency = summary.get("current_throughput", 0.0)
        self.metrics_labels["Energy Efficiency"].setText(f"Energy Efficiency: {efficiency:.2f}")
        mem_dist = [f"H{hid}: {util:.1f}%" for hid, util in avg_util.items()]
        self.metrics_labels["Memory Usage Distribution"].setText(f"Memory Usage Distribution: {mem_dist}")

    def update_host_visualization(self):
        # Simple text-based visualization for now
        vis_text = ""
        for host in self.hosts:
            cpu_util, mem_util = host.get_utilization()
            vis_text += f"<b>Host {host.host_id}</b>: CPU {cpu_util:.1f}%, MEM {mem_util:.1f}%<br>"
            for vm in host.vms:
                vis_text += f"&nbsp;&nbsp;VM {vm.vm_id}: CPU {vm.cpu_required}, MEM {vm.memory_required}<br>"
        if not vis_text:
            vis_text = "No hosts or VMs allocated."
        self.vis_label.setText(vis_text)

    def show_working_page(self):
        self.fade_to_page(self.working_page)

    def show_output_page(self):
        # Prepare output summary
        summary = self.metrics_collector.get_summary()
        output = f"<b>Simulation Results:</b><br>"
        avg_util = summary.get('average_utilization', {})
        output += f"<b>CPU Utilization:</b> {avg_util.get(0, 0.0):.1f}%<br>"
        output += f"<b>Memory Utilization:</b> {avg_util.get(1, 0.0):.1f}%<br>"
        output += f"<b>Fairness Index:</b> {summary.get('fairness_index', 1.0):.2f}<br>"
        output += f"<b>Average Latency:</b> {summary.get('average_waiting_time', 0.0):.2f}<br>"
        output += f"<b>Energy Efficiency:</b> {summary.get('current_throughput', 0.0):.2f}<br>"
        output += f"<b>Total Energy:</b> {summary.get('total_energy_consumption', 0.0):.2f}<br>"
        output += f"<b>VM Migrations:</b> {summary.get('migration_count', 0)}<br>"
        self.output_text.setText(output)
        # Draw summary graphs
        self.output_ax1.clear()
        self.output_ax1.set_title('VM Allocation Success Rate', fontsize=14, fontweight='bold')
        if self.performance_monitor.vm_allocation_history:
            x = list(range(len(self.performance_monitor.vm_allocation_history)))
            window_size = min(10, len(self.performance_monitor.vm_allocation_history))
            y = [sum(self.performance_monitor.vm_allocation_history[max(0, i-window_size+1):i+1])/window_size for i in range(len(self.performance_monitor.vm_allocation_history))]
            self.output_ax1.plot(x, y, 'b-', label='Success Rate', linewidth=2)
            self.output_ax1.set_ylim(0, 1.1)
            self.output_ax1.set_xlabel('Time (iterations)')
            self.output_ax1.set_ylabel('Success Rate')
            self.output_ax1.legend()
        self.output_ax1.grid(True, linestyle='--', alpha=0.7)
        self.output_ax2.clear()
        self.output_ax2.set_title('Energy Consumption', fontsize=14, fontweight='bold')
        if self.performance_monitor.energy_consumption_history:
            x = list(range(len(self.performance_monitor.energy_consumption_history)))
            energy_data = self.performance_monitor.energy_consumption_history
            self.output_ax2.plot(x, energy_data, 'g-', label='Energy', linewidth=2)
            self.output_ax2.set_xlabel('Time (iterations)')
            self.output_ax2.set_ylabel('Energy (W)')
            self.output_ax2.legend()
        self.output_ax2.grid(True, linestyle='--', alpha=0.7)
        self.output_canvas.draw()
        self.fade_to_page(self.output_page)

    def show_simulation_page(self):
        self.fade_to_page(self.simulation_page)

    def fade_to_page(self, page):
        self.fade_anim.stop()
        self.fade_anim.setStartValue(1.0)
        self.fade_anim.setEndValue(0.0)
        self.fade_anim.finished.connect(lambda: self._switch_page_and_fade_in(page))
        self.fade_anim.start()

    def _switch_page_and_fade_in(self, page):
        self.stacked_widget.setCurrentWidget(page)
        self.fade_anim.finished.disconnect()
        self.fade_anim.setStartValue(0.0)
        self.fade_anim.setEndValue(1.0)
        self.fade_anim.start()

# --- Entry point for PyQt5 GUI ---
if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = VMSchedulerGUI()
    window.show()
    sys.exit(app.exec_()) 