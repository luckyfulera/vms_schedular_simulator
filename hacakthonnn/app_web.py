from flask import Flask, render_template_string, request, jsonify
import time
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from src.models.vm import VM
from src.models.host import Host
from src.models.workload_generator import WorkloadGenerator
from src.models.metrics import MetricsCollector
from src.schedulers.scheduler import get_scheduler

app = Flask(__name__)

@app.route('/')
def home():
    return render_template_string('''
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>VM Scheduler Simulator (Web)</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    </head>
    <body class="bg-dark text-light">
        <div class="container py-5">
            <h1 class="mb-4 text-info">VM Scheduler Simulator (Web)</h1>
            <form id="sim-form" class="row g-3 mb-4">
                <div class="col-md-3">
                    <label for="hosts" class="form-label">Number of Hosts</label>
                    <input type="number" class="form-control" id="hosts" name="hosts" min="1" max="10" value="2">
                </div>
                <div class="col-md-3">
                    <label for="vms" class="form-label">Number of VMs</label>
                    <input type="number" class="form-control" id="vms" name="vms" min="1" max="20" value="5">
                </div>
                <div class="col-md-3">
                    <label for="algorithm" class="form-label">Algorithm</label>
                    <select class="form-select" id="algorithm" name="algorithm">
                        <option>Round Robin</option>
                        <option>Best Fit</option>
                        <option>Energy Aware</option>
                        <option>Priority</option>
                        <option>Workload Aware</option>
                    </select>
                </div>
                <div class="col-md-3">
                    <label for="workload" class="form-label">Workload Type</label>
                    <select class="form-select" id="workload" name="workload">
                        <option>Normal</option>
                        <option>CPU Intensive</option>
                        <option>Memory Intensive</option>
                        <option>Bursty</option>
                    </select>
                </div>
                <div class="col-12 mt-3">
                    <button type="button" class="btn btn-success me-2" id="start-btn">Start Simulation</button>
                    <button type="button" class="btn btn-danger" id="stop-btn" disabled>Stop</button>
                </div>
            </form>
            <div id="sim-status" class="alert alert-info" style="display:none;"></div>
            <div id="sim-graphs" class="mt-4"></div>
        </div>
        <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
        <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
        <script>
        function renderGraphs(data) {
            // CPU Utilization
            var cpu_trace = {
                x: Array.from({length: data.cpu_history.length}, (_, i) => i+1),
                y: data.cpu_history,
                type: 'scatter',
                mode: 'lines+markers',
                name: 'CPU Utilization',
                line: {color: '#00adb5'}
            };
            var cpu_layout = {
                title: 'CPU Utilization Over Time',
                xaxis: {title: 'Step'},
                yaxis: {title: 'CPU Utilization (%)', range: [0, 100]},
                plot_bgcolor: '#232946', paper_bgcolor: '#232946', font: {color: '#fff'}
            };
            Plotly.newPlot('cpu-graph', [cpu_trace], cpu_layout, {responsive: true});

            // Memory Utilization
            var mem_trace = {
                x: Array.from({length: data.memory_history.length}, (_, i) => i+1),
                y: data.memory_history,
                type: 'scatter',
                mode: 'lines+markers',
                name: 'Memory Utilization',
                line: {color: '#f76e6e'}
            };
            var mem_layout = {
                title: 'Memory Utilization Over Time',
                xaxis: {title: 'Step'},
                yaxis: {title: 'Memory Utilization (%)', range: [0, 100]},
                plot_bgcolor: '#232946', paper_bgcolor: '#232946', font: {color: '#fff'}
            };
            Plotly.newPlot('mem-graph', [mem_trace], mem_layout, {responsive: true});

            // Allocation Success
            var alloc_trace = {
                x: Array.from({length: data.allocation_success.length}, (_, i) => i+1),
                y: data.allocation_success,
                type: 'bar',
                name: 'Allocation Success',
                marker: {color: '#45B7D1'}
            };
            var alloc_layout = {
                title: 'VM Allocation Success (1=Success, 0=Fail)',
                xaxis: {title: 'Attempt'},
                yaxis: {title: 'Success'},
                plot_bgcolor: '#232946', paper_bgcolor: '#232946', font: {color: '#fff'}
            };
            Plotly.newPlot('alloc-graph', [alloc_trace], alloc_layout, {responsive: true});
        }
        $(function() {
            $('#start-btn').click(function() {
                $('#sim-status').text('Running simulation...').show();
                $('#stop-btn').prop('disabled', false);
                $(this).prop('disabled', true);
                $.ajax({
                    url: '/run-simulation',
                    method: 'POST',
                    contentType: 'application/json',
                    data: JSON.stringify({
                        hosts: $('#hosts').val(),
                        vms: $('#vms').val(),
                        algorithm: $('#algorithm').val(),
                        workload: $('#workload').val()
                    }),
                    success: function(data) {
                        $('#sim-status').text('Simulation complete!').show();
                        let summaryHtml = '<div class="mb-4"><b>Summary:</b><br>' +
                            'CPU Avg: ' + data.summary.average_cpu_utilization.toFixed(2) + '%<br>' +
                            'Memory Avg: ' + data.summary.average_memory_utilization.toFixed(2) + '%<br>' +
                            'Energy: ' + data.summary.total_energy_consumption.toFixed(2) + '<br>' +
                            'Allocation Success Rate: ' + (data.summary.allocation_success_rate*100).toFixed(1) + '%<br>' +
                            'Steps: ' + data.summary.steps +
                            '</div>';
                        $('#sim-graphs').html(
                            summaryHtml +
                            '<div id="cpu-graph" style="height:350px;"></div>' +
                            '<div id="mem-graph" style="height:350px;"></div>' +
                            '<div id="alloc-graph" style="height:350px;"></div>'
                        );
                        renderGraphs(data);
                        $('#start-btn').prop('disabled', false);
                        $('#stop-btn').prop('disabled', true);
                    },
                    error: function() {
                        $('#sim-status').text('Simulation failed!').show();
                        $('#start-btn').prop('disabled', false);
                        $('#stop-btn').prop('disabled', true);
                    }
                });
            });
            $('#stop-btn').click(function() {
                $('#sim-status').text('Simulation stopped! (Backend integration coming soon)').show();
                $('#start-btn').prop('disabled', false);
                $(this).prop('disabled', true);
            });
        });
        </script>
    </body>
    </html>
    ''')

