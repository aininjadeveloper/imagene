// ImageGene Application JavaScript
class ImageGeneApp {
    constructor() {
        this.history = JSON.parse(localStorage.getItem('imagegene_history') || '[]');
        this.isGenerating = false;
        this.currentCredits = 0;
    }

    // Initialize the application
    init() {
        this.setupEventListeners();
        this.loadHistory();
        this.updateCreditsDisplay();
        this.setupCharacterCounter();
        this.setupSliders();
        this.setupAdvancedToggle();
        this.updateStats();
        this.loadTheme();
        this.updateStyleSelection('poster'); // Set default selection
    }

    // Load theme from localStorage
    loadTheme() {
        const savedTheme = localStorage.getItem('theme');
        if (savedTheme === 'dark') {
            document.body.classList.add('dark');
            const themeIcon = document.querySelector('#theme-toggle i');
            if (themeIcon) {
                themeIcon.setAttribute('data-feather', 'sun');
                feather.replace();
            }
        }
    }

    // Setup event listeners
    setupEventListeners() {
        // Form submission
        const form = document.getElementById('generate-form');
        if (form) {
            form.addEventListener('submit', (e) => this.handleGenerate(e));
        }

        // Example prompt clicks
        document.addEventListener('click', (e) => {
            if (e.target.closest('.example-prompt')) {
                const prompt = e.target.closest('.example-prompt').dataset.prompt;
                document.getElementById('prompt').value = prompt;
                this.updateCharacterCount();
            }
        });

        // Style radio button changes
        document.addEventListener('change', (e) => {
            if (e.target.name === 'style') {
                this.updateStyleSelection(e.target.value);
            }
        });

        // Clear history
        document.addEventListener('click', (e) => {
            if (e.target.id === 'clear-history') {
                this.clearHistory();
            }
        });

        // Theme toggle
        document.addEventListener('click', (e) => {
            if (e.target.closest('#theme-toggle')) {
                this.toggleTheme();
            }
        });

        // Help modal
        document.addEventListener('click', (e) => {
            if (e.target.closest('#help-btn')) {
                this.showHelpModal();
            } else if (e.target.closest('#close-help') || (e.target.id === 'help-modal' && e.target === e.currentTarget)) {
                this.hideHelpModal();
            }
        });

        // History item clicks
        document.addEventListener('click', (e) => {
            if (e.target.closest('.history-item')) {
                this.loadHistoryItem(e.target.closest('.history-item'));
            }
        });

        // Gallery button clicks
        document.addEventListener('click', (e) => {
            if (e.target.closest('.download-btn')) {
                this.downloadImage(e.target.closest('.download-btn'));
            } else if (e.target.closest('.upscale-btn')) {
                this.upscaleImage(e.target.closest('.upscale-btn'));
            } else if (e.target.closest('.regenerate-btn')) {
                this.regenerateImage(e.target.closest('.regenerate-btn'));
            }
        });
    }

    // Setup character counter
    setupCharacterCounter() {
        const promptTextarea = document.getElementById('prompt');
        const charCount = document.getElementById('char-count');
        
        if (promptTextarea && charCount) {
            promptTextarea.addEventListener('input', () => {
                this.updateCharacterCount();
            });
        }
    }

    // Update character count
    updateCharacterCount() {
        const promptTextarea = document.getElementById('prompt');
        const charCount = document.getElementById('char-count');
        
        if (promptTextarea && charCount) {
            const count = promptTextarea.value.length;
            charCount.textContent = count;
            
            if (count > 450) {
                charCount.classList.add('text-red-500');
                charCount.classList.remove('text-gray-400');
            } else {
                charCount.classList.remove('text-red-500');
                charCount.classList.add('text-gray-400');
            }
        }
    }

    // Update style selection
    updateStyleSelection(selectedValue) {
        const styleOptions = document.querySelectorAll('.style-option');
        styleOptions.forEach(option => {
            const input = option.querySelector('input[type="radio"]');
            const container = option.querySelector('div');
            
            if (input.value === selectedValue) {
                container.classList.remove('border-gray-200');
                container.classList.add('border-primary-500', 'bg-primary-50');
            } else {
                container.classList.add('border-gray-200');
                container.classList.remove('border-primary-500', 'bg-primary-50');
            }
        });
    }

    // Clear history
    clearHistory() {
        if (confirm('Are you sure you want to clear all history?')) {
            this.history = [];
            localStorage.removeItem('imagegene_history');
            this.loadHistory();
            this.updateStats();
            this.showToast('History cleared', 'info');
        }
    }

