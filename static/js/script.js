// Main JavaScript untuk Sistem Manajemen Stok

// Format currency
function formatCurrency(amount) {
    return new Intl.NumberFormat('id-ID', {
        style: 'currency',
        currency: 'IDR',
        minimumFractionDigits: 0
    }).format(amount);
}

// Format number
function formatNumber(number) {
    return new Intl.NumberFormat('id-ID').format(number);
}

// Auto dismiss alerts
document.addEventListener('DOMContentLoaded', function() {
    // Auto close alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Initialize popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl);
    });

    // Confirm delete actions
    const deleteButtons = document.querySelectorAll('.btn-delete');
    deleteButtons.forEach(function(button) {
        button.addEventListener('click', function(e) {
            if (!confirm('Apakah Anda yakin ingin menghapus data ini?')) {
                e.preventDefault();
            }
        });
    });

    // Format all currency fields
    const currencyFields = document.querySelectorAll('.currency');
    currencyFields.forEach(function(field) {
        const value = parseFloat(field.textContent);
        if (!isNaN(value)) {
            field.textContent = formatCurrency(value);
        }
    });

    // Format all number fields
    const numberFields = document.querySelectorAll('.number-format');
    numberFields.forEach(function(field) {
        const value = parseFloat(field.textContent);
        if (!isNaN(value)) {
            field.textContent = formatNumber(value);
        }
    });

    // Auto calculate total in forms
    const jumlahInputs = document.querySelectorAll('input[name="jumlah"]');
    const hargaInputs = document.querySelectorAll('input[name="harga_satuan"]');
    
    function calculateTotal() {
        const jumlah = parseFloat(document.querySelector('input[name="jumlah"]')?.value) || 0;
        const harga = parseFloat(document.querySelector('input[name="harga_satuan"]')?.value) || 0;
        const total = jumlah * harga;
        
        const totalDisplay = document.getElementById('total-display');
        if (totalDisplay) {
            totalDisplay.textContent = formatCurrency(total);
        }
    }

    jumlahInputs.forEach(input => input.addEventListener('input', calculateTotal));
    hargaInputs.forEach(input => input.addEventListener('input', calculateTotal));

    // Table search functionality
    const searchInput = document.getElementById('tableSearch');
    if (searchInput) {
        searchInput.addEventListener('keyup', function() {
            const searchTerm = this.value.toLowerCase();
            const tableRows = document.querySelectorAll('tbody tr');
            
            tableRows.forEach(function(row) {
                const text = row.textContent.toLowerCase();
                if (text.includes(searchTerm)) {
                    row.style.display = '';
                } else {
                    row.style.display = 'none';
                }
            });
        });
    }

    // Export to CSV functionality
    const exportButton = document.getElementById('exportCSV');
    if (exportButton) {
        exportButton.addEventListener('click', function() {
            const table = document.querySelector('table');
            let csv = [];
            const rows = table.querySelectorAll('tr');
            
            rows.forEach(function(row) {
                const cols = row.querySelectorAll('td, th');
                const csvRow = [];
                cols.forEach(function(col) {
                    csvRow.push(col.textContent);
                });
                csv.push(csvRow.join(','));
            });
            
            const csvContent = csv.join('\n');
            const blob = new Blob([csvContent], { type: 'text/csv' });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'data_' + new Date().getTime() + '.csv';
            a.click();
        });
    }

    // Print functionality
    const printButton = document.getElementById('printPage');
    if (printButton) {
        printButton.addEventListener('click', function() {
            window.print();
        });
    }

    // Form validation
    const forms = document.querySelectorAll('.needs-validation');
    forms.forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });

    // Dynamic form fields
    const addFieldButton = document.getElementById('addField');
    if (addFieldButton) {
        addFieldButton.addEventListener('click', function() {
            const container = document.getElementById('dynamicFields');
            const newField = container.firstElementChild.cloneNode(true);
            
            // Clear input values
            const inputs = newField.querySelectorAll('input, select, textarea');
            inputs.forEach(input => input.value = '');
            
            container.appendChild(newField);
        });
    }
});

// Real-time stock check
function checkStockAvailability(bahanId, requiredAmount) {
    fetch(`/api/check-stock/${bahanId}/${requiredAmount}`)
        .then(response => response.json())
        .then(data => {
            const warningDiv = document.getElementById('stock-warning');
            if (!data.available) {
                warningDiv.innerHTML = `
                    <div class="alert alert-danger">
                        <i class="fas fa-exclamation-triangle"></i>
                        Stok tidak mencukupi! Tersedia: ${data.current_stock}
                    </div>
                `;
                warningDiv.style.display = 'block';
            } else {
                warningDiv.style.display = 'none';
            }
        })
        .catch(error => console.error('Error:', error));
}

// Update chart dynamically
function updateChart(chartId, newData) {
    const chart = Chart.getChart(chartId);
    if (chart) {
        chart.data.datasets[0].data = newData;
        chart.update();
    }
}

// Show loading spinner
function showLoading() {
    const spinner = document.createElement('div');
    spinner.id = 'loading-spinner';
    spinner.className = 'position-fixed top-50 start-50 translate-middle';
    spinner.innerHTML = `
        <div class="spinner-border text-primary" role="status">
            <span class="visually-hidden">Loading...</span>
        </div>
    `;
    document.body.appendChild(spinner);
}

// Hide loading spinner
function hideLoading() {
    const spinner = document.getElementById('loading-spinner');
    if (spinner) {
        spinner.remove();
    }
}

// Notification system
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed top-0 end-0 m-3`;
    notification.style.zIndex = '9999';
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 5000);
}

// AJAX form submission
function submitFormAjax(formId, successCallback) {
    const form = document.getElementById(formId);
    form.addEventListener('submit', function(e) {
        e.preventDefault();
        
        const formData = new FormData(form);
        showLoading();
        
        fetch(form.action, {
            method: form.method,
            body: formData
        })
        .then(response => response.json())
        .then(data => {
            hideLoading();
            if (data.success) {
                showNotification(data.message, 'success');
                if (successCallback) successCallback(data);
            } else {
                showNotification(data.message, 'danger');
            }
        })
        .catch(error => {
            hideLoading();
            showNotification('Terjadi kesalahan', 'danger');
            console.error('Error:', error);
        });
    });
}

// Date picker initialization
function initDatePicker() {
    const dateInputs = document.querySelectorAll('input[type="date"]');
    dateInputs.forEach(input => {
        if (!input.value) {
            input.value = new Date().toISOString().split('T')[0];
        }
    });
}

// Initialize on page load
window.addEventListener('load', function() {
    initDatePicker();
    console.log('Sistem Manajemen Stok Peci Batik Jogokariyan loaded successfully');
});