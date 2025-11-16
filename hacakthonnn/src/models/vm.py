class VM:
    def __init__(self, vm_id, cpu_required, memory_required, priority=1):
        self.vm_id = vm_id
        self.cpu_required = cpu_required
        self.memory_required = memory_required
        self.priority = priority
        self.host = None
        self.start_time = None
        self.energy_consumption = 0
        self.workload_type = "normal"  # normal, cpu_intensive, memory_intensive, bursty
        self.status = "pending"  # pending, running, completed

    def __str__(self):
        return f"VM-{self.vm_id} (CPU: {self.cpu_required}, Memory: {self.memory_required}GB)"

    def set_workload_type(self, workload_type):
        """Set the workload type which affects energy consumption"""
        self.workload_type = workload_type
        
    def calculate_energy_consumption(self, time_elapsed):
        """Calculate energy consumption based on workload type and time"""
        base_consumption = self.cpu_required * 0.1  # Base consumption per CPU core
        if self.workload_type == "cpu_intensive":
            multiplier = 1.5
        elif self.workload_type == "memory_intensive":
            multiplier = 1.2
        elif self.workload_type == "bursty":
            multiplier = 2.0
        else:
            multiplier = 1.0
            
        self.energy_consumption += base_consumption * multiplier * time_elapsed
        return self.energy_consumption 