    // Toggle theme
    toggleTheme() {
        const body = document.body;
        const isDark = body.classList.contains('dark');
        
        if (isDark) {
            body.classList.remove('dark');
            localStorage.setItem('theme', 'light');
        } else {
            body.classList.add('dark');
            localStorage.setItem('theme', 'dark');
        }
        
        // Update theme toggle icon
        const themeIcon = document.querySelector('#theme-toggle i');
        if (themeIcon) {
            themeIcon.setAttribute('data-feather', isDark ? 'moon' : 'sun');
            feather.replace();
        }
    }

    // Update stats
    updateStats() {
        const totalImages = document.getElementById('total-images');
        const creditsUsed = document.getElementById('credits-used');
        
        if (totalImages) {
            const imageCount = this.history.reduce((total, item) => total + item.images.length, 0);
            totalImages.textContent = imageCount;
        }
        
        if (creditsUsed) {
            const initialCredits = 100;
            const usedCredits = initialCredits - this.currentCredits;
            creditsUsed.textContent = Math.max(0, usedCredits);
        }
    }

    // Setup slider value displays
    setupSliders() {
        const guidanceSlider = document.getElementById('guidance-scale');
        const guidanceValue = document.getElementById('guidance-value');
        const stepsSlider = document.getElementById('steps');
        const stepsValue = document.getElementById('steps-value');

        if (guidanceSlider && guidanceValue) {
            guidanceSlider.addEventListener('input', () => {
                guidanceValue.textContent = guidanceSlider.value;
            });
        }

        if (stepsSlider && stepsValue) {
            stepsSlider.addEventListener('input', () => {
                stepsValue.textContent = stepsSlider.value;
            });
        }
    }

    // Setup advanced settings toggle
    setupAdvancedToggle() {
        const toggle = document.getElementById('advanced-toggle');
        const panel = document.getElementById('advanced-panel');
        const chevron = document.getElementById('advanced-chevron');

        if (toggle && panel && chevron) {
            toggle.addEventListener('click', () => {
                if (panel.classList.contains('hidden')) {
                    panel.classList.remove('hidden');
                    chevron.style.transform = 'rotate(180deg)';
                } else {
                    panel.classList.add('hidden');
                    chevron.style.transform = 'rotate(0deg)';
                }
            });
        }
    }

    // Handle image generation
    async handleGenerate(e) {
        e.preventDefault();
        
        if (this.isGenerating) return;

        const formData = new FormData(e.target);
        const data = Object.fromEntries(formData.entries());

        // Validate prompt
        if (!data.prompt || data.prompt.trim().length === 0) {
            this.showToast('Please enter a prompt', 'error');
            return;
        }

        this.setGenerating(true);

        try {
            const response = await fetch('/generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || 'Generation failed');
            }

            // Display generated images
            this.displayImages(result.images);
            
            // Add to history
            this.addToHistory({
                prompt: data.prompt,
                style: data.style,
                images: result.images,
                timestamp: Date.now()
            });

            // Update credits
            this.currentCredits = result.credits_left;
            this.updateCreditsDisplay();
            this.updateStats();

            this.showToast('Images generated successfully!', 'success');

        } catch (error) {
            console.error('Generation error:', error);
            this.showToast(error.message || 'Failed to generate images', 'error');
        } finally {
            this.setGenerating(false);
        }
    }

    // Set generating state
    setGenerating(generating) {
        this.isGenerating = generating;
        const btn = document.getElementById('generate-btn');
        const overlay = document.getElementById('loading-overlay');

        if (generating) {
            btn.disabled = true;
            btn.classList.add('btn-loading');
            btn.innerHTML = `
                <div class="animate-spin rounded-full h-5 w-5 border-b-2 border-white loading-spinner"></div>
                <span>Generating...</span>
            `;
            overlay.classList.remove('hidden');
        } else {
            btn.disabled = false;
            btn.classList.remove('btn-loading');
            btn.innerHTML = `
                <i data-feather="image" class="w-5 h-5"></i>
                <span>Generate Images</span>
            `;
            overlay.classList.add('hidden');
            feather.replace();
        }
    }

    // Display generated images
    displayImages(images) {
        const gallerySection = document.getElementById('gallery-section');
        const galleryGrid = document.getElementById('gallery-grid');

        if (!gallerySection || !galleryGrid) return;

        // Clear existing images
        galleryGrid.innerHTML = '';

        // Show gallery section
        gallerySection.classList.remove('hidden');

        // Add each image
        images.forEach((image, index) => {
            const imageCard = this.createImageCard(image, index);
            galleryGrid.appendChild(imageCard);
        });

        // Scroll to gallery
        gallerySection.scrollIntoView({ behavior: 'smooth' });
    }

