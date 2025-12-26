/**
 * Restaurant POS - JavaScript
 */

document.addEventListener('DOMContentLoaded', function() {
    initAlerts();
    initWebSocket();
    initOrderForm();
});

// ================================
// Alert Messages
// ================================

function initAlerts() {
    document.querySelectorAll('.alert-close').forEach(button => {
        button.addEventListener('click', function() {
            this.closest('.alert').remove();
        });
    });
    
    // Auto-hide alerts after 5 seconds
    setTimeout(() => {
        document.querySelectorAll('.alert').forEach(alert => {
            alert.style.animation = 'slideOut 0.3s ease forwards';
            setTimeout(() => alert.remove(), 300);
        });
    }, 5000);
}

// ================================
// WebSocket for Real-time Updates
// ================================

let tableSocket = null;

function initWebSocket() {
    const dashboard = document.querySelector('.tables-grid');
    if (!dashboard) return;
    
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/tables/`;
    
    try {
        tableSocket = new WebSocket(wsUrl);
        
        tableSocket.onmessage = function(e) {
            const data = JSON.parse(e.data);
            
            if (data.type === 'table_update') {
                updateTableStatus(data);
            } else if (data.type === 'initial_state') {
                console.log('WebSocket connected, received initial state');
            }
        };
        
        tableSocket.onclose = function(e) {
            console.log('WebSocket closed, reconnecting in 5s...');
            setTimeout(initWebSocket, 5000);
        };
        
        tableSocket.onerror = function(e) {
            console.error('WebSocket error:', e);
        };
    } catch (e) {
        console.log('WebSocket not available');
    }
}

function updateTableStatus(data) {
    const tableCard = document.querySelector(`[data-table-id="${data.table_id}"]`);
    if (!tableCard) return;
    
    // Update status class
    tableCard.className = `table-card ${data.status.toLowerCase()}`;
    
    // Update status badge
    const statusBadge = tableCard.querySelector('.table-status');
    if (statusBadge) {
        statusBadge.className = `table-status ${data.status.toLowerCase()}`;
        statusBadge.textContent = data.status_display;
    }
    
    // Flash animation
    tableCard.style.animation = 'pulse 0.5s ease';
    setTimeout(() => tableCard.style.animation = '', 500);
}

// ================================
// Order Form Handling
// ================================

let orderItems = [];

function initOrderForm() {
    const orderForm = document.getElementById('order-form');
    if (!orderForm) return;
    
    // Load existing items if editing
    const existingItems = document.getElementById('existing-items');
    if (existingItems) {
        try {
            orderItems = JSON.parse(existingItems.value || '[]');
            renderOrderItems();
        } catch (e) {
            orderItems = [];
        }
    }
    
    // Menu item click handler
    document.querySelectorAll('.menu-item-card:not(.unavailable)').forEach(card => {
        card.addEventListener('click', function() {
            const itemId = this.dataset.itemId;
            const itemName = this.dataset.itemName;
            const itemPrice = parseFloat(this.dataset.itemPrice);
            
            addItemToOrder(itemId, itemName, itemPrice);
        });
    });
    
    // Form submission
    orderForm.addEventListener('submit', function(e) {
        if (orderItems.length === 0) {
            e.preventDefault();
            alert('Please add at least one item to the order.');
            return;
        }
        
        document.getElementById('items-data').value = JSON.stringify(orderItems);
    });
}

function addItemToOrder(id, name, price) {
    const existing = orderItems.find(item => item.id === id);
    
    if (existing) {
        existing.quantity += 1;
    } else {
        orderItems.push({
            id: id,
            name: name,
            price: price,
            quantity: 1
        });
    }
    
    renderOrderItems();
}

function updateQuantity(id, delta) {
    const item = orderItems.find(i => i.id === id);
    if (!item) return;
    
    item.quantity += delta;
    
    if (item.quantity <= 0) {
        orderItems = orderItems.filter(i => i.id !== id);
    }
    
    renderOrderItems();
}

function removeItem(id) {
    orderItems = orderItems.filter(i => i.id !== id);
    renderOrderItems();
}

function renderOrderItems() {
    const container = document.getElementById('order-items-list');
    if (!container) return;
    
    if (orderItems.length === 0) {
        container.innerHTML = '<p class="text-muted">No items added yet. Click menu items to add.</p>';
        updateOrderTotal(0);
        return;
    }
    
    let html = '<table class="data-table"><thead><tr><th>Item</th><th>Price</th><th>Qty</th><th class="text-right">Total</th><th></th></tr></thead><tbody>';
    
    let total = 0;
    orderItems.forEach(item => {
        const itemTotal = item.price * item.quantity;
        total += itemTotal;
        
        html += `
            <tr>
                <td>${item.name}</td>
                <td>₹${item.price.toFixed(2)}</td>
                <td>
                    <div class="flex gap-1">
                        <button type="button" class="btn btn-sm btn-outline" onclick="updateQuantity('${item.id}', -1)">-</button>
                        <span style="min-width: 30px; text-align: center;">${item.quantity}</span>
                        <button type="button" class="btn btn-sm btn-outline" onclick="updateQuantity('${item.id}', 1)">+</button>
                    </div>
                </td>
                <td class="text-right">₹${itemTotal.toFixed(2)}</td>
                <td><button type="button" class="btn btn-sm btn-danger" onclick="removeItem('${item.id}')">×</button></td>
            </tr>
        `;
    });
    
    html += '</tbody></table>';
    container.innerHTML = html;
    updateOrderTotal(total);
}

function updateOrderTotal(total) {
    const totalEl = document.getElementById('order-total');
    if (totalEl) {
        totalEl.textContent = `₹${total.toFixed(2)}`;
    }
}

// ================================
// CSRF Token for AJAX
// ================================

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

const csrftoken = getCookie('csrftoken');

// Add pulse animation
const style = document.createElement('style');
style.textContent = `
@keyframes pulse {
    0%, 100% { transform: scale(1); }
    50% { transform: scale(1.02); }
}
@keyframes slideOut {
    from { opacity: 1; transform: translateY(0); }
    to { opacity: 0; transform: translateY(-10px); }
}
`;
document.head.appendChild(style);
