import time
from typing import List, Dict, Any
import numpy as np
import pandas as pd
from .host import Host
from .vm import VM

class MetricsCollector:
    def __init__(self):
        self.start_time = time.time()
        self.metrics = {
            "allocation_success": [],
            "host_utilization": [],
            "energy_consumption": [],
            "vm_migrations": [],
            "waiting_times": [],
            "throughput": []
        }
        
    def record_allocation(self, success: bool):
        """Record VM allocation success/failure"""
        self.metrics["allocation_success"].append((time.time(), success))
        
    def record_host_utilization(self, hosts: List[Host]):
        """Record host utilization metrics"""
        utilizations = []
        for host in hosts:
            cpu_util, mem_util = host.get_utilization()
            utilizations.append((host.host_id, cpu_util, mem_util))
        self.metrics["host_utilization"].append((time.time(), utilizations))
        
    def record_energy_consumption(self, hosts: List[Host]):
        """Record energy consumption metrics"""
        total_energy = sum(host.energy_consumption for host in hosts)
        self.metrics["energy_consumption"].append((time.time(), total_energy))
        
    def record_migration(self, vm: VM, from_host: Host, to_host: Host):
        """Record VM migration"""
        self.metrics["vm_migrations"].append((
            time.time(),
            vm.vm_id,
            from_host.host_id,
            to_host.host_id
        ))
        
    def record_waiting_time(self, vm: VM, waiting_time: float):
        """Record VM waiting time before allocation"""
        self.metrics["waiting_times"].append((time.time(), vm.vm_id, waiting_time))
        
    def record_throughput(self, vms_processed: int):
        """Record system throughput"""
        elapsed_time = time.time() - self.start_time
        throughput = vms_processed / elapsed_time if elapsed_time > 0 else 0
        self.metrics["throughput"].append((time.time(), throughput))
        
    def get_allocation_success_rate(self, window_size: int = None) -> float:
        """Calculate allocation success rate"""
        if not self.metrics["allocation_success"]:
            return 0.0
            
        if window_size is None:
            successes = sum(1 for _, success in self.metrics["allocation_success"] if success)
            return successes / len(self.metrics["allocation_success"])
        else:
            recent = self.metrics["allocation_success"][-window_size:]
            successes = sum(1 for _, success in recent if success)
            return successes / len(recent)
            
    def get_average_utilization(self) -> Dict[int, float]:
        """Calculate average utilization per host"""
        if not self.metrics["host_utilization"]:
            return {}
            
        host_utils = {}
        for _, utilizations in self.metrics["host_utilization"]:
            for host_id, cpu_util, mem_util in utilizations:
                if host_id not in host_utils:
                    host_utils[host_id] = []
                host_utils[host_id].append((cpu_util + mem_util) / 2)
                
        return {host_id: np.mean(utils) for host_id, utils in host_utils.items()}
        
    def get_total_energy_consumption(self) -> float:
        """Get total energy consumption"""
        if not self.metrics["energy_consumption"]:
            return 0.0
        return self.metrics["energy_consumption"][-1][1]
        
    def get_migration_count(self) -> int:
        """Get total number of migrations"""
        return len(self.metrics["vm_migrations"])
        
    def get_average_waiting_time(self) -> float:
        """Calculate average waiting time for VMs"""
        if not self.metrics["waiting_times"]:
            return 0.0
        return np.mean([wait_time for _, _, wait_time in self.metrics["waiting_times"]])
        
    def get_current_throughput(self) -> float:
        """Get current system throughput"""
        if not self.metrics["throughput"]:
            return 0.0
        return self.metrics["throughput"][-1][1]
        
    def export_metrics(self, filename: str):
        """Export metrics to CSV file"""
        data = {
            "timestamp": [],
            "allocation_success": [],
            "host_utilization": [],
            "energy_consumption": [],
            "throughput": []
        }
        
        # Process allocation success
        for ts, success in self.metrics["allocation_success"]:
            data["timestamp"].append(ts)
            data["allocation_success"].append(1 if success else 0)
            
        # Process host utilization
        for ts, utilizations in self.metrics["host_utilization"]:
            avg_util = np.mean([(cpu + mem) / 2 for _, cpu, mem in utilizations])
            data["host_utilization"].append(avg_util)
            
        # Process energy consumption
        for ts, energy in self.metrics["energy_consumption"]:
            data["energy_consumption"].append(energy)
            
        # Process throughput
        for ts, throughput in self.metrics["throughput"]:
            data["throughput"].append(throughput)
            
        # Create DataFrame and export
        df = pd.DataFrame(data)
        df.to_csv(filename, index=False)
        
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of all metrics"""
        return {
            "allocation_success_rate": self.get_allocation_success_rate(),
            "average_utilization": self.get_average_utilization(),
            "total_energy_consumption": self.get_total_energy_consumption(),
            "migration_count": self.get_migration_count(),
            "average_waiting_time": self.get_average_waiting_time(),
            "current_throughput": self.get_current_throughput()
        } 