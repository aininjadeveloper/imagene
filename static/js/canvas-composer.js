/**
 * Canvas Composer - HTML5 Canvas Image Composition System
 * Allows overlaying author photos onto generated artwork with full customization
 */

class CanvasComposer {
    constructor(canvasId) {
        this.canvas = document.getElementById(canvasId);
        this.ctx = this.canvas.getContext('2d');
        this.baseImage = null;
        this.authorImage = null;
        this.isDragging = false;
        this.dragOffset = { x: 0, y: 0 };
        
        // Default settings
        this.settings = {
            size: 20,            // Percentage of canvas width
            position: 'bottom-right',
            padding: 3,          // Percentage padding
            borderRadius: 12,    // Border radius in pixels
            opacity: 1.0,        // Author image opacity
            circular: false,     // Circular mask
            borderWidth: 0,      // Border width
            borderColor: '#ffffff',
            // Text settings
            authorText: '',      // Text to display
            textSize: 'medium',  // small, medium, large
            textColor: '#ffffff',
            textShadow: true
        };
        
        // Author image position (will be calculated)
        this.authorPos = { x: 0, y: 0 };
        this.authorSize = { width: 0, height: 0 };
        
        this.setupEventListeners();
    }
    
    setupEventListeners() {
        // Mouse events for dragging
        this.canvas.addEventListener('mousedown', this.handleMouseDown.bind(this));
        this.canvas.addEventListener('mousemove', this.handleMouseMove.bind(this));
        this.canvas.addEventListener('mouseup', this.handleMouseUp.bind(this));
        this.canvas.addEventListener('mouseleave', this.handleMouseUp.bind(this));
        
        // Touch events for mobile
        this.canvas.addEventListener('touchstart', this.handleTouchStart.bind(this));
        this.canvas.addEventListener('touchmove', this.handleTouchMove.bind(this));
        this.canvas.addEventListener('touchend', this.handleTouchEnd.bind(this));
    }
    
    async loadBaseImage(imageUrl) {
        return new Promise((resolve, reject) => {
            const img = new Image();
            img.crossOrigin = 'anonymous';
            img.onload = () => {
                this.baseImage = img;
                this.resizeCanvas();
                this.render();
                resolve();
            };
            img.onerror = reject;
            img.src = imageUrl;
        });
    }
    
    async loadAuthorImage(file) {
        return new Promise((resolve, reject) => {
            const img = new Image();
            const reader = new FileReader();
            
            reader.onload = (e) => {
                img.onload = () => {
                    this.authorImage = img;
                    this.calculateAuthorPosition();
                    this.render();
                    resolve();
                };
                img.onerror = reject;
                img.src = e.target.result;
            };
            reader.onerror = reject;
            reader.readAsDataURL(file);
        });
    }
    
    resizeCanvas() {
        if (!this.baseImage) return;
        
        // Calculate canvas size to fit the container while maintaining aspect ratio
        const maxWidth = Math.min(800, window.innerWidth - 100);
        const maxHeight = 600;
        
        const baseAspect = this.baseImage.width / this.baseImage.height;
        
        let canvasWidth, canvasHeight;
        
        if (baseAspect > maxWidth / maxHeight) {
            canvasWidth = maxWidth;
            canvasHeight = maxWidth / baseAspect;
        } else {
            canvasHeight = maxHeight;
            canvasWidth = maxHeight * baseAspect;
        }
        
        this.canvas.width = canvasWidth;
        this.canvas.height = canvasHeight;
        this.canvas.style.width = `${canvasWidth}px`;
        this.canvas.style.height = `${canvasHeight}px`;
    }
    
    calculateAuthorPosition() {
        if (!this.authorImage) return;
        
        const canvasWidth = this.canvas.width;
        const canvasHeight = this.canvas.height;
        const padding = (this.settings.padding / 100) * Math.min(canvasWidth, canvasHeight);
        
        // Calculate author image size
        const authorAspect = this.authorImage.width / this.authorImage.height;
        const targetSize = (this.settings.size / 100) * canvasWidth;
        
        if (authorAspect > 1) {
            this.authorSize.width = targetSize;
            this.authorSize.height = targetSize / authorAspect;
        } else {
            this.authorSize.height = targetSize;
            this.authorSize.width = targetSize * authorAspect;
        }
        
        // Calculate position based on settings
        switch (this.settings.position) {
            case 'bottom-left':
                this.authorPos.x = padding;
                this.authorPos.y = canvasHeight - this.authorSize.height - padding;
                break;
            case 'bottom-center':
                this.authorPos.x = (canvasWidth - this.authorSize.width) / 2;
                this.authorPos.y = canvasHeight - this.authorSize.height - padding;
                break;
            case 'bottom-right':
            default:
                this.authorPos.x = canvasWidth - this.authorSize.width - padding;
                this.authorPos.y = canvasHeight - this.authorSize.height - padding;
                break;
        }
    }
    
