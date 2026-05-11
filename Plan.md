# Plan: Build "Web to Android" Application for Linux from Scratch

## Overview

You are an AI coding agent. Your task is to build a complete Linux desktop application called **"Web to Android"** that converts HTML websites or web URLs into installable Android APK files. Build everything from scratch on the target Linux system. The application GUI must be in Turkish. The generated APK files must also have Turkish strings where applicable and be compatible with modern Android phones (Android 5.0+, API 21).

## Source Reference

A Windows version of this application exists at `D:\Projeler\HTML_to_Android\`. You have full read access to this directory. Examine every file carefully to understand the exact functionality, then reimplement the equivalent on Linux. Do not copy Windows-specific code; reimplement using Linux-native approaches.

## Functional Requirements (Must Match the Windows Version Exactly)

### 1. Desktop GUI (PyQt6)

Create a PyQt6 desktop application with the following fields and behavior. All UI text must be in Turkish exactly as specified:

- **Window title:** "Web to Android"
- **Window size:** 650x850, minimum width 500
- **Dark theme** (Material Design-inspired: background #121212, accent purple #BB86FC, teal button #03DAC6 — QSS styles in a separate `styles.py`)

**Form fields (in order):**

| Field | Label (Turkish) | Type | Notes |
|---|---|---|---|
| Website URL | "Web Sitesi URL (Opsiyonel)" | QLineEdit | Placeholder: "Örn: https://www.google.com (Doluysa yerel HTML atlanır)" |
| HTML File | "Ana HTML Dosyasını Seç (Tüm klasör kopyalanacaktır)" | QLineEdit + "Gözat" button | Placeholder: "Giriş sayfasını (index.html) seçin..." |
| App Name | "Uygulama Adı" | QLineEdit | Placeholder: "Örnek Uygulama" |
| App Version | "Uygulama Versiyonu" | QLineEdit | Placeholder: "Örnek: 1.0 (Boş bırakılırsa 1.0 olur)" |
| Screen Orientation | "Ekran Yönelimi" | QComboBox | Items: "Dikey (Portrait)", "Yatay (Landscape)", "Otomatik (Sensor)" |
| PNG Icon | "PNG İkon Seç" | QLineEdit + "Gözat" button | Placeholder: "Uygulama ikonunu (.png) seçin..." |
| Icon Preview | (none) | QLabel | 64x64 fixed size, border, shows selected PNG preview scaled to 60x60 |
| Output Folder | "Çıktı Klasörü" | QLineEdit + "Gözat" button | Placeholder: "APK'nın kaydedileceği klasörü seçin..." |

**Buttons:**
- "Başlat" — primary action button (teal #03DAC6, min-height 50px)
- "APK Klasörünü Aç" — opens output folder, initially disabled, enabled after successful build

**Progress section:**
- QProgressBar (shows progress, reaches 100% on success)
- QTextEdit (read-only log console, placeholder: "İşlem günlüğü burada görünecek...")
- Label "Derleme Durumu" and "İşlem Günlüğü" for grouping

**Validation:**
- If URL mode is active (URL field non-empty): only HTML file is optional, all other fields required
- If URL mode is inactive: all fields required
- HTML file must exist on disk
- Icon must be `.png` format
- Show QMessageBox.warning with "Eksik Bilgi" title for missing fields
- Show QMessageBox.critical with "Hata" title for errors

**Other features:**
- Drag-and-drop support for `.html`/`.htm` and `.png` files onto the window
- Settings persistence: save/load all fields to/from `settings.json` (JSON format)
- Building runs in a background thread (QThread or Python threading) so UI stays responsive

### 2. Android Project Generation

When the user clicks "Başlat", the application must:

1. **Sanitize package name:** Remove non-alphanumeric chars, lowercase, prefix 'a' if starts with digit. Format: `com.example.{sanitized_app_name}`

2. **Map orientation:**
   - "Dikey (Portrait)" → `portrait`
   - "Yatay (Landscape)" → `landscape`
   - "Otomatik (Sensor)" → `sensor`

3. **Determine start URL:**
   - If web URL provided: use the URL directly (auto-prepend `https://` if missing scheme)
   - Otherwise: use `file:///android_asset/index.html`

4. **Create Android project structure** under `{output_dir}/android_project/`:

