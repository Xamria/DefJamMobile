#include "defjam_core.hpp"

#include <godot_cpp/core/class_db.hpp>

namespace godot {

void DefJamCore::_bind_methods() {
    ClassDB::bind_method(
        D_METHOD("get_runtime_info"),
        &DefJamCore::get_runtime_info
    );
}

Dictionary DefJamCore::get_runtime_info() const {
    Dictionary info;
    info["module"] = "DefJamMobile";
    info["native_backend"] = "C++17 GDExtension";
    info["status"] = "initialized";
    info["gameplay_ready"] = false;
    return info;
}

} // namespace godot
