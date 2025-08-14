// Canvas Composer for Author Photo Overlay
class CanvasComposer {
    constructor() {
        this.authorPhoto = null;
        this.generatedImage = null;
        this.overlayPosition = 'bottom-right';
        this.overlaySize = 0.25;
        this.overlayOpacity = 0.9;
        this.setupEventListeners();
    }

    setupEventListeners() {
        // Text-to-image section
        const authorPhotoInput = document.getElementById('author-photo-input');
        if (authorPhotoInput) {
            authorPhotoInput.addEventListener('change', (e) => this.handlePhotoUpload(e, 'text-to-image'));
        }

        // Image-to-image section
        const authorPhotoInputImg2img = document.getElementById('author-photo-input-img2img');
        if (authorPhotoInputImg2img) {
            authorPhotoInputImg2img.addEventListener('change', (e) => this.handlePhotoUpload(e, 'image-to-image'));
        }

        // Controls for text-to-image
        this.setupControls('');
        // Controls for image-to-image
        this.setupControls('-img2img');
    }

    setupControls(suffix) {
        const positionSelect = document.getElementById(`overlay-position${suffix}`);
        const sizeRange = document.getElementById(`overlay-size${suffix}`);
        const opacityRange = document.getElementById(`overlay-opacity${suffix}`);
        const applyBtn = document.getElementById(`apply-overlay-btn${suffix}`);

        if (positionSelect) {
            positionSelect.addEventListener('change', (e) => {
                this.overlayPosition = e.target.value;
                this.updatePreview(suffix);
            });
        }

        if (sizeRange) {
            sizeRange.addEventListener('input', (e) => {
                this.overlaySize = parseFloat(e.target.value);
                this.updatePreview(suffix);
            });
        }

        if (opacityRange) {
            opacityRange.addEventListener('input', (e) => {
                this.overlayOpacity = parseFloat(e.target.value);
                this.updatePreview(suffix);
            });
        }

        if (applyBtn) {
            applyBtn.addEventListener('click', () => this.applyOverlay(suffix));
        }
    }

    handlePhotoUpload(event, mode) {
        const file = event.target.files[0];
        if (!file) return;

        // Validate file type
        if (!file.type.startsWith('image/')) {
            alert('Please select a valid image file.');
            return;
        }

        // Validate file size (10MB)
        if (file.size > 10 * 1024 * 1024) {
            alert('File size must be less than 10MB.');
            return;
        }

        const reader = new FileReader();
        reader.onload = (e) => {
            const img = new Image();
            img.onload = () => {
                this.authorPhoto = img;
                this.showOverlayControls(mode);
                this.updatePreview(mode === 'image-to-image' ? '-img2img' : '');
            };
            img.src = e.target.result;
        };
        reader.readAsDataURL(file);
    }

    showOverlayControls(mode) {
        const suffix = mode === 'image-to-image' ? '-img2img' : '';
        const controls = document.getElementById(`overlay-controls${suffix}`);
        if (controls) {
            controls.style.display = 'block';
        }
    }

    updatePreview(suffix) {
        if (!this.authorPhoto) return;

        // Try to find the main composition canvas first
        let canvas = document.getElementById('composition-canvas');
        if (!canvas) {
            canvas = document.getElementById(`overlay-preview-canvas${suffix}`);
        }
        
        const placeholder = document.getElementById(`preview-placeholder${suffix}`);
        
        if (!canvas) return;

        // Show canvas, hide placeholder
        canvas.style.display = 'block';
        if (placeholder) placeholder.style.display = 'none';

        const ctx = canvas.getContext('2d');
        
        // Set canvas size properly if we have generated image
        if (this.generatedImage) {
            const displayWidth = Math.min(500, this.generatedImage.width);
            const displayHeight = (displayWidth / this.generatedImage.width) * this.generatedImage.height;
            
            canvas.width = displayWidth;
            canvas.height = displayHeight;
        } else {
            // Default size for preview
            canvas.width = 400;
            canvas.height = 400;
        }
        
        // Create a sample background if no generated image exists
        if (!this.generatedImage) {
            // Create a sample background
            ctx.fillStyle = '#f3f4f6';
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            
            // Add sample text
            ctx.fillStyle = '#6b7280';
            ctx.font = '16px Arial';
            ctx.textAlign = 'center';
            ctx.fillText('Generated image will appear here', canvas.width / 2, canvas.height / 2);
        } else {
            // Draw the generated image
            ctx.drawImage(this.generatedImage, 0, 0, canvas.width, canvas.height);
        }

        // Apply author photo overlay with current settings
        this.drawOverlay(ctx, canvas);
    }

