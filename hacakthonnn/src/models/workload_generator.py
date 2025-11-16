import random
import numpy as np
from typing import List, Tuple
from .vm import VM

class WorkloadGenerator:
    def __init__(self, seed=None):
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed)
            
    def generate_vm(self, vm_id: int, workload_type: str = None) -> VM:
        """Generate a VM with specific workload characteristics"""
        if workload_type is None:
            workload_type = random.choice(["normal", "cpu_intensive", "memory_intensive", "bursty"])
            
        if workload_type == "cpu_intensive":
            cpu = random.randint(4, 8)
            memory = random.randint(2, 4)
        elif workload_type == "memory_intensive":
            cpu = random.randint(1, 3)
            memory = random.randint(8, 16)
        elif workload_type == "bursty":
            cpu = random.randint(2, 6)
            memory = random.randint(4, 12)
        else:  # normal
            cpu = random.randint(1, 4)
            memory = random.randint(2, 8)
            
        vm = VM(vm_id, cpu, memory)
        vm.set_workload_type(workload_type)
        return vm
        
    def generate_workload_batch(self, 
                              batch_size: int,
                              workload_distribution: dict = None) -> List[VM]:
        """Generate a batch of VMs with specified workload distribution"""
        if workload_distribution is None:
            workload_distribution = {
                "normal": 0.5,
                "cpu_intensive": 0.2,
                "memory_intensive": 0.2,
                "bursty": 0.1
            }
            
        vms = []
        for i in range(batch_size):
            workload_type = np.random.choice(
                list(workload_distribution.keys()),
                p=list(workload_distribution.values())
            )
            vms.append(self.generate_vm(i, workload_type))
            
        return vms
        
    def generate_temporal_workload(self,
                                 duration: int,
                                 arrival_rate: float,
                                 workload_distribution: dict = None) -> List[Tuple[float, VM]]:
        """Generate a temporal sequence of VM arrivals"""
        if workload_distribution is None:
            workload_distribution = {
                "normal": 0.5,
                "cpu_intensive": 0.2,
                "memory_intensive": 0.2,
                "bursty": 0.1
            }
            
        workload = []
        current_time = 0
        vm_id = 0
        
        while current_time < duration:
            # Generate inter-arrival time using exponential distribution
            inter_arrival = np.random.exponential(1/arrival_rate)
            current_time += inter_arrival
            
            if current_time < duration:
                workload_type = np.random.choice(
                    list(workload_distribution.keys()),
                    p=list(workload_distribution.values())
                )
                vm = self.generate_vm(vm_id, workload_type)
                workload.append((current_time, vm))
                vm_id += 1
                
        return workload 