    // Create image card element
    createImageCard(image, index) {
        const card = document.createElement('div');
        card.className = 'image-card bg-white rounded-xl border border-gray-200 overflow-hidden hover:shadow-lg transition-all duration-200';
        
        card.innerHTML = `
            <div class="aspect-square overflow-hidden bg-gray-100 relative group">
                <img 
                    src="${image.url}" 
                    alt="Generated image ${index + 1}"
                    class="w-full h-full object-cover transition-transform duration-200 group-hover:scale-105"
                    loading="lazy"
                >
                <div class="absolute inset-0 bg-black bg-opacity-0 group-hover:bg-opacity-10 transition-all duration-200"></div>
            </div>
            <div class="p-4">
                <div class="flex items-center justify-between mb-3">
                    <span class="text-xs text-gray-500 font-medium">Image ${index + 1}</span>
                    <span class="text-xs text-gray-400">${image.params.style}</span>
                </div>
                <div class="space-y-2">
                    <button 
                        class="download-btn w-full bg-primary-600 hover:bg-primary-700 text-white text-sm py-2.5 px-4 rounded-lg flex items-center justify-center space-x-2 transition-colors font-medium"
                        data-image-id="${image.id}"
                    >
                        <i data-feather="download" class="w-4 h-4"></i>
                        <span>Download PNG</span>
                    </button>
                    <div class="flex space-x-2">
                        <button 
                            class="upscale-btn flex-1 bg-gray-100 hover:bg-gray-200 text-gray-700 text-xs py-2 px-3 rounded-lg flex items-center justify-center space-x-1 transition-colors"
                            data-image-id="${image.id}"
                            title="Upscale feature temporarily unavailable"
                            disabled
                        >
                            <i data-feather="maximize" class="w-3 h-3"></i>
                            <span>Upscale</span>
                        </button>
                        <button 
                            class="regenerate-btn flex-1 bg-gray-100 hover:bg-gray-200 text-gray-700 text-xs py-2 px-3 rounded-lg flex items-center justify-center space-x-1 transition-colors"
                            data-params='${JSON.stringify(image.params)}'
                            title="Regenerate with new seed"
                        >
                            <i data-feather="refresh-cw" class="w-3 h-3"></i>
                            <span>Retry</span>
                        </button>
                    </div>
                </div>
            </div>
        `;

        // Initialize feather icons for this card
        setTimeout(() => feather.replace(), 0);

        return card;
    }

    // Show help modal
    showHelpModal() {
        const modal = document.getElementById('help-modal');
        if (modal) {
            modal.classList.remove('hidden');
            document.body.style.overflow = 'hidden';
        }
    }

    // Hide help modal
    hideHelpModal() {
        const modal = document.getElementById('help-modal');
        if (modal) {
            modal.classList.add('hidden');
            document.body.style.overflow = 'auto';
        }
    }

    // Download image
    async downloadImage(btn) {
        const imageId = btn.dataset.imageId;
        if (!imageId) return;

        try {
            const link = document.createElement('a');
            link.href = `/download/${imageId}`;
            link.click();
        } catch (error) {
            this.showToast('Failed to download image', 'error');
        }
    }

    // Upscale image
    async upscaleImage(btn) {
        const imageId = btn.dataset.imageId;
        if (!imageId) return;

        if (this.currentCredits < 2) {
            this.showToast('Not enough credits for upscaling (2 credits required)', 'error');
            return;
        }

        const originalText = btn.innerHTML;
        btn.disabled = true;
        btn.innerHTML = '<div class="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>';

        try {
            const response = await fetch(`/upscale/${imageId}`, {
                method: 'POST'
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || 'Upscale failed');
            }

            // Update credits
            this.currentCredits = result.credits_left;
            this.updateCreditsDisplay();

            // Create download link for upscaled image
            const link = document.createElement('a');
            link.href = `/download/${result.upscaled_image.id}`;
            link.click();

            this.showToast('Image upscaled successfully!', 'success');

        } catch (error) {
            console.error('Upscale error:', error);
            this.showToast(error.message || 'Failed to upscale image', 'error');
        } finally {
            btn.disabled = false;
            btn.innerHTML = originalText;
        }
    }

