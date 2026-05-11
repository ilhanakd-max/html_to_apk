"""
Android build orchestrator for Web to Android application.
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path


def detect_android_sdk():
    """
    Detect Android SDK location.
    
    Returns:
        Tuple of (found: bool, sdk_path: str or None)
    """
    # Check ANDROID_HOME environment variable
    android_home = os.environ.get('ANDROID_HOME')
    if android_home and os.path.exists(android_home):
        return True, android_home
    
    # Fallback to common Linux path
    default_sdk = os.path.expanduser('~/Android/Sdk')
    if os.path.exists(default_sdk):
        return True, default_sdk
    
    return False, None


def detect_java_home():
    """
    Detect Java JDK location.
    
    Returns:
        Tuple of (found: bool, java_path: str or None)
    """
    # Check JAVA_HOME environment variable
    java_home = os.environ.get('JAVA_HOME')
    if java_home and os.path.exists(java_home):
        return True, java_home
    
    # Try to find java using which command and readlink
    try:
        result = subprocess.run(
            ['bash', '-c', 'readlink -f $(which java) 2>/dev/null | sed "s:/bin/java::"'],
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0 and result.stdout.strip():
            java_path = result.stdout.strip()
            if os.path.exists(java_path):
                return True, java_path
    except Exception:
        pass
    
    # Fallback to common Linux paths
    common_paths = [
        '/usr/lib/jvm/java-17-openjdk-amd64',
        '/usr/lib/jvm/java-11-openjdk-amd64',
        '/usr/lib/jvm/default-java',
        '/usr/local/android-studio/jbr',
        '/opt/android-studio/jbr',
        os.path.expanduser('~/Android/android-studio/jbr'),
    ]
    
    for path in common_paths:
        if os.path.exists(path):
            return True, path
    
    return False, None


def clean_project_directory(project_dir: str):
    """Remove existing project directory if it exists."""
    if os.path.exists(project_dir):
        shutil.rmtree(project_dir)


def run_gradle_build(project_dir: str, gradle_exe: str, log_callback=None):
    """
    Run Gradle build.
    
    Args:
        project_dir: Path to Android project directory
        gradle_exe: Path to Gradle executable
        log_callback: Optional callback for log messages
        
    Returns:
        Tuple of (success: bool, message: str)
    """
    # Detect SDK and Java
    sdk_found, sdk_path = detect_android_sdk()
    if not sdk_found:
        return False, "HATA: Android SDK bulunamadı."
    
    java_found, java_path = detect_java_home()
    
    # Setup environment
    env = os.environ.copy()
    env['ANDROID_HOME'] = sdk_path
    env['ANDROID_SDK_ROOT'] = sdk_path
    
    if java_found:
        env['JAVA_HOME'] = java_path
    
    # Run gradle assembleDebug
    cmd = [gradle_exe, 'assembleDebug', '--stacktrace']
    
    try:
        process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            cwd=project_dir,
            env=env,
            text=True,
            encoding='utf-8',
            errors='replace'
        )
        
        # Read output line by line
        while True:
            line = process.stdout.readline()
            if not line and process.poll() is not None:
                break
            
            if line:
                if log_callback:
                    log_callback(f"> {line.strip()}")
        
        # Get return code
        return_code = process.wait()
        
        if return_code == 0:
            return True, "Build başarılı"
        else:
            return False, f"Build hatası (kod: {return_code})"
    
    except Exception as e:
        return False, f"Gradle çalıştırma hatası: {str(e)}"


def copy_apk(project_dir: str, output_dir: str, app_name: str):
    """
    Copy generated APK to output directory.
    
    Args:
        project_dir: Path to Android project directory
        output_dir: Output directory for APK
        app_name: Sanitized app name for APK filename
        
    Returns:
        Tuple of (success: bool, apk_path: str or error_message: str)
    """
    debug_apk = os.path.join(project_dir, 'app', 'build', 'outputs', 'apk', 'debug', 'app-debug.apk')
    
    if not os.path.exists(debug_apk):
        return False, "APK dosyası oluşturulamadı."
    
    # Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)
    
    # Create output APK path
    output_apk = os.path.join(output_dir, f'{app_name}.apk')
    
    try:
        shutil.copy2(debug_apk, output_apk)
        return True, output_apk
    except Exception as e:
        return False, f"APK kopyalama hatası: {str(e)}"


def build_android_project(
    project_dir: str,
    output_dir: str,
    app_name: str,
    gradle_exe: str,
    log_callback=None
):
    """
    Complete build process.
    
    Args:
        project_dir: Path to Android project directory
        output_dir: Output directory for APK
        app_name: Sanitized app name
        gradle_exe: Path to Gradle executable
        log_callback: Optional callback for log messages
        
    Returns:
        Tuple of (success: bool, result_path: str or error_message: str)
    """
    # Note: Project directory is already created by create_android_project in main.py
    # This function just runs the build
    
    # Run Gradle build
    success, message = run_gradle_build(project_dir, gradle_exe, log_callback)
    
    if not success:
        return False, message
    
    # Copy APK
    success, result = copy_apk(project_dir, output_dir, app_name)
    
    return success, result
