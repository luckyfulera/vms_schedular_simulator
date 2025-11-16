import time

class Host:
    def __init__(self, host_id, total_memory=32, total_cpu=8):
        self.host_id = host_id
        self.total_memory = total_memory  # Total memory in GB
        self.total_cpu = total_cpu  # Total CPU cores
        self.available_memory = total_memory
        self.available_cpu = total_cpu
        self.vms = []  # List of VMs currently running on this host
        self.energy_consumption = 0
        self.power_state = "active"  # active, sleep, off
        self.utilization_history = []

    def can_host_vm(self, vm):
        """Check if the host has enough resources for the VM"""
        return (self.available_memory >= vm.memory_required and 
                self.available_cpu >= vm.cpu_required)

    def add_vm(self, vm):
        """Add a VM to this host"""
        if self.can_host_vm(vm):
            self.vms.append(vm)
            self.available_memory -= vm.memory_required
            self.available_cpu -= vm.cpu_required
            vm.host = self
            vm.start_time = time.time()
            return True
        return False

    def remove_vm(self, vm):
        """Remove a VM from this host"""
        if vm in self.vms:
            self.vms.remove(vm)
            self.available_memory += vm.memory_required
            self.available_cpu += vm.cpu_required
            vm.host = None
            return True
        return False

    def get_utilization(self):
        """Get current resource utilization"""
        cpu_util = (self.total_cpu - self.available_cpu) / self.total_cpu * 100
        mem_util = (self.total_memory - self.available_memory) / self.total_memory * 100
        return cpu_util, mem_util

    def calculate_energy_consumption(self, time_elapsed):
        """Calculate total energy consumption including base power and VM consumption"""
        base_power = 100  # Base power consumption in watts
        utilization = sum(self.get_utilization()) / 2  # Average utilization
        
        # Power consumption increases with utilization
        power_consumption = base_power * (1 + utilization/100)
        
        # Add VM-specific consumption
        for vm in self.vms:
            power_consumption += vm.calculate_energy_consumption(time_elapsed)
            
        self.energy_consumption += power_consumption * time_elapsed
        return self.energy_consumption

    def update_utilization_history(self):
        """Record current utilization for analysis"""
        cpu_util, mem_util = self.get_utilization()
        self.utilization_history.append((time.time(), cpu_util, mem_util))

    def get_utilization_trend(self, window_size=10):
        """Get utilization trend over the last window_size samples"""
        if len(self.utilization_history) < window_size:
            return None
            
        recent = self.utilization_history[-window_size:]
        cpu_trend = sum(util[1] for util in recent) / window_size
        mem_trend = sum(util[2] for util in recent) / window_size
        return cpu_trend, mem_trend

    def __str__(self):
        return f"Host-{self.host_id} (Available: {self.available_cpu} cores, {self.available_memory}GB)" 