from abc import ABC, abstractmethod
import random
import numpy as np
from typing import List
from ..models.vm import VM
from ..models.host import Host

class Scheduler(ABC):
    @abstractmethod
    def schedule(self, vm: VM, hosts: List[Host]) -> Host:
        pass

class RoundRobinScheduler(Scheduler):
    def __init__(self):
        self.last_host_index = -1
        
    def schedule(self, vm: VM, hosts: List[Host]) -> Host:
        if not hosts:
            return None
            
        start_idx = (self.last_host_index + 1) % len(hosts)
        for i in range(len(hosts)):
            idx = (start_idx + i) % len(hosts)
            if hosts[idx].can_host_vm(vm):
                self.last_host_index = idx
                return hosts[idx]
        return None

class BestFitScheduler(Scheduler):
    def schedule(self, vm: VM, hosts: List[Host]) -> Host:
        best_host = None
        min_remaining = float('inf')
        
        for host in hosts:
            if host.can_host_vm(vm):
                remaining_cpu = host.available_cpu - vm.cpu_required
                remaining_mem = host.available_memory - vm.memory_required
                total_remaining = remaining_cpu + remaining_mem
                
                if total_remaining < min_remaining:
                    min_remaining = total_remaining
                    best_host = host
                    
        return best_host

class EnergyAwareScheduler(Scheduler):
    def __init__(self, power_threshold=70):
        self.power_threshold = power_threshold
        
    def schedule(self, vm: VM, hosts: List[Host]) -> Host:
        # First try to find hosts below power threshold
        for host in hosts:
            if host.can_host_vm(vm):
                cpu_util, mem_util = host.get_utilization()
                if (cpu_util + mem_util) / 2 < self.power_threshold:
                    return host
                    
        # If no suitable host found, use best fit
        best_fit = BestFitScheduler()
        return best_fit.schedule(vm, hosts)

class PriorityScheduler(Scheduler):
    def schedule(self, vm: VM, hosts: List[Host]) -> Host:
        # Sort hosts by available resources
        sorted_hosts = sorted(hosts, 
                            key=lambda h: (h.available_cpu, h.available_memory),
                            reverse=True)
                            
        for host in sorted_hosts:
            if host.can_host_vm(vm):
                return host
        return None

class WorkloadAwareScheduler(Scheduler):
    def schedule(self, vm: VM, hosts: List[Host]) -> Host:
        if vm.workload_type == "cpu_intensive":
            # Prefer hosts with more CPU available
            sorted_hosts = sorted(hosts, 
                                key=lambda h: h.available_cpu,
                                reverse=True)
        elif vm.workload_type == "memory_intensive":
            # Prefer hosts with more memory available
            sorted_hosts = sorted(hosts,
                                key=lambda h: h.available_memory,
                                reverse=True)
        else:
            # Use best fit for normal workloads
            sorted_hosts = sorted(hosts,
                                key=lambda h: (h.available_cpu + h.available_memory),
                                reverse=True)
                                
        for host in sorted_hosts:
            if host.can_host_vm(vm):
                return host
        return None

def get_scheduler(algorithm: str) -> Scheduler:
    schedulers = {
        "round_robin": RoundRobinScheduler,
        "best_fit": BestFitScheduler,
        "energy_aware": EnergyAwareScheduler,
        "priority": PriorityScheduler,
        "workload_aware": WorkloadAwareScheduler
    }
    
    if algorithm.lower() not in schedulers:
        raise ValueError(f"Unknown scheduler algorithm: {algorithm}")
        
    return schedulers[algorithm.lower()]() 