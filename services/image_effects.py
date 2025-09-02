"""
Image effects service for adding author photos, watermarks, and other post-processing effects
"""
import os
import io
import logging
from PIL import Image, ImageDraw, ImageFont
import base64

logger = logging.getLogger(__name__)

class ImageEffectsService:
    def __init__(self):
        self.default_font_size = 24
        self.watermark_opacity = 0.3
        
    def add_author_photo(self, image_bytes, author_photo_bytes, position="bottom-right", size_ratio=0.1):
        """
        Add an author photo as a circular overlay to the image
        
        Args:
            image_bytes: Original image bytes
            author_photo_bytes: Author photo bytes
            position: Position for the author photo ("bottom-right", "bottom-left", "top-right", "top-left")
            size_ratio: Size of author photo relative to main image (0.05 - 0.2)
        
        Returns:
            bytes: Modified image with author photo
        """
        try:
            # Open main image
            main_img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
            
            # Open author photo
            author_img = Image.open(io.BytesIO(author_photo_bytes)).convert("RGBA")
            
            # Calculate author photo size
            main_width, main_height = main_img.size
            author_size = int(min(main_width, main_height) * size_ratio)
            
            # Resize author photo to circular
            author_img = author_img.resize((author_size, author_size), Image.Resampling.LANCZOS)
            
            # Create circular mask
            mask = Image.new('L', (author_size, author_size), 0)
            draw = ImageDraw.Draw(mask)
            draw.ellipse((0, 0, author_size, author_size), fill=255)
            
            # Apply circular mask to author photo
            circular_author = Image.new('RGBA', (author_size, author_size), (0, 0, 0, 0))
            circular_author.paste(author_img, (0, 0))
            circular_author.putalpha(mask)
            
            # Calculate position
            margin = 20
            if position == "bottom-right":
                x = main_width - author_size - margin
                y = main_height - author_size - margin
            elif position == "bottom-left":
                x = margin
                y = main_height - author_size - margin
            elif position == "top-right":
                x = main_width - author_size - margin
                y = margin
            elif position == "top-left":
                x = margin
                y = margin
            else:
                # Default to bottom-right
                x = main_width - author_size - margin
                y = main_height - author_size - margin
            
            # Paste author photo onto main image
            main_img.paste(circular_author, (x, y), circular_author)
            
            # Convert back to RGB for JPEG/PNG compatibility
            if main_img.mode == 'RGBA':
                background = Image.new('RGB', main_img.size, (255, 255, 255))
                background.paste(main_img, mask=main_img.split()[-1])
                main_img = background
            
            # Save to bytes
            output_buffer = io.BytesIO()
            main_img.save(output_buffer, format='PNG', quality=95)
            
            return output_buffer.getvalue()
            
        except Exception as e:
            logger.error(f"Error adding author photo: {e}")
            raise
    
    def add_text_watermark(self, image_bytes, text, position="bottom-right", opacity=0.3):
        """
        Add a text watermark to the image
        
        Args:
            image_bytes: Original image bytes
            text: Watermark text
            position: Position for the watermark
            opacity: Opacity of the watermark (0.0 - 1.0)
        
        Returns:
            bytes: Modified image with text watermark
        """
        try:
            # Open image
            img = Image.open(io.BytesIO(image_bytes)).convert("RGBA")
            
            # Create a transparent overlay
            overlay = Image.new('RGBA', img.size, (255, 255, 255, 0))
            draw = ImageDraw.Draw(overlay)
            
            # Try to use a better font, fallback to default
            try:
                font = ImageFont.truetype("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf", self.default_font_size)
            except:
                try:
                    font = ImageFont.truetype("arial.ttf", self.default_font_size)
                except:
                    font = ImageFont.load_default()
            
            # Get text dimensions
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            
            # Calculate position
            margin = 20
            if position == "bottom-right":
                x = img.width - text_width - margin
                y = img.height - text_height - margin
            elif position == "bottom-left":
                x = margin
                y = img.height - text_height - margin
            elif position == "top-right":
                x = img.width - text_width - margin
                y = margin
            elif position == "top-left":
                x = margin
                y = margin
            elif position == "center":
                x = (img.width - text_width) // 2
                y = (img.height - text_height) // 2
            else:
                x = img.width - text_width - margin
                y = img.height - text_height - margin
            
            # Add semi-transparent background for text
            padding = 10
            bg_color = (0, 0, 0, int(128 * opacity))
            draw.rectangle([x-padding, y-padding, x+text_width+padding, y+text_height+padding], 
                         fill=bg_color)
            
            # Draw text
            text_color = (255, 255, 255, int(255 * opacity))
            draw.text((x, y), text, font=font, fill=text_color)
            
            # Combine with original image
            combined = Image.alpha_composite(img, overlay)
            
            # Convert back to RGB
            if combined.mode == 'RGBA':
                background = Image.new('RGB', combined.size, (255, 255, 255))
                background.paste(combined, mask=combined.split()[-1])
                combined = background
            
            # Save to bytes
            output_buffer = io.BytesIO()
            combined.save(output_buffer, format='PNG', quality=95)
            
            return output_buffer.getvalue()
            
        except Exception as e:
            logger.error(f"Error adding text watermark: {e}")
            raise
    
    def create_image_preview(self, image_bytes, max_size=(800, 600)):
        """
        Create a preview version of the image (smaller size for quick loading)
        
        Args:
            image_bytes: Original image bytes
            max_size: Maximum dimensions for preview
        
        Returns:
            str: Base64 encoded preview image for direct embedding
        """
        try:
            img = Image.open(io.BytesIO(image_bytes))
            
            # Calculate new size maintaining aspect ratio
            img.thumbnail(max_size, Image.Resampling.LANCZOS)
            
            # Save as base64 for direct embedding
            buffer = io.BytesIO()
            img.save(buffer, format='PNG', quality=85)
            
            # Encode as base64
            img_base64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            return f"data:image/png;base64,{img_base64}"
            
        except Exception as e:
            logger.error(f"Error creating image preview: {e}")
            raise

# Global instance
image_effects_service = ImageEffectsService()