    drawOverlay(ctx, canvas) {
        if (!this.authorPhoto) return;

        const canvasWidth = canvas.width;
        const canvasHeight = canvas.height;
        
        // Calculate overlay dimensions
        const overlayWidth = canvasWidth * this.overlaySize;
        const overlayHeight = (this.authorPhoto.height / this.authorPhoto.width) * overlayWidth;
        
        // Calculate position
        let x, y;
        const padding = canvasWidth * 0.03; // 3% padding
        
        switch (this.overlayPosition) {
            case 'top-left':
                x = padding;
                y = padding;
                break;
            case 'top-right':
                x = canvasWidth - overlayWidth - padding;
                y = padding;
                break;
            case 'bottom-left':
                x = padding;
                y = canvasHeight - overlayHeight - padding;
                break;
            case 'bottom-right':
                x = canvasWidth - overlayWidth - padding;
                y = canvasHeight - overlayHeight - padding;
                break;
            case 'center':
                x = (canvasWidth - overlayWidth) / 2;
                y = (canvasHeight - overlayHeight) / 2;
                break;
        }

        // Save context state
        ctx.save();
        
        // Set opacity
        ctx.globalAlpha = this.overlayOpacity;
        
        // Create circular mask for author photo
        ctx.beginPath();
        const radius = Math.min(overlayWidth, overlayHeight) / 2;
        const centerX = x + overlayWidth / 2;
        const centerY = y + overlayHeight / 2;
        ctx.arc(centerX, centerY, radius, 0, 2 * Math.PI);
        ctx.closePath();
        ctx.clip();
        
        // Draw author photo
        ctx.drawImage(this.authorPhoto, x, y, overlayWidth, overlayHeight);
        
        // Restore context
        ctx.restore();
        
        // Add subtle border
        ctx.save();
        ctx.globalAlpha = this.overlayOpacity * 0.8;
        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.arc(centerX, centerY, radius, 0, 2 * Math.PI);
        ctx.stroke();
        ctx.restore();
    }

    setGeneratedImage(imageUrl, suffix = '') {
        const img = new Image();
        img.crossOrigin = 'anonymous';
        img.onload = () => {
            this.generatedImage = img;
            this.updatePreview(suffix);
            
            // Automatically show author photo overlay controls if photo is uploaded
            if (this.authorPhoto) {
                const applyBtn = document.getElementById(`apply-overlay-btn${suffix}`);
                if (applyBtn) {
                    applyBtn.style.display = 'block';
                }
                
                // Show overlay controls automatically
                const overlaySection = document.getElementById('author-overlay-section');
                const transformControls = document.getElementById('transform-controls');
                const canvasPreview = document.getElementById('canvas-preview-area');
                if (overlaySection) overlaySection.classList.remove('hidden');
                if (transformControls && this.authorPhoto) transformControls.classList.remove('hidden');
                if (canvasPreview && this.authorPhoto) canvasPreview.classList.remove('hidden');
            }
            
            // Show the canvas preview area and trigger update
            const canvasPreview = document.getElementById('canvas-preview-area');
            const transformControls = document.getElementById('transform-controls');
            if (canvasPreview && this.authorPhoto) {
                canvasPreview.classList.remove('hidden');
                if (transformControls) transformControls.classList.remove('hidden');
                
                // Auto-update the canvas preview
                setTimeout(() => this.updatePreview(suffix), 200);
            }
        };
        img.src = imageUrl;
    }

