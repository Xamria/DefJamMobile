#!/usr/bin/env python
import os
import sys

from methods import print_error

libname = "defjam"

local_env = Environment(tools=["default"], PLATFORM="")
customs = [os.path.abspath("custom.py")]
opts = Variables(customs, ARGUMENTS)
opts.Update(local_env)
Help(opts.GenerateHelpText(local_env))

env = local_env.Clone()

if not (os.path.isdir("native/godot-cpp") and os.listdir("native/godot-cpp")):
    print_error("""godot-cpp is missing.
Run the clone command in native/README.md first.""")
    sys.exit(1)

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