```
android_project/
├── build.gradle                          (project-level)
├── settings.gradle
├── gradle.properties
└── app/
    ├── build.gradle                      (app-level)
    └── src/
        └── main/
            ├── AndroidManifest.xml
            ├── assets/
            │   └── ... (copied HTML files)
            ├── java/
            │   └── com/example/{appname}/
            │       ├── MainActivity.kt
            │       └── SplashActivity.kt
            └── res/
                ├── layout/
                │   ├── activity_main.xml
                │   └── activity_splash.xml
                ├── values/
                │   ├── strings.xml
                │   ├── styles.xml
                │   └── colors.xml
                ├── mipmap-mdpi/
                ├── mipmap-hdpi/
                ├── mipmap-xhdpi/
                ├── mipmap-xxhdpi/
                └── mipmap-xxxhdpi/
```

### 3. Android Templates (Kotlin + XML)

All templates in `templates.py` (Python string constants):

**AndroidManifest.xml:**
- Package: `{package_name}`
- Permissions: INTERNET, ACCESS_NETWORK_STATE
- Application: allowBackup, icon/roundIcon from mipmap, label = app name, theme = `Theme.MyApplication`
- SplashActivity as LAUNCHER (MAIN category)
- MainActivity with `android:screenOrientation="{orientation}"`, `android:configChanges="orientation|screenSize|keyboardHidden"`, exported=false
- Both activities use `Theme.MyApplication.NoActionBar`

**MainActivity.kt:**
- Package: `{package_name}`
- Full-screen WebView loading `{start_url}`
- WebView settings: JavaScript enabled, DOM storage, file access, content access, load with overview, wide viewport, built-in zoom controls (no display zoom controls), cache mode LOAD_DEFAULT
- Custom WebViewClient
- Back button handling via `OnBackPressedDispatcher`: if WebView can go back, navigate back; otherwise normal back behavior
- Annotations: `@SuppressLint("SetJavaScriptEnabled")`

**SplashActivity.kt:**
- Package: `{package_name}`
- 2-second delay via `Handler(Looper.getMainLooper()).postDelayed()`
- Then start MainActivity and finish()

