"""
Icon utilities for generating Android launcher icons from PNG files.
"""

import os
from PIL import Image, ImageDraw


def create_default_icon(output_path: str) -> bool:
    """
    Create a default Android icon (green robot on dark background).
    
    Args:
        output_path: Path where the PNG will be saved
        
    Returns:
        True if successful
    """
    # Create 512x512 image with dark background
    size = 512
    img = Image.new('RGBA', (size, size), (30, 30, 30, 255))
    draw = ImageDraw.Draw(img)
    
    # Draw a simple circle in the center (teal color like Android)
    margin = 80
    draw.ellipse(
        [margin, margin, size - margin, size - margin],
        fill=(3, 218, 198, 255)  # Teal #03DAC6
    )
    
    # Draw a simple "A" letter in white
    center = size // 2
    font_size = 200
    
    # Simple triangle shape for "A"
    top = (center, margin + 60)
    bottom_left = (center - 80, size - margin - 40)
    bottom_right = (center + 80, size - margin - 40)
    draw.polygon([top, bottom_left, bottom_right], fill=(255, 255, 255, 255))
    
    # Horizontal bar of "A"
    bar_y = size // 2 + 20
    bar_height = 25
    bar_left = center - 50
    bar_right = center + 50
    draw.rectangle([bar_left, bar_y, bar_right, bar_y + bar_height], fill=(255, 255, 255, 255))
    
    # Save the icon
    img.save(output_path, 'PNG')
    return True


def crop_to_square(image: Image.Image) -> Image.Image:
    """Crop image to square using center crop."""
    width, height = image.size
    min_dim = min(width, height)
    
    left = (width - min_dim) // 2
    top = (height - min_dim) // 2
    right = left + min_dim
    bottom = top + min_dim
    
    return image.crop((left, top, right, bottom))


def create_round_icon(image: Image.Image, size: int) -> Image.Image:
    """Create a circular/round version of the icon."""
    # Resize to target size
    img = image.resize((size, size), Image.Resampling.LANCZOS)
    
    # Create a mask for circular shape
    mask = Image.new('L', (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size, size), fill=255)
    
    # Apply mask to image
    if img.mode != 'RGBA':
        img = img.convert('RGBA')
    
    result = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    result.paste(img, (0, 0), mask)
    
    return result


def generate_launcher_icons(png_path: str, output_dir: str):
    """
    Generate Android launcher icons for all densities.
    
    Args:
        png_path: Path to source PNG file
        output_dir: Base directory for mipmap folders
    """
    # Load and prepare source image
    with Image.open(png_path) as img:
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
        
        # Crop to square
        img = crop_to_square(img)
    
    # Density configurations: (folder_name, size_in_px)
    densities = [
        ('mipmap-mdpi', 48),
        ('mipmap-hdpi', 72),
        ('mipmap-xhdpi', 96),
        ('mipmap-xxhdpi', 144),
        ('mipmap-xxxhdpi', 192),
    ]
    
    for folder_name, size in densities:
        density_dir = os.path.join(output_dir, folder_name)
        os.makedirs(density_dir, exist_ok=True)
        
        # Resize for this density
        resized = img.resize((size, size), Image.Resampling.LANCZOS)
        
        # Save regular launcher icon
        regular_path = os.path.join(density_dir, 'ic_launcher.png')
        resized.save(regular_path, 'PNG')
        
        # Create and save round launcher icon
        round_icon = create_round_icon(img, size)
        round_path = os.path.join(density_dir, 'ic_launcher_round.png')
        round_icon.save(round_path, 'PNG')
    
    return True
