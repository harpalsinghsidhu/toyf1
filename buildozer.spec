[app]
title = Toy F1
package.name = toyf1
package.domain = org.example
source.dir = .
source.include_exts = py,png,wav
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #10141C
version = 0.1
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0,plyer==2.1.0,pyjnius
p4a.branch = v2024.01.21
android.ndk = 25b
orientation = portrait
fullscreen = 1
android.permissions =
android.api = 33
android.minapi = 21
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
