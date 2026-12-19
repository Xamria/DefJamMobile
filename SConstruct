#!/usr/bin/env python
import os

libname = "defjam"
local_env = Environment(tools=["default"], PLATFORM="")
customs = []
opts = Variables(customs, ARGUMENTS)
opts.Update(local_env)
Help(opts.GenerateHelpText(local_env))
env = local_env.Clone()

if not (os.path.isdir("native/godot-cpp") and os.listdir("native/godot-cpp")):
    print("ERROR: godot-cpp is missing. Follow native/README.md to clone it.")
    Exit(1)

env = SConscript(
    "native/godot-cpp/SConstruct",
    {"api_version": "4.8", "env": env, "customs": customs}
)
env.Append(CPPPATH=["native/src/"])
sources = Glob("native/src/*.cpp")
suffix = env["suffix"].replace(".dev", "").replace(".universal", "")
lib_filename = "{}{}{}{}".format(
    env.subst("$SHLIBPREFIX"), libname, suffix, env.subst("$SHLIBSUFFIX")
)
library = env.SharedLibrary(
    "bin/{}/{}".format(env["platform"], lib_filename),
    source=sources,
)
Default(library)