@app.route('/run-simulation', methods=['POST'])
def run_simulation():
    params = request.get_json()
    # Parse parameters
    num_hosts = int(params.get('hosts', 2))
    num_vms = int(params.get('vms', 5))
    algorithm = params.get('algorithm', 'Round Robin').lower().replace(' ', '_')
    workload_type = params.get('workload', 'Normal').lower().replace(' ', '_')

    # Setup simulation
    hosts = [Host(i, total_memory=32, total_cpu=8) for i in range(num_hosts)]
    workload_generator = WorkloadGenerator()
    vms = workload_generator.generate_workload_batch(num_vms, {workload_type: 1.0})
    scheduler = get_scheduler(algorithm)
    metrics_collector = MetricsCollector()

    allocation_success = []
    cpu_history = []
    memory_history = []
    energy_history = []
    steps = min(20, num_vms * 2)  # Keep web simulation fast
    for step in range(steps):
        # Try to allocate unallocated VMs
        unallocated_vms = [vm for vm in vms if vm.host is None]
        for vm in unallocated_vms:
            host = scheduler.schedule(vm, hosts)
            if host:
                success = host.add_vm(vm)
                metrics_collector.record_allocation(success)
                allocation_success.append(1 if success else 0)
            else:
                metrics_collector.record_allocation(False)
                allocation_success.append(0)
        # Record metrics
        metrics_collector.record_host_utilization(hosts)
        metrics_collector.record_energy_consumption(hosts)
        # For plotting
        cpu_util = sum([host.get_utilization()[0] for host in hosts]) / num_hosts
        mem_util = sum([host.get_utilization()[1] for host in hosts]) / num_hosts
        cpu_history.append(cpu_util)
        memory_history.append(mem_util)
        energy_history.append(sum([host.energy_consumption for host in hosts]))
        # Stop if all VMs allocated
        if all(vm.host is not None for vm in vms):
            break

    # Prepare results
    summary = {
        'average_cpu_utilization': sum(cpu_history) / len(cpu_history) if cpu_history else 0,
        'average_memory_utilization': sum(memory_history) / len(memory_history) if memory_history else 0,
        'total_energy_consumption': energy_history[-1] if energy_history else 0,
        'allocation_success_rate': sum(allocation_success) / len(allocation_success) if allocation_success else 0,
        'steps': step + 1,
        'num_hosts': num_hosts,
        'num_vms': num_vms,
        'algorithm': algorithm,
        'workload_type': workload_type
    }
    return jsonify({
        'params': params,
        'summary': summary,
        'cpu_history': cpu_history,
        'memory_history': memory_history,
        'energy_history': energy_history,
        'allocation_success': allocation_success
    })

if __name__ == '__main__':
    app.run(debug=True) 