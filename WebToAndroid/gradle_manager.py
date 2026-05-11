"""
Gradle manager for downloading and setting up Gradle.
"""

import os
import sys
import zipfile
import shutil
from pathlib import Path
import urllib.request


GRADLE_VERSION = "8.2"
GRADLE_DOWNLOAD_URL = f"https://services.gradle.org/distributions/gradle-{GRADLE_VERSION}-bin.zip"


def get_gradle_home():
    """Get the Gradle storage location based on XDG_DATA_HOME or default."""
    xdg_data_home = os.environ.get('XDG_DATA_HOME')
    if xdg_data_home:
        base_dir = xdg_data_home
    else:
        base_dir = os.path.expanduser('~/.local/share')
    
    gradle_base = os.path.join(base_dir, 'WebtoAndroid', '.gradle_bin')
    gradle_version_dir = os.path.join(gradle_base, f'gradle-{GRADLE_VERSION}')
    
    return gradle_base, gradle_version_dir


def is_gradle_installed():
    """Check if Gradle is already installed."""
    _, gradle_version_dir = get_gradle_home()
    gradle_exe = os.path.join(gradle_version_dir, 'bin', 'gradle')
    return os.path.exists(gradle_exe)


def download_gradle(progress_callback=None):
    """
    Download Gradle distribution.
    
    Args:
        progress_callback: Optional callback function(current_bytes, total_bytes)
        
    Returns:
        Tuple of (success: bool, message: str)
    """
    gradle_base, gradle_version_dir = get_gradle_home()
    zip_path = os.path.join(gradle_base, f'gradle-{GRADLE_VERSION}-bin.zip')
    
    # Create base directory
    os.makedirs(gradle_base, exist_ok=True)
    
    try:
        # Setup request with User-Agent
        req = urllib.request.Request(
            GRADLE_DOWNLOAD_URL,
            headers={'User-Agent': 'Mozilla/5.0'}
        )
        
        with urllib.request.urlopen(req) as response:
            total_size = int(response.headers.get('Content-Length', 0))
            downloaded = 0
            
            with open(zip_path, 'wb') as f:
                while True:
                    chunk = response.read(8192)
                    if not chunk:
                        break
                    
                    downloaded += len(chunk)
                    f.write(chunk)
                    
                    if progress_callback and total_size > 0:
                        # Pass percentage (0-100) and bytes downloaded
                        pct = int((downloaded / total_size) * 100)
                        progress_callback(pct, downloaded)
        
        return True, zip_path
    
    except Exception as e:
        # Clean up partial download
        if os.path.exists(zip_path):
            os.remove(zip_path)
        return False, str(e)


def extract_gradle(zip_path, progress_callback=None):
    """
    Extract Gradle zip file.
    
    Args:
        zip_path: Path to the downloaded zip file
        progress_callback: Optional callback for progress
        
    Returns:
        Tuple of (success: bool, message: str)
    """
    gradle_base, gradle_version_dir = get_gradle_home()
    
    try:
        if progress_callback:
            progress_callback(0, 100)
        
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            # Get list of files for progress
            file_list = zip_ref.namelist()
            total_files = len(file_list)
            
            for i, file in enumerate(file_list):
                zip_ref.extract(file, gradle_base)
                if progress_callback:
                    progress_callback(int((i + 1) / total_files * 100), 100)
        
        # Clean up zip file
        if os.path.exists(zip_path):
            os.remove(zip_path)
        
        # Make gradle executable
        gradle_exe = os.path.join(gradle_version_dir, 'bin', 'gradle')
        if os.path.exists(gradle_exe):
            os.chmod(gradle_exe, 0o755)
        
        return True, gradle_version_dir
    
    except Exception as e:
        # Clean up partial extraction
        if os.path.exists(gradle_version_dir):
            shutil.rmtree(gradle_version_dir)
        # Keep zip file for retry
        return False, str(e)


def ensure_gradle(progress_callback=None):
    """
    Ensure Gradle is installed, download if necessary.
    
    Args:
        progress_callback: Optional callback for progress reporting
        
    Returns:
        Tuple of (success: bool, gradle_path: str or error_message: str)
    """
    _, gradle_version_dir = get_gradle_home()
    gradle_exe = os.path.join(gradle_version_dir, 'bin', 'gradle')
    
    # Check if already installed
    if os.path.exists(gradle_exe):
        return True, gradle_exe
    
    # Download Gradle
    if progress_callback:
        progress_callback("İndiriliyor...", 0)
    
    success, result = download_gradle(progress_callback)
    if not success:
        return False, f"Gradle indirme hatası: {result}"
    
    zip_path = result
    
    # Extract Gradle
    if progress_callback:
        progress_callback("Çıkarılıyor...", 50)
    
    success, result = extract_gradle(zip_path, progress_callback)
    if not success:
        return False, f"Gradle çıkarma hatası: {result}"
    
    return True, gradle_exe


def get_gradle_executable():
    """Get the path to Gradle executable if installed."""
    _, gradle_version_dir = get_gradle_home()
    gradle_exe = os.path.join(gradle_version_dir, 'bin', 'gradle')
    
    if os.path.exists(gradle_exe):
        return gradle_exe
    
    return None
