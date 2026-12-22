# Native GDExtension

This directory contains the C++17 native module for DefJamMobile.

## Compatibility

The project targets Godot 4.8. Use the official godot-cpp release v10.0.1-stable, which includes Godot 4.8 support. Do not use the old godot-4.3 branch.

## Dependency

From the repository root:

    git clone --depth 1 --branch 10.0.1-stable https://github.com/godotengine/godot-cpp.git native/godot-cpp

## Linux editor build

For desktop Godot validation, build the host library:

    scons platform=linux target=template_debug arch=x86_64

The expected library path is `bin/linux/libdefjam.linux.template_debug.x86_64.so`.

## Android ARM64 build

Install Python, SCons, and the Android NDK. Set ANDROID_NDK_ROOT to the NDK directory, then from the repository root run:

    scons platform=android target=template_debug arch=arm64

The expected debug library path is:

    bin/android/libdefjam.android.template_debug.arm64.so

For a release build:

    scons platform=android target=template_release arch=arm64

The extension descriptor lists the matching debug and release library names.

## Current status

The C++ source skeleton and build script are committed, but the Android shared library has not yet been built or loaded on-device. Do not treat the native module as working until that test succeeds.