    async applyOverlay(suffix) {
        if (!this.authorPhoto || !this.generatedImage) {
            this.showNotification('Please upload an author photo and generate an image first.', 'error');
            return;
        }

        try {
            // Create a high-resolution canvas for the final output
            const outputCanvas = document.createElement('canvas');
            outputCanvas.width = this.generatedImage.width;
            outputCanvas.height = this.generatedImage.height;
            const ctx = outputCanvas.getContext('2d');

            // Draw the generated image
            ctx.drawImage(this.generatedImage, 0, 0);

            // Apply overlay at original resolution
            this.drawOverlay(ctx, outputCanvas);

            // Convert to blob and download
            outputCanvas.toBlob((blob) => {
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `image-with-author-overlay-${Date.now()}.png`;
                document.body.appendChild(a);
                a.click();
                document.body.removeChild(a);
                URL.revokeObjectURL(url);
                
                // Show success message
                this.showNotification('Author photo overlay applied and downloaded successfully!', 'success');
            }, 'image/png');

        } catch (error) {
            console.error('Error applying overlay:', error);
            this.showNotification('Error applying overlay. Please try again.', 'error');
        }
    }

    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `fixed top-4 right-4 px-6 py-3 rounded-lg text-white z-50 transform transition-all duration-300 translate-x-full ${
            type === 'success' ? 'bg-green-500' : 
            type === 'error' ? 'bg-red-500' : 'bg-blue-500'
        }`;
        notification.textContent = message;
        
        document.body.appendChild(notification);
        
        // Animate in
        setTimeout(() => {
            notification.classList.remove('translate-x-full');
        }, 100);
        
        // Remove after 3 seconds
        setTimeout(() => {
            notification.classList.add('translate-x-full');
            setTimeout(() => {
                if (notification.parentNode) {
                    notification.parentNode.removeChild(notification);
                }
            }, 300);
        }, 3000);
    }
}

// Initialize canvas composer when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    window.canvasComposer = new CanvasComposer();
});

// Integration with existing image generation (hook into main.js functions)
function hookIntoExistingImageGeneration() {
    // Wait for main.js to load and then hook into image generation
    const checkForImageGeneration = setInterval(() => {
        // Check if there's a generated image in the results gallery
        const resultImages = document.querySelectorAll('#gallery-grid img, .generated-image, #image-result img, .image-result img');
        if (resultImages.length > 0) {
            const latestImage = resultImages[resultImages.length - 1];
            if (latestImage && latestImage.src && window.canvasComposer) {
                const suffix = document.getElementById('image-to-image-form').style.display !== 'none' ? '-img2img' : '';
                window.canvasComposer.setGeneratedImage(latestImage.src, suffix);
                
                // Show notification that image is ready for overlay
                if (window.canvasComposer.authorPhoto) {
                    window.canvasComposer.showNotification('Generated image ready for author photo overlay!', 'success');
                }
            }
        }
    }, 1000);
    
    // Also listen for successful generation events
    document.addEventListener('imageGenerated', (event) => {
        if (event.detail && event.detail.image_url && window.canvasComposer) {
            const suffix = document.getElementById('image-to-image-form').style.display !== 'none' ? '-img2img' : '';
            window.canvasComposer.setGeneratedImage(event.detail.image_url, suffix);
            
            // Automatically show canvas composer if author photo is ready
            if (window.canvasComposer.authorPhoto) {
                window.canvasComposer.showNotification('Author photo overlay ready to apply!', 'success');
            }
        }
    });
}

// Initialize integration
document.addEventListener('DOMContentLoaded', hookIntoExistingImageGeneration);