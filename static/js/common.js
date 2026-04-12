// Common JavaScript Functions for Recruitment System

// Show loading spinner
function showLoading(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = '<div class="text-center"><div class="spinner"></div><p class="mt-2">Loading...</p></div>';
    }
}

// Hide loading and show content
function hideLoading(elementId, content) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = content;
    }
}

// Format date
function formatDate(dateString) {
    const options = { year: 'numeric', month: 'long', day: 'numeric' };
    return new Date(dateString).toLocaleDateString(undefined, options);
}

// Show toast notification
function showToast(message, type = 'success') {
    const toastContainer = document.getElementById('toast-container');
    if (!toastContainer) {
        const container = document.createElement('div');
        container.id = 'toast-container';
        container.style.position = 'fixed';
        container.style.bottom = '20px';
        container.style.right = '20px';
        container.style.zIndex = '9999';
        document.body.appendChild(container);
    }
    
    const toast = document.createElement('div');
    toast.className = `toast align-items-center text-white bg-${type} border-0`;
    toast.role = 'alert';
    toast.setAttribute('aria-live', 'assertive');
    toast.setAttribute('aria-atomic', 'true');
    toast.innerHTML = `
        <div class="d-flex">
            <div class="toast-body">${message}</div>
            <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
        </div>
    `;
    document.getElementById('toast-container').appendChild(toast);
    const bsToast = new bootstrap.Toast(toast);
    bsToast.show();
    toast.addEventListener('hidden.bs.toast', () => toast.remove());
}

// Confirm action dialog
function confirmAction(message, callback) {
    if (confirm(message)) {
        callback();
    }
}

// Logout function
function logout() {
    localStorage.removeItem('user');
    window.location.href = 'login.html';
}

// Check authentication
function checkAuth() {
    const user = JSON.parse(localStorage.getItem('user'));
    const currentPage = window.location.pathname.split('/').pop();
    
    if (!user && currentPage !== 'login.html' && currentPage !== 'register.html' && currentPage !== 'index.html') {
        window.location.href = 'login.html';
        return false;
    }
    
    // Role-based page access
    if (user && currentPage.includes('dashboard')) {
        if (user.role === 'jobseeker' && !currentPage.includes('jobseeker')) {
            window.location.href = 'jobseeker_dashboard.html';
        } else if (user.role === 'employer' && !currentPage.includes('employer')) {
            window.location.href = 'employer_dashboard.html';
        } else if (user.role === 'admin' && !currentPage.includes('admin')) {
            window.location.href = 'admin_dashboard.html';
        }
    }
    
    return true;
}

// API request wrapper
async function apiRequest(url, method = 'GET', data = null) {
    const options = {
        method: method,
        headers: {
            'Content-Type': 'application/json',
        }
    };
    
    if (data) {
        options.body = JSON.stringify(data);
    }
    
    try {
        const response = await fetch(url, options);
        const result = await response.json();
        return result;
    } catch (error) {
        console.error('API Error:', error);
        showToast('Network error. Please try again.', 'danger');
        return null;
    }
}

// Run on page load
document.addEventListener('DOMContentLoaded', function() {
    checkAuth();
});