    render() {
        if (!this.baseImage) return;
        
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        // Draw base image
        this.ctx.drawImage(this.baseImage, 0, 0, this.canvas.width, this.canvas.height);
        
        // Draw author image if loaded
        if (this.authorImage) {
            this.drawAuthorImage();
        }
    }
    
    drawAuthorImage() {
        this.ctx.save();
        
        // Set opacity
        this.ctx.globalAlpha = this.settings.opacity;
        
        const x = this.authorPos.x;
        const y = this.authorPos.y;
        const width = this.authorSize.width;
        const height = this.authorSize.height;
        
        // Create clipping path
        this.ctx.beginPath();
        
        if (this.settings.circular) {
            // Circular mask
            const radius = Math.min(width, height) / 2;
            const centerX = x + width / 2;
            const centerY = y + height / 2;
            this.ctx.arc(centerX, centerY, radius, 0, Math.PI * 2);
        } else {
            // Rounded rectangle mask
            this.createRoundedRectPath(x, y, width, height, this.settings.borderRadius);
        }
        
        this.ctx.clip();
        
        // Draw author image
        this.ctx.drawImage(this.authorImage, x, y, width, height);
        
        this.ctx.restore();
        
        // Draw border if enabled
        if (this.settings.borderWidth > 0) {
            this.ctx.save();
            this.ctx.strokeStyle = this.settings.borderColor;
            this.ctx.lineWidth = this.settings.borderWidth;
            
            this.ctx.beginPath();
            if (this.settings.circular) {
                const radius = Math.min(width, height) / 2;
                const centerX = x + width / 2;
                const centerY = y + height / 2;
                this.ctx.arc(centerX, centerY, radius - this.settings.borderWidth / 2, 0, Math.PI * 2);
            } else {
                this.createRoundedRectPath(
                    x + this.settings.borderWidth / 2, 
                    y + this.settings.borderWidth / 2, 
                    width - this.settings.borderWidth, 
                    height - this.settings.borderWidth, 
                    this.settings.borderRadius
                );
            }
            this.ctx.stroke();
            this.ctx.restore();
        }
        
        // Draw author text if provided
        if (this.settings.authorText && this.settings.authorText.trim()) {
            this.drawAuthorText(x, y, width, height);
        }
    }
    
    drawAuthorText(photoX, photoY, photoWidth, photoHeight) {
        this.ctx.save();
        
        // Calculate font size based on canvas size and text size setting
        let fontSize;
        const canvasSize = Math.min(this.canvas.width, this.canvas.height);
        
        switch (this.settings.textSize) {
            case 'small':
                fontSize = Math.max(12, canvasSize * 0.02);
                break;
            case 'large':
                fontSize = Math.max(20, canvasSize * 0.04);
                break;
            default: // medium
                fontSize = Math.max(16, canvasSize * 0.03);
                break;
        }
        
        this.ctx.font = `${fontSize}px Inter, system-ui, sans-serif`;
        this.ctx.textAlign = 'center';
        this.ctx.textBaseline = 'top';
        
        // Calculate text position (below the photo)
        const textX = photoX + photoWidth / 2;
        const textY = photoY + photoHeight + 8; // 8px gap below photo
        
        // Draw text shadow if enabled
        if (this.settings.textShadow) {
            this.ctx.fillStyle = 'rgba(0, 0, 0, 0.7)';
            this.ctx.fillText(this.settings.authorText, textX + 1, textY + 1);
        }
        
        // Draw main text
        this.ctx.fillStyle = this.settings.textColor;
        this.ctx.fillText(this.settings.authorText, textX, textY);
        
        this.ctx.restore();
    }

    createRoundedRectPath(x, y, width, height, radius) {
        radius = Math.min(radius, width / 2, height / 2);
        this.ctx.moveTo(x + radius, y);
        this.ctx.lineTo(x + width - radius, y);
        this.ctx.quadraticCurveTo(x + width, y, x + width, y + radius);
        this.ctx.lineTo(x + width, y + height - radius);
        this.ctx.quadraticCurveTo(x + width, y + height, x + width - radius, y + height);
        this.ctx.lineTo(x + radius, y + height);
        this.ctx.quadraticCurveTo(x, y + height, x, y + height - radius);
        this.ctx.lineTo(x, y + radius);
        this.ctx.quadraticCurveTo(x, y, x + radius, y);
    }
    
