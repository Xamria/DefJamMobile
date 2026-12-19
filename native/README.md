# Native GDExtension

This directory contains the C++17 native module for DefJamMobile.

## Current status

The first source skeleton is in place. It is not yet compiled, and no Android shared library is committed.

## Dependency

Use the official godot-cpp bindings matching the installed Godot 4 minor version. Clone them into this directory:

    git clone --depth 1 --branch godot-4.3 https://github.com/godotengine/godot-cpp.git native/godot-cpp

If the installed editor is a different Godot 4 minor version, use the matching godot-4.x branch instead.

## Android ARM64 build

Build with the Android NDK and CMake after the matching godot-cpp dependency is present. Copy the resulting shared library to:

    bin/android/libdefjam.so

The extension descriptor is native/defjam.gdextension. Update its library paths if the output location changes.

Do not mark the extension as working until an ARM64 Android build has loaded successfully in the Godot editor/runtime.