    // Regenerate image with same parameters
    async regenerateImage(btn) {
        try {
            const params = JSON.parse(btn.dataset.params);
            
            // Populate form with parameters
            document.getElementById('prompt').value = params.prompt || '';
            document.getElementById('negative-prompt').value = params.negative_prompt || '';
            document.getElementById('style').value = params.style || 'poster';
            document.getElementById('guidance-scale').value = params.guidance_scale || 7;
            document.getElementById('steps').value = params.steps || 30;
            document.getElementById('seed').value = ''; // Clear seed for new random generation
            document.getElementById('num-images').value = params.num_images || 1;

            // Update slider displays
            document.getElementById('guidance-value').textContent = params.guidance_scale || 7;
            document.getElementById('steps-value').textContent = params.steps || 30;

            // Update character count
            const charCount = document.getElementById('char-count');
            if (charCount) {
                charCount.textContent = (params.prompt || '').length;
            }

            // Trigger generation
            const form = document.getElementById('generate-form');
            if (form) {
                form.dispatchEvent(new Event('submit'));
            }

        } catch (error) {
            this.showToast('Failed to regenerate image', 'error');
        }
    }

    // Add item to history
    addToHistory(item) {
        // Add to beginning of history
        this.history.unshift(item);

        // Keep only last 10 items
        this.history = this.history.slice(0, 10);

        // Save to localStorage
        localStorage.setItem('imagegene_history', JSON.stringify(this.history));

        // Update history display
        this.loadHistory();
    }

    // Load and display history
    loadHistory() {
        const historyList = document.getElementById('history-list');
        if (!historyList) return;

        if (this.history.length === 0) {
            historyList.innerHTML = `
                <div class="text-sm text-gray-500 text-center py-8">
                    No images generated yet
                </div>
            `;
            return;
        }

        historyList.innerHTML = this.history.map((item, index) => `
            <div class="history-item p-3 border border-gray-200 rounded-lg" data-index="${index}">
                <div class="flex space-x-3">
                    <img 
                        src="${item.images[0].url}" 
                        alt="History thumbnail"
                        class="w-12 h-12 object-cover rounded-lg flex-shrink-0"
                    >
                    <div class="flex-1 min-w-0">
                        <p class="text-sm font-medium text-gray-900 truncate">
                            ${item.prompt.substring(0, 40)}${item.prompt.length > 40 ? '...' : ''}
                        </p>
                        <p class="text-xs text-gray-500 capitalize">
                            ${item.style} • ${new Date(item.timestamp).toLocaleDateString()}
                        </p>
                    </div>
                </div>
            </div>
        `).join('');
    }

    // Load history item
    loadHistoryItem(element) {
        const index = parseInt(element.dataset.index);
        const item = this.history[index];
        
        if (!item) return;

        // Display the images from this history item
        this.displayImages(item.images);

        // Optionally populate the form with the parameters
        if (item.images[0] && item.images[0].params) {
            const params = item.images[0].params;
            document.getElementById('prompt').value = params.prompt || '';
            document.getElementById('negative-prompt').value = params.negative_prompt || '';
            document.getElementById('style').value = params.style || 'poster';
        }
    }

    // Update credits display
    async updateCreditsDisplay() {
        try {
            const response = await fetch('/credits');
            const result = await response.json();
            this.currentCredits = result.credits_left;
            
            const display = document.getElementById('credits-display');
            if (display) {
                display.textContent = `${this.currentCredits} credits`;
            }
        } catch (error) {
            console.error('Failed to fetch credits:', error);
        }
    }

    // Show toast notification
    showToast(message, type = 'info') {
        const container = document.getElementById('toast-container');
        if (!container) return;

        const toast = document.createElement('div');
        const bgColor = type === 'success' ? 'bg-green-500' : type === 'error' ? 'bg-red-500' : 'bg-blue-500';
        
        toast.className = `${bgColor} text-white px-6 py-3 rounded-lg shadow-lg flex items-center space-x-2 toast-enter`;
        toast.innerHTML = `
            <i data-feather="${type === 'success' ? 'check-circle' : type === 'error' ? 'alert-circle' : 'info'}" class="w-5 h-5"></i>
            <span>${message}</span>
        `;

        container.appendChild(toast);
        feather.replace();

        // Animate in
        setTimeout(() => {
            toast.classList.remove('toast-enter');
            toast.classList.add('toast-enter-active');
        }, 10);

        // Remove after 5 seconds
        setTimeout(() => {
            toast.classList.remove('toast-enter-active');
            toast.classList.add('toast-exit-active');
            setTimeout(() => {
                if (toast.parentNode) {
                    toast.parentNode.removeChild(toast);
                }
            }, 300);
        }, 5000);
    }
}

// Initialize the app
window.ImageGeneApp = new ImageGeneApp();
