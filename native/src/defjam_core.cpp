#include "defjam_core.hpp"

#include <algorithm>

#include <godot_cpp/core/class_db.hpp>

namespace godot {

void DefJamCore::_bind_methods() {
    ClassDB::bind_method(
        D_METHOD("get_runtime_info"),
        &DefJamCore::get_runtime_info
    );
    ClassDB::bind_method(
        D_METHOD("resolve_attack", "distance", "reach", "base_damage", "defender_health", "blocking"),
        &DefJamCore::resolve_attack
    );
}

Dictionary DefJamCore::get_runtime_info() const {
    Dictionary info;
    info["module"] = "DefJamMobile";
    info["native_backend"] = "C++17 GDExtension";
    info["status"] = "initialized";
    info["combat_resolution"] = "native";
    return info;
}

Dictionary DefJamCore::resolve_attack(
    double distance,
    double reach,
    double base_damage,
    double defender_health,
    bool blocking
) const {
    const bool in_range = distance >= 0.0 && distance <= reach;
    const bool was_blocked = in_range && blocking;
    const bool hit = in_range && !was_blocked;
    const double damage = hit ? std::max(0.0, base_damage) : 0.0;

    Dictionary result;
    result["in_range"] = in_range;
    result["blocked"] = was_blocked;
    result["hit"] = hit;
    result["damage_taken"] = damage;
    result["remaining_health"] = std::max(0.0, defender_health - damage);
    return result;
}

} // namespace godot
