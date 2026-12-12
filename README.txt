Metinf Android project (source package)

This package contains the Android-adapted Python/Pygame source and assets.
Changes:
- Touch input: tap the screen to jump.
- Added Persian "حمایت از سازنده" menu button opening https://daramet.com/AmirDorix.
- Landscape/full-screen Android configuration.
- Record file is stored in the Android private app directory when available.

Important:
This is NOT an APK yet. It is the prepared source project. Android packaging requires
a Linux build environment and a compatible python-for-android Pygame bootstrap.
The included buildozer.spec is a starting configuration; if the Pygame bootstrap or
recipe is unavailable in the selected Buildozer version, the build configuration
will need adjustment. Do not send main.py to Android users as an installable app.
