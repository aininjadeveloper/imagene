// ImageGene App JavaScript
// Toast notification system
function showToast(message, type = 'info') {
    // Remove existing toasts
    const existingToasts = document.querySelectorAll('.toast');
    existingToasts.forEach(toast => toast.remove());
    
    // Create toast element
    const toast = document.createElement('div');
    toast.className = `toast fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg max-w-sm transform transition-all duration-300 translate-x-full`;
    
    // Set toast colors based on type
    const colors = {
        'info': 'bg-blue-500 text-white',
        'success': 'bg-green-500 text-white',
        'error': 'bg-red-500 text-white',
        'warning': 'bg-yellow-500 text-black'
    };
    toast.className += ` ${colors[type] || colors.info}`;
    
    // Add message
    toast.innerHTML = `
        <div class="flex items-center justify-between">
            <span>${message}</span>
            <button onclick="this.parentElement.parentElement.remove()" class="ml-3 text-white hover:text-gray-200">
                <i data-feather="x" class="w-4 h-4"></i>
            </button>
        </div>
    `;
    
    // Add to page
    document.body.appendChild(toast);
    
    // Trigger animation
    setTimeout(() => {
        toast.classList.remove('translate-x-full');
        feather.replace();
    }, 100);
    
    // Auto remove after 4 seconds
    setTimeout(() => {
        toast.classList.add('translate-x-full');
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// Credits functionality
async function showCredits() {
    try {
        const response = await fetch('/api/credits');
        const data = await response.json();
        
        if (data.ok) {
            const message = `You have ${data.ku_balance} Ku Coins${data.plan ? ' · ' + data.plan : ''}`;
            showToast(message, 'info');
        } else {
            showToast('Unable to fetch credit balance', 'error');
        }
    } catch (error) {
        console.error('Credits fetch error:', error);
        showToast('Unable to fetch credit balance', 'error');
    }
}

// Navigation helpers
function navigateToPage(path) {
    window.location.href = path;
}

// Theme management
function initTheme() {
    // Get theme from localStorage or default to light
    const savedTheme = localStorage.getItem('theme') || 'light';
    document.documentElement.classList.toggle('dark', savedTheme === 'dark');
    
    // Update theme toggle buttons
    updateThemeToggleButtons(savedTheme);
}

function toggleTheme() {
    const isDark = document.documentElement.classList.contains('dark');
    const newTheme = isDark ? 'light' : 'dark';
    
    document.documentElement.classList.toggle('dark', newTheme === 'dark');
    localStorage.setItem('theme', newTheme);
    
    // Save to server session as well
    fetch('/api/theme', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ theme: newTheme })
    }).catch(console.error);
    
    updateThemeToggleButtons(newTheme);
}

function updateThemeToggleButtons(theme) {
    const sunIcons = document.querySelectorAll('[data-feather="sun"]');
    const moonIcons = document.querySelectorAll('[data-feather="moon"]');
    
    if (theme === 'dark') {
        sunIcons.forEach(icon => icon.style.display = 'block');
        moonIcons.forEach(icon => icon.style.display = 'none');
    } else {
        sunIcons.forEach(icon => icon.style.display = 'none');
        moonIcons.forEach(icon => icon.style.display = 'block');
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize theme
    initTheme();
    
    // Wire up theme toggle buttons
    const themeToggleButtons = document.querySelectorAll('#theme-toggle, [data-theme-toggle]');
    themeToggleButtons.forEach(button => {
        button.addEventListener('click', toggleTheme);
    });
    
    // Wire up credits buttons
    const creditsButtons = document.querySelectorAll('[data-credits-action], .credits-display');
    creditsButtons.forEach(button => {
        button.addEventListener('click', showCredits);
    });
    
    // Fix navigation links to use proper URLs
    const navLinks = document.querySelectorAll('nav a[href]');
    navLinks.forEach(link => {
        const href = link.getAttribute('href');
        // Ensure navigation links work properly
        if (href && !href.startsWith('http') && !href.startsWith('#')) {
            link.addEventListener('click', function(e) {
                // Let the browser handle the navigation normally
                // This ensures proper routing through Flask
            });
        }
    });
    
    // Initialize Feather icons
    if (typeof feather !== 'undefined') {
        feather.replace();
    }
});

// Export functions for global use
window.showToast = showToast;
window.showCredits = showCredits;
window.navigateToPage = navigateToPage;
window.toggleTheme = toggleTheme;