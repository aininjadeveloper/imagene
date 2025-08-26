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

// KU Coins functionality
async function showKuCoins() {
    try {
        const response = await fetch('/api/credits');
        const data = await response.json();
        
        if (data.ok) {
            const kuCoins = data.ku_balance || data.ku_coins || data.credits || 0;
            const message = `You have ${kuCoins} KU coins${data.plan ? ' · ' + data.plan : ''}`;
            showToast(message, 'info');
            
            // Update the display if element exists
            const creditsElement = document.getElementById('credits-count');
            if (creditsElement) {
                creditsElement.textContent = `${kuCoins} KU`;
            }
        } else {
            showToast('Unable to fetch KU coin balance', 'error');
        }
    } catch (error) {
        console.error('KU coins fetch error:', error);
        showToast('Unable to fetch KU coin balance', 'error');
    }
}

// Backward compatibility
const showCredits = showKuCoins;

// Refresh credits from server (real-time sync)
async function refreshCredits() {
    try {
        const response = await fetch('/api/credits');
        const data = await response.json();
        
        if (data.ok) {
            const credits = data.ku_balance || data.ku_coins || data.credits || 0;
            
            // Update all credit displays on the page
            const creditElements = document.querySelectorAll('[id*="credit"], [id*="ku"], .credits-display');
            creditElements.forEach(element => {
                if (element.id === 'credits-count') {
                    element.textContent = `${credits} KU`;
                } else if (element.textContent.includes('KU') || element.textContent.includes('credit')) {
                    element.textContent = `${credits}`;
                }
            });
            
            return credits;
        }
    } catch (error) {
        console.error('Credit refresh error:', error);
    }
    return null;
}

// Auto-refresh credits every 30 seconds to sync with Penora
setInterval(refreshCredits, 30000);

// Refresh credits after any credit-consuming action
window.addEventListener('imageGenerated', refreshCredits);
window.addEventListener('creditsDeducted', refreshCredits);

// Load KU coins balance and update display
async function loadKuCoins() {
    try {
        const response = await fetch('/api/credits');
        const data = await response.json();
        
        if (data.ok) {
            const kuCoins = data.ku_balance || data.ku_coins || data.credits || 0;
            const creditsElement = document.getElementById('credits-count');
            if (creditsElement) {
                creditsElement.textContent = `${kuCoins} KU`;
            }
        }
    } catch (error) {
        console.error('Error loading KU coins:', error);
    }
}

// Navigation helpers
function navigateToPage(path) {
    window.location.href = path;
}

// Theme management
function initTheme() {
    // Force permanent dark theme
    document.documentElement.classList.add('dark');
    localStorage.setItem('theme', 'dark');
}

// Theme toggle functions removed - permanent dark theme only

// Hide iframe-specific elements when accessed from SukuSuku.ai
function hideIframeElements() {
    // Check if page is in iframe
    if (window.self !== window.top) {
        // Remove any "open in new tab" elements
        const iframeElements = document.querySelectorAll(
            '[data-iframe-hide], .open-new-tab, .iframe-banner, [href*="target=_blank"], .external-link-banner'
        );
        iframeElements.forEach(element => {
            element.style.display = 'none';
            element.remove();
        });
        
        // Add CSS to hide common iframe navigation elements
        const style = document.createElement('style');
        style.textContent = `
            .iframe-banner,
            .open-new-tab,
            .external-link,
            [data-iframe-hide],
            .sukusuku-embed-banner {
                display: none !important;
                visibility: hidden !important;
            }
        `;
        document.head.appendChild(style);
        
        console.log('✅ ImageGene: Iframe elements hidden for SukuSuku.ai embedding');
    }
}

// Initialize when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Hide iframe-specific elements immediately
    hideIframeElements();
    
    // Initialize theme
    initTheme();
    
    // Load KU coins immediately
    loadKuCoins();
    
    // Auto-refresh KU coins every 30 seconds
    setInterval(loadKuCoins, 30000);
    
    // Wire up credits buttons
    const creditsButtons = document.querySelectorAll('[data-credits-action], .credits-display');
    creditsButtons.forEach(button => {
        button.addEventListener('click', showKuCoins);
    });
    
    // User dropdown menu functionality
    const userMenuButton = document.getElementById('user-menu-button');
    const userMenu = document.getElementById('user-menu');
    
    if (userMenuButton && userMenu) {
        // Toggle dropdown on button click
        userMenuButton.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            userMenu.classList.toggle('hidden');
        });
        
        // Close dropdown when clicking outside
        document.addEventListener('click', function(e) {
            if (!userMenuButton.contains(e.target) && !userMenu.contains(e.target)) {
                userMenu.classList.add('hidden');
            }
        });
        
        // Close dropdown on escape key
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                userMenu.classList.add('hidden');
            }
        });
    }
    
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
// toggleTheme function removed - permanent dark theme