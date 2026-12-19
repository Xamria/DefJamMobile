extends Node

func _ready() -> void:
    if not ClassDB.class_exists("DefJamCore"):
        push_warning("DefJamCore is not registered. Native library is not loaded.")
        return

    var core := ClassDB.instantiate("DefJamCore")
    if core == null:
        push_error("Could not instantiate DefJamCore.")
        return

    print("DefJam native runtime: ", core.get_runtime_info())
    core.free()