**Layouts:**
- `activity_main.xml`: ConstraintLayout with full-screen WebView (match_parent)
- `activity_splash.xml`: ConstraintLayout, dark background (#121212), centered ImageView (150dp, using ic_launcher), centered TextView with app name (white, 24sp, bold)

**Build files:**
- Project `build.gradle`: AGP 8.2.2, Kotlin 1.9.22, google + mavenCentral repos
- App `build.gradle`: namespace = package, compileSdk 34, minSdk 21, targetSdk 34, versionCode 1, versionName from user, Java 1.8, dependencies: core-ktx 1.12.0, appcompat 1.6.1, material 1.11.0, constraintlayout 2.1.4
- `settings.gradle`: rootProject.name = app name, include ':app'
- `gradle.properties`: android.useAndroidX=true, android.enableJetifier=true

**Resource files:**
- `strings.xml`: `<string name="app_name">{app_name}</string>`
- `styles.xml`: Theme.MaterialComponents.DayNight.DarkActionBar based, with primary #BB86FC, secondary #03DAC6, dark status bar #121212. NoActionBar variant with windowActionBar=false, windowNoTitle=true
- `colors.xml`: purple_200 (#BB86FC), purple_500 (#6200EE), purple_700 (#3700B3), teal_200 (#03DAC6), teal_700 (#018786), black, white

### 4. HTML Processing

In `html_processor.py`:

- Delete destination assets folder if exists, create fresh
- Copy entire source directory (where the selected HTML file resides) recursively into `assets/`
- Skip symlinks to avoid circular references
- If the main HTML file is not `index.html`, copy it additionally as `index.html`
- Parse `index.html` with BeautifulSoup, inject viewport meta tag `<meta name="viewport" content="width=device-width, initial-scale=1.0">` if not already present (insert at beginning of `<head>`)
- Handle encoding as UTF-8

### 5. Icon Generation

In `icon_utils.py`:

- Load PNG with Pillow, convert to RGBA
- Crop to square (center crop, min dimension)
- Generate icons for these densities:

| Density folder | Size (px) | Files |
|---|---|---|
| `mipmap-mdpi` | 48 | `ic_launcher.png`, `ic_launcher_round.png` |
| `mipmap-hdpi` | 72 | `ic_launcher.png`, `ic_launcher_round.png` |
| `mipmap-xhdpi` | 96 | `ic_launcher.png`, `ic_launcher_round.png` |
| `mipmap-xxhdpi` | 144 | `ic_launcher.png`, `ic_launcher_round.png` |
| `mipmap-xxxhdpi` | 192 | `ic_launcher.png`, `ic_launcher_round.png` |

- Round icon: create circular mask (ellipse), apply to resized image, save as PNG with transparency
- Use `Image.Resampling.LANCZOS` for resize

### 6. Gradle Management

In `gradle_manager.py`:

- Gradle version: 8.2
- Download URL: `https://services.gradle.org/distributions/gradle-8.2-bin.zip`
- Storage location: `~/.local/share/WebtoAndroid/.gradle_bin/gradle-8.2/` (use `$XDG_DATA_HOME` if set, otherwise `~/.local/share`)
- Download with progress reporting (User-Agent: Mozilla/5.0)
- Extract zip using Python's `zipfile` module
- Executable path: `{gradle_home}/bin/gradle` (no `.bat` on Linux)
- Clean up zip after extraction
- Auto-download only if not already present
- Handle errors gracefully, clean up partial downloads

### 7. Build Execution

In `builder.py`:

- Detect Android SDK:
  1. Check `$ANDROID_HOME` environment variable
  2. Fallback to `~/Android/Sdk`
  3. If not found, show error "HATA: Android SDK bulunamadı."
- Detect Java:
  1. Check `$JAVA_HOME` environment variable
  2. Fallback to common Linux paths: `/usr/local/android-studio/jbr`, `/opt/android-studio/jbr`, `~/Android/android-studio/jbr`
  3. If not found, continue (let Gradle report error)
- Run `gradle assembleDebug` via `subprocess.Popen` with:
  - No `shell=True` (use command as list: `[gradle_exe, "assembleDebug"]`)
  - Working directory = project directory
  - Pipe stdout and stderr, log each line with `> ` prefix
  - Set `ANDROID_HOME` and `JAVA_HOME` in env if detected
  - text=True, encoding='utf-8', errors='replace'
- On success: copy `app/build/outputs/apk/debug/app-debug.apk` to `{output_dir}/{sanitized_app_name}.apk`
- Return `(True, apk_path)` on success, `(False, error_message)` on failure
- Clean up previous project directory before starting

### 8. Open Output Folder

On Linux, use `xdg-open` to open the output folder:
```python
subprocess.Popen(['xdg-open', output_dir])
```

## File Structure to Create

Create all files in a project directory on the Linux system:

```
WebToAndroid/
├── main.py                 # PyQt6 GUI (Turkish UI)
├── builder.py              # Android build orchestrator
├── html_processor.py       # HTML copy + viewport injection
├── icon_utils.py           # PNG → Android launcher icons
├── gradle_manager.py       # Gradle download + setup
├── templates.py            # All Android project templates
├── styles.py               # PyQt6 QSS dark theme
├── requirements.txt        # Python dependencies
├── settings.json           # (auto-created at runtime)
└── run.sh                  # Launch script
```

## Dependencies

Create `requirements.txt`:
```
PyQt6>=6.8.1
Pillow>=11.1.0
beautifulsoup4>=4.13.3
lxml>=5.3.1
```

## Error Handling & User Feedback

- All error messages and dialogs must be in Turkish
- Progress bar updates as steps complete
- Log console shows all operations with timestamps or sequential messages
- On build failure, show error dialog with "Hata" title and the error message
- On success, show "APK başarıyla oluşturuldu!" dialog, enable "APK Klasörünü Aç" button

## APK Quality Requirements

The generated APK must:
- Install and run on Android 5.0+ (API 21+) devices
- Display splash screen for 2 seconds with app icon and name
- Load the HTML/URL in a full-screen WebView
- Support JavaScript execution
- Support DOM storage
- Support pinch-to-zoom (with zoom controls not visible)
- Handle back button correctly (WebView history navigation)
- Have proper launcher icons at all densities
- Have correct app name displayed in launcher and title bar

## Implementation Instructions

1. First, examine the Windows reference files at `D:\Projeler\HTML_to_Android\` to understand the exact implementation
2. Create each file one by one, testing as you go
3. After all files are created, install dependencies: `pip install -r requirements.txt`
4. Verify the application launches: `python main.py`
5. Test with a simple HTML file and verify APK generation

## Verification Checklist

- [ ] Application launches on Linux with PyQt6 GUI
- [ ] All Turkish text appears correctly
- [ ] HTML file selection works
- [ ] URL mode works
- [ ] PNG icon selection with preview works
- [ ] Output folder selection works
- [ ] Settings are saved and loaded correctly
- [ ] Drag-drop works for HTML and PNG files
- [ ] Validation shows Turkish error messages
- [ ] Gradle auto-downloads if missing
- [ ] APK builds successfully
- [ ] Generated APK installs on Android 5.0+ device/emulator
- [ ] Splash screen shows app name and icon for 2 seconds
- [ ] WebView loads content correctly
- [ ] JavaScript works in WebView
- [ ] Back button navigates WebView history
- [ ] "APK Klasörünü Aç" opens the output folder