    // Mouse event handlers
    handleMouseDown(e) {
        if (!this.authorImage) return;
        
        const rect = this.canvas.getBoundingClientRect();
        const mouseX = e.clientX - rect.left;
        const mouseY = e.clientY - rect.top;
        
        // Scale mouse coordinates to canvas coordinates
        const scaleX = this.canvas.width / rect.width;
        const scaleY = this.canvas.height / rect.height;
        const canvasX = mouseX * scaleX;
        const canvasY = mouseY * scaleY;
        
        // Check if mouse is over author image
        if (this.isPointInAuthorImage(canvasX, canvasY)) {
            this.isDragging = true;
            this.dragOffset.x = canvasX - this.authorPos.x;
            this.dragOffset.y = canvasY - this.authorPos.y;
            this.canvas.style.cursor = 'grabbing';
        }
    }
    
    handleMouseMove(e) {
        if (!this.authorImage) return;
        
        const rect = this.canvas.getBoundingClientRect();
        const mouseX = e.clientX - rect.left;
        const mouseY = e.clientY - rect.top;
        
        const scaleX = this.canvas.width / rect.width;
        const scaleY = this.canvas.height / rect.height;
        const canvasX = mouseX * scaleX;
        const canvasY = mouseY * scaleY;
        
        if (this.isDragging) {
            // Update author position
            this.authorPos.x = canvasX - this.dragOffset.x;
            this.authorPos.y = canvasY - this.dragOffset.y;
            
            // Keep within canvas bounds
            this.authorPos.x = Math.max(0, Math.min(this.authorPos.x, this.canvas.width - this.authorSize.width));
            this.authorPos.y = Math.max(0, Math.min(this.authorPos.y, this.canvas.height - this.authorSize.height));
            
            this.render();
        } else {
            // Update cursor
            if (this.isPointInAuthorImage(canvasX, canvasY)) {
                this.canvas.style.cursor = 'grab';
            } else {
                this.canvas.style.cursor = 'default';
            }
        }
    }
    
    handleMouseUp() {
        this.isDragging = false;
        this.canvas.style.cursor = 'default';
    }
    
    // Touch event handlers
    handleTouchStart(e) {
        e.preventDefault();
        const touch = e.touches[0];
        this.handleMouseDown({
            clientX: touch.clientX,
            clientY: touch.clientY
        });
    }
    
    handleTouchMove(e) {
        e.preventDefault();
        const touch = e.touches[0];
        this.handleMouseMove({
            clientX: touch.clientX,
            clientY: touch.clientY
        });
    }
    
    handleTouchEnd(e) {
        e.preventDefault();
        this.handleMouseUp();
    }
    
    isPointInAuthorImage(x, y) {
        return x >= this.authorPos.x && 
               x <= this.authorPos.x + this.authorSize.width &&
               y >= this.authorPos.y && 
               y <= this.authorPos.y + this.authorSize.height;
    }
    
    updateSetting(key, value) {
        if (this.settings.hasOwnProperty(key)) {
            this.settings[key] = value;
            
            // Recalculate position and size if necessary
            if (['size', 'position', 'padding'].includes(key)) {
                this.calculateAuthorPosition();
            }
            
            this.render();
        }
    }
    
    downloadImage(filename, format = 'png') {
        const link = document.createElement('a');
        const mimeType = format === 'jpeg' ? 'image/jpeg' : 'image/png';
        const quality = format === 'jpeg' ? 0.9 : undefined;
        
        link.download = `${filename}.${format}`;
        link.href = this.canvas.toDataURL(mimeType, quality);
        link.click();
    }
    
    reset() {
        this.baseImage = null;
        this.authorImage = null;
        this.isDragging = false;
        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
        
        // Reset settings to default
        this.settings = {
            size: 20,
            position: 'bottom-right',
            padding: 3,
            borderRadius: 12,
            opacity: 1.0,
            circular: false,
            borderWidth: 0,
            borderColor: '#ffffff'
        };
    }
    
    getComposedImageBlob(format = 'png', quality = 0.9) {
        return new Promise(resolve => {
            const mimeType = format === 'jpeg' ? 'image/jpeg' : 'image/png';
            this.canvas.toBlob(resolve, mimeType, quality);
        });
    }
}

// Global composer instance
let composer = null;

// Initialize composer when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    // Create composer instance
    composer = new CanvasComposer('composition-canvas');
    
    // Make it globally accessible
    window.composer = composer;
});

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CanvasComposer;
}