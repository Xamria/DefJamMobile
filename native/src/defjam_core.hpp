#pragma once

#include <godot_cpp/classes/ref_counted.hpp>
#include <godot_cpp/variant/dictionary.hpp>

namespace godot {

class DefJamCore : public RefCounted {
    GDCLASS(DefJamCore, RefCounted)

protected:
    static void _bind_methods();

public:
    DefJamCore() = default;
    ~DefJamCore() override = default;

    Dictionary get_runtime_info() const;
    Dictionary resolve_attack(
        double distance,
        double reach,
        double base_damage,
        double defender_health,
        bool blocking
    ) const;
};

} // namespace godot
