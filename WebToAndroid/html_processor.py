"""
HTML processor for copying web files and injecting viewport meta tag.
"""

import os
import shutil
from bs4 import BeautifulSoup


def copy_html_files(source_dir: str, dest_dir: str, main_html_file: str):
    """
    Copy entire source directory to destination assets folder.
    
    Args:
        source_dir: Source directory containing HTML files
        dest_dir: Destination assets directory
        main_html_file: Path to the main HTML file (index.html)
    """
    # Delete destination if exists, create fresh
    if os.path.exists(dest_dir):
        shutil.rmtree(dest_dir)
    os.makedirs(dest_dir, exist_ok=True)
    
    # Copy entire source directory recursively
    for item in os.listdir(source_dir):
        src_path = os.path.join(source_dir, item)
        dst_path = os.path.join(dest_dir, item)
        
        # Skip symlinks to avoid circular references
        if os.path.islink(src_path):
            continue
        
        if os.path.isdir(src_path):
            shutil.copytree(src_path, dst_path)
        else:
            shutil.copy2(src_path, dst_path)
    
    # If main HTML file is not index.html, copy it additionally as index.html
    main_html_basename = os.path.basename(main_html_file)
    if main_html_basename.lower() != 'index.html':
        index_html_path = os.path.join(dest_dir, 'index.html')
        shutil.copy2(main_html_file, index_html_path)
    
    return True


def inject_viewport_meta_tag(assets_dir: str):
    """
    Inject viewport meta tag into index.html if not present.
    
    Args:
        assets_dir: Directory containing index.html
    """
    index_html_path = os.path.join(assets_dir, 'index.html')
    
    if not os.path.exists(index_html_path):
        return False
    
    try:
        with open(index_html_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        soup = BeautifulSoup(content, 'lxml')
        
        # Check if viewport meta tag already exists
        viewport_meta = soup.find('meta', attrs={'name': 'viewport'})
        
        if viewport_meta is None:
            # Create new viewport meta tag
            viewport_tag = soup.new_tag('meta')
            viewport_tag['name'] = 'viewport'
            viewport_tag['content'] = 'width=device-width, initial-scale=1.0'
            
            # Insert at beginning of head
            if soup.head:
                soup.head.insert(0, viewport_tag)
            
            # Write back to file
            with open(index_html_path, 'w', encoding='utf-8') as f:
                f.write(str(soup))
        
        return True
    
    except Exception as e:
        print(f"Error processing HTML: {e}")
        return False


def process_html(source_dir: str, dest_dir: str, main_html_file: str) -> bool:
    """
    Complete HTML processing: copy files and inject viewport tag.
    
    Args:
        source_dir: Source directory containing HTML files
        dest_dir: Destination assets directory
        main_html_file: Path to the main HTML file
        
    Returns:
        True if successful, False otherwise
    """
    try:
        # Copy all HTML files
        copy_html_files(source_dir, dest_dir, main_html_file)
        
        # Inject viewport meta tag
        inject_viewport_meta_tag(dest_dir)
        
        return True
    except Exception as e:
        print(f"Error processing HTML: {e}")
        return False
