// Dashboard JavaScript functionality
document.addEventListener('DOMContentLoaded', function() {
    initializeCharts();
    startAutoRefresh();
});

function initializeCharts() {
    // Attack Chart
    const attackCtx = document.getElementById('attackChart');
    if (attackCtx) {
        new Chart(attackCtx, {
            type: 'doughnut',
            data: {
                labels: ['SQL Injection', 'XSS', 'Command Injection', 'Reconnaissance'],
                datasets: [{
                    data: [12, 8, 5, 15],
                    backgroundColor: ['#e74c3c', '#f39c12', '#3498db', '#27ae60']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });
    }

    // Vulnerability Chart
    const vulnCtx = document.getElementById('vulnChart');
    if (vulnCtx) {
        new Chart(vulnCtx, {
            type: 'bar',
            data: {
                labels: ['Critical', 'High', 'Medium', 'Low'],
                datasets: [{
                    data: [3, 7, 12, 8],
                    backgroundColor: ['#e74c3c', '#f39c12', '#3498db', '#27ae60']
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: false
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true
                    }
                }
            }
        });
    }
}

function startAutoRefresh() {
    // Refresh dashboard every 30 seconds
    setInterval(function() {
        fetch('/api/dashboard-data')
            .then(response => response.json())
            .then(data => {
                console.log('Dashboard data refreshed');
            })
            .catch(error => {
                console.error('Error refreshing dashboard:', error);
            });
    }, 30000);
}
