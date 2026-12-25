extends Node3D

const MOVE_SPEED := 5.0
const ATTACK_RANGE := 2.15
const HEAVY_RANGE := 2.7

var p1: Dictionary
var p2: Dictionary
var p1_health := 100.0
var p2_health := 100.0
var p1_attack_timer := 0.0
var p2_attack_timer := 0.0
var p1_flash := 0.0
var p2_flash := 0.0
var match_over := false
var status_label: Label
var p1_bar: ProgressBar
var p2_bar: ProgressBar
var native_core: Object = null
var result_overlay: Control
var result_label: Label
var main_menu_overlay: Control
var p2_local := false
var p2_mode_button: Button
var p2_title: Label

func _ready() -> void:
    _setup_input()
    if ClassDB.class_exists("DefJamCore"):
        native_core = ClassDB.instantiate("DefJamCore")
    _build_arena()
    p1 = _make_fighter("PLAYER", Color(0.12, 0.42, 0.95), Vector3(-3.0, 0.0, 0.0))
    p2 = _make_fighter("CPU", Color(0.85, 0.16, 0.12), Vector3(3.0, 0.0, 0.0))
    _build_hud()
    _build_touch_controls()
    _update_hud()

func _process(delta: float) -> void:
    if match_over:
        if Input.is_key_pressed(KEY_R):
            get_tree().reload_current_scene()
        return
    p1_attack_timer = maxf(0.0, p1_attack_timer - delta)
    p2_attack_timer = maxf(0.0, p2_attack_timer - delta)
    p1_flash = maxf(0.0, p1_flash - delta)
    p2_flash = maxf(0.0, p2_flash - delta)
    _move_player(delta)
    if p2_local:
        _move_local_player2(delta)
    else:
        _move_cpu(delta)
    _face_each_other()
    _update_fighter_visual(p1, p1_flash)
    _update_fighter_visual(p2, p2_flash)
    _update_hud()

func _setup_input() -> void:
    var keys := {
        "move_left": [KEY_A, KEY_LEFT],
        "move_right": [KEY_D, KEY_RIGHT],
        "move_forward": [KEY_W, KEY_UP],
        "move_back": [KEY_S, KEY_DOWN],
        "attack": [KEY_J, KEY_SPACE],
        "heavy": [KEY_K, KEY_E],
        "block": [KEY_L, KEY_SHIFT],
        "p2_left": [KEY_KP_4],
        "p2_right": [KEY_KP_6],
        "p2_forward": [KEY_KP_8],
        "p2_back": [KEY_KP_5],
        "p2_attack": [KEY_KP_1],
        "p2_heavy": [KEY_KP_2],
        "p2_block": [KEY_KP_3]
    }
    for action in keys:
        if not InputMap.has_action(action):
            InputMap.add_action(action)
        for keycode in keys[action]:
            var event := InputEventKey.new()
            event.physical_keycode = keycode
            InputMap.action_add_event(action, event)

    _add_gamepad_axis("move_left", JOY_AXIS_LEFT_X, -1.0, 0)
    _add_gamepad_axis("move_right", JOY_AXIS_LEFT_X, 1.0, 0)
    _add_gamepad_axis("move_forward", JOY_AXIS_LEFT_Y, -1.0, 0)
    _add_gamepad_axis("move_back", JOY_AXIS_LEFT_Y, 1.0, 0)
    _add_gamepad_button("attack", JOY_BUTTON_A, 0)
    _add_gamepad_button("heavy", JOY_BUTTON_X, 0)
    _add_gamepad_button("block", JOY_BUTTON_LEFT_SHOULDER, 0)
    _add_gamepad_axis("p2_left", JOY_AXIS_LEFT_X, -1.0, 1)
    _add_gamepad_axis("p2_right", JOY_AXIS_LEFT_X, 1.0, 1)
    _add_gamepad_axis("p2_forward", JOY_AXIS_LEFT_Y, -1.0, 1)
    _add_gamepad_axis("p2_back", JOY_AXIS_LEFT_Y, 1.0, 1)
    _add_gamepad_button("p2_attack", JOY_BUTTON_A, 1)
    _add_gamepad_button("p2_heavy", JOY_BUTTON_X, 1)
    _add_gamepad_button("p2_block", JOY_BUTTON_LEFT_SHOULDER, 1)

func _add_gamepad_axis(action: String, axis: JoyAxis, value: float, device_id: int) -> void:
    var event := InputEventJoypadMotion.new()
    event.axis = axis
    event.axis_value = value
    event.device = device_id
    InputMap.action_add_event(action, event)

func _add_gamepad_button(action: String, button: JoyButton, device_id: int) -> void:
    var event := InputEventJoypadButton.new()
    event.button_index = button
    event.device = device_id
    InputMap.action_add_event(action, event)

func _build_arena() -> void:
    var floor_mesh := MeshInstance3D.new()
    var floor := BoxMesh.new()
    floor.size = Vector3(19.0, 0.5, 19.0)
    floor_mesh.mesh = floor
    var floor_material := StandardMaterial3D.new()
    floor_material.albedo_color = Color(0.075, 0.085, 0.105)
    floor_material.roughness = 0.88
    floor_mesh.material_override = floor_material
    floor_mesh.position.y = -0.28
    add_child(floor_mesh)

    var rope_material := StandardMaterial3D.new()
    rope_material.albedo_color = Color(0.72, 0.12, 0.08)
    for y in [0.35, 0.85, 1.35]:
        for z in [-7.8, 7.8]:
            _add_box(Vector3(0, y, z), Vector3(16, 0.09, 0.09), rope_material)
        for x in [-7.8, 7.8]:
            _add_box(Vector3(x, y, 0), Vector3(0.09, 0.09, 16), rope_material)

    var post_material := StandardMaterial3D.new()
    post_material.albedo_color = Color(0.12, 0.13, 0.16)
    for x in [-7.8, 7.8]:
        for z in [-7.8, 7.8]:
            _add_box(Vector3(x, 0.75, z), Vector3(0.18, 1.7, 0.18), post_material)

    var key_light := DirectionalLight3D.new()
    key_light.rotation_degrees = Vector3(-52, -28, 0)
    key_light.light_energy = 1.35
    # Keep the Android prototype on the low-cost rendering path while
    # investigating device-specific freezes under sustained GPU load.
    key_light.shadow_enabled = false
    add_child(key_light)

    var fill_light := OmniLight3D.new()
    fill_light.position = Vector3(0, 5.5, 0)
    fill_light.light_energy = 1.4
    fill_light.omni_range = 22.0
    add_child(fill_light)

    var camera := Camera3D.new()
    camera.position = Vector3(0, 10.5, 16.5)
    camera.rotation_degrees = Vector3(-28, 0, 0)
    camera.current = true
    camera.fov = 55.0
    add_child(camera)

func _add_box(pos: Vector3, dimensions: Vector3, material: Material) -> void:
    var mesh := MeshInstance3D.new()
    var shape := BoxMesh.new()
    shape.size = dimensions
    mesh.mesh = shape
    mesh.material_override = material
    mesh.position = pos
    add_child(mesh)

func _make_fighter(label_text: String, color: Color, spawn: Vector3) -> Dictionary:
    var root := Node3D.new()
    root.position = spawn
    add_child(root)

    var body_material := StandardMaterial3D.new()
    body_material.albedo_color = color
    body_material.metallic = 0.04
    body_material.roughness = 0.72
    var pants_material := StandardMaterial3D.new()
    pants_material.albedo_color = color.darkened(0.48)
    var skin_material := StandardMaterial3D.new()
    skin_material.albedo_color = Color(0.68, 0.43, 0.29)

    var body: MeshInstance3D
    var left_arm: Node3D
    var right_arm: Node3D
    var model_instance: Node3D
    var imported_materials: Array[Dictionary] = []
    var imported_fighter_path := "res://assets/imported/DefJam_DefaultMale_TPose.glb"
    if ResourceLoader.exists(imported_fighter_path):
        var imported_scene := load(imported_fighter_path) as PackedScene
        if imported_scene != null:
            model_instance = imported_scene.instantiate() as Node3D
            if model_instance != null:
                model_instance.scale = Vector3.ONE * 0.09
                root.add_child(model_instance)
                body = _find_mesh_instance(model_instance)
                if body != null:
                    imported_materials = _prepare_imported_materials(model_instance)
                if body == null:
                    model_instance.queue_free()
                    model_instance = null

    if model_instance == null:
        body = _add_capsule(root, Vector3(0, 1.05, 0), 0.43, 1.2, body_material)
        _add_sphere(root, Vector3(0, 1.95, 0), 0.32, skin_material)
        left_arm = _add_capsule(root, Vector3(-0.52, 1.1, 0), 0.15, 0.85, body_material, Vector3(0, 0, -0.25))
        right_arm = _add_capsule(root, Vector3(0.52, 1.1, 0), 0.15, 0.85, body_material, Vector3(0, 0, 0.25))
        _add_capsule(root, Vector3(-0.22, 0.35, 0), 0.19, 0.75, pants_material)
        _add_capsule(root, Vector3(0.22, 0.35, 0), 0.19, 0.75, pants_material)

    var name_tag := Label3D.new()
    name_tag.text = label_text
    name_tag.position = Vector3(0, 2.45, 0)
    name_tag.font_size = 30
    name_tag.modulate = color
    root.add_child(name_tag)

    var marker_mesh := TorusMesh.new()
    marker_mesh.inner_radius = 0.72
    marker_mesh.outer_radius = 0.82
    marker_mesh.rings = 32
    marker_mesh.ring_segments = 8
    var team_marker := MeshInstance3D.new()
    team_marker.mesh = marker_mesh
    team_marker.position = Vector3(0, 0.045, 0)
    var marker_material := StandardMaterial3D.new()
    marker_material.albedo_color = color
    marker_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
    team_marker.material_override = marker_material
    root.add_child(team_marker)
    return {
        "root": root,
        "base_color": color,
        "body": body,
        "left_arm": left_arm,
        "right_arm": right_arm,
        "model_instance": model_instance,
        "imported_materials": imported_materials,
        "name_tag": name_tag,
        "team_marker": team_marker
    }

func _prepare_imported_materials(node: Node) -> Array[Dictionary]:
    var prepared: Array[Dictionary] = []
    if node is MeshInstance3D:
        var mesh_instance := node as MeshInstance3D
        if mesh_instance.mesh != null:
            for surface_index in range(mesh_instance.mesh.get_surface_count()):
                var source_material := mesh_instance.get_active_material(surface_index)
                if source_material is StandardMaterial3D:
                    var instance := (source_material as StandardMaterial3D).duplicate() as StandardMaterial3D
                    mesh_instance.set_surface_override_material(surface_index, instance)
                    prepared.append({
                        "material": instance,
                        "base_color": instance.albedo_color
                    })
    for child in node.get_children():
        prepared.append_array(_prepare_imported_materials(child))
    return prepared

func _find_mesh_instance(node: Node) -> MeshInstance3D:
    if node is MeshInstance3D:
        return node as MeshInstance3D
    for child in node.get_children():
        var found := _find_mesh_instance(child)
        if found != null:
            return found
    return null

func _add_capsule(parent: Node3D, pos: Vector3, radius: float, height: float, material: Material, rotation := Vector3.ZERO) -> MeshInstance3D:
    var mesh := MeshInstance3D.new()
    var capsule := CapsuleMesh.new()
    capsule.radius = radius
    capsule.height = height
    mesh.mesh = capsule
    mesh.material_override = material
    mesh.position = pos
    mesh.rotation = rotation
    parent.add_child(mesh)
    return mesh

func _add_sphere(parent: Node3D, pos: Vector3, radius: float, material: Material) -> void:
    var mesh := MeshInstance3D.new()
    var sphere := SphereMesh.new()
    sphere.radius = radius
    sphere.height = radius * 2.0
    mesh.mesh = sphere
    mesh.material_override = material
    mesh.position = pos
    parent.add_child(mesh)

func _move_player(delta: float) -> void:
    var direction := Vector2(
        float(Input.is_action_pressed("move_right")) - float(Input.is_action_pressed("move_left")),
        float(Input.is_action_pressed("move_back")) - float(Input.is_action_pressed("move_forward"))
    )
    if direction.length() > 1.0:
        direction = direction.normalized()
    p1["root"].position.x += direction.x * MOVE_SPEED * delta
    p1["root"].position.z += direction.y * MOVE_SPEED * delta
    _clamp_fighter(p1)
    if Input.is_action_just_pressed("attack"):
        _attack(p1, p2, false)
    if Input.is_action_just_pressed("heavy"):
        _attack(p1, p2, true)
    p1["root"].scale = Vector3(0.92, 0.92, 0.92) if Input.is_action_pressed("block") else Vector3.ONE

func _move_local_player2(delta: float) -> void:
    var direction := Vector2(
        float(Input.is_action_pressed("p2_right")) - float(Input.is_action_pressed("p2_left")),
        float(Input.is_action_pressed("p2_back")) - float(Input.is_action_pressed("p2_forward"))
    )
    if direction.length() > 1.0:
        direction = direction.normalized()
    p2["root"].position.x += direction.x * MOVE_SPEED * delta
    p2["root"].position.z += direction.y * MOVE_SPEED * delta
    _clamp_fighter(p2)
    if Input.is_action_just_pressed("p2_attack"):
        _attack(p2, p1, false)
    if Input.is_action_just_pressed("p2_heavy"):
        _attack(p2, p1, true)
    p2["root"].scale = Vector3(0.92, 0.92, 0.92) if Input.is_action_pressed("p2_block") else Vector3.ONE

func _move_cpu(delta: float) -> void:
    var offset: Vector3 = p1["root"].position - p2["root"].position
    var distance := offset.length()
    if distance > 1.65:
        p2["root"].position += offset.normalized() * 2.8 * delta
    elif p2_attack_timer <= 0.0 and randf() < 0.035:
        _attack(p2, p1, randf() < 0.28)
    _clamp_fighter(p2)

func _clamp_fighter(fighter: Dictionary) -> void:
    fighter["root"].position.x = clampf(fighter["root"].position.x, -7.0, 7.0)
    fighter["root"].position.z = clampf(fighter["root"].position.z, -7.0, 7.0)

func _face_each_other() -> void:
    p1["root"].look_at(Vector3(p2["root"].position.x, p1["root"].position.y, p2["root"].position.z), Vector3.UP)
    p2["root"].look_at(Vector3(p1["root"].position.x, p2["root"].position.y, p1["root"].position.z), Vector3.UP)

func _attack(attacker: Dictionary, defender: Dictionary, heavy: bool) -> void:
    var is_player := attacker == p1
    if is_player and p1_attack_timer > 0.0:
        return
    if not is_player and p2_attack_timer > 0.0:
        return
    if is_player:
        p1_attack_timer = 0.62 if heavy else 0.42
    else:
        p2_attack_timer = 0.9 if heavy else 0.65
    _animate_attack(attacker, heavy)

    var distance: float = attacker["root"].position.distance_to(defender["root"].position)
    var reach := HEAVY_RANGE if heavy else ATTACK_RANGE
    var damage := 18.0 if heavy else 9.0
    var defender_health := p1_health if defender == p1 else p2_health
    var blocking := (defender == p1 and Input.is_action_pressed("block")) or (defender == p2 and p2_local and Input.is_action_pressed("p2_block"))
    var resolution: Dictionary
    if native_core != null:
        resolution = native_core.call("resolve_attack", distance, reach, damage, defender_health, blocking)
    else:
        var in_range := distance <= reach
        var was_blocked := in_range and blocking
        var hit := in_range and not was_blocked
        resolution = {
            "in_range": in_range,
            "blocked": was_blocked,
            "hit": hit,
            "damage_taken": damage if hit else 0.0,
            "remaining_health": maxf(0.0, defender_health - (damage if hit else 0.0))
        }

    if bool(resolution["blocked"]):
        status_label.text = "BLOCKED"
        return
    if bool(resolution["hit"]):
        if defender == p1:
            p1_health = float(resolution["remaining_health"])
            p1_flash = 0.16
        else:
            p2_health = float(resolution["remaining_health"])
            p2_flash = 0.16
        var knockback: Vector3 = (defender["root"].position - attacker["root"].position).normalized()
        defender["root"].position += knockback * (0.55 if heavy else 0.25)
        status_label.text = "HEAVY HIT" if heavy else "HIT"
        if p1_health <= 0.0 or p2_health <= 0.0:
            match_over = true
            var result_text := "PLAYER 2 WINS" if p1_health <= 0.0 and p2_local else "CPU WINS" if p1_health <= 0.0 else "PLAYER 1 WINS" if p2_local else "PLAYER WINS"
            status_label.text = "KNOCKOUT — " + result_text
            _show_result_screen(result_text)
    else:
        status_label.text = "HEAVY MISS" if heavy else "MISS"

func _animate_attack(fighter: Dictionary, heavy: bool) -> void:
    var arm: Node3D = fighter.get("right_arm")
    var tween := create_tween()
    if arm != null:
        var original_rotation: Vector3 = arm.rotation
        var swing := Vector3(-1.0 if heavy else -0.72, 0.0, 0.0)
        tween.tween_property(arm, "rotation", original_rotation + swing, 0.09)
        tween.tween_property(arm, "rotation", original_rotation, 0.18)
        return

    # Until the native skeleton/animation channels are wired, keep attacks visible
    # on the imported bind-pose model with a short upper-body lean.
    var model: Node3D = fighter.get("model_instance")
    if model == null:
        return
    # Procedural whole-model strike until skeletal clips are available.
    # Keep one tween per fighter so rapid inputs cannot accumulate offsets.
    var previous: Tween = fighter.get("strike_tween")
    if previous != null and previous.is_valid():
        previous.kill()
    tween.kill()
    var strike := create_tween()
    fighter["strike_tween"] = strike
    model.position = Vector3.ZERO
    model.rotation = Vector3.ZERO
    var power := 1.0 if heavy else 0.65
    strike.tween_property(model, "position:z", 0.12 * power, 0.07)
    strike.parallel().tween_property(model, "rotation:x", -0.12 * power, 0.07)
    strike.tween_property(model, "position:z", -0.48 * power, 0.10)
    strike.parallel().tween_property(model, "rotation:x", 0.32 * power, 0.10)
    strike.tween_property(model, "position:z", 0.0, 0.19)
    strike.parallel().tween_property(model, "rotation:x", 0.0, 0.19)

func _update_fighter_visual(fighter: Dictionary, flash: float) -> void:
    var body: MeshInstance3D = fighter.get("body")
    if body != null:
        var material := body.material_override as StandardMaterial3D
        if material != null:
            material.albedo_color = Color.WHITE if flash > 0.0 else fighter["base_color"]
    for entry in fighter.get("imported_materials", []):
        var imported_material: StandardMaterial3D = entry["material"]
        imported_material.albedo_color = Color.WHITE if flash > 0.0 else entry["base_color"]
    var tag: Label3D = fighter.get("name_tag")
    if tag != null:
        tag.modulate = Color.WHITE if flash > 0.0 else fighter["base_color"]
    var marker: MeshInstance3D = fighter.get("team_marker")
    if marker != null:
        var marker_material := marker.material_override as StandardMaterial3D
        if marker_material != null:
            marker_material.albedo_color = fighter["base_color"]

func _build_hud() -> void:
    var layer := CanvasLayer.new()
    layer.layer = 10
    add_child(layer)
    var panel := PanelContainer.new()
    panel.anchor_right = 1.0
    panel.offset_left = 14
    panel.offset_right = -14
    panel.offset_top = 12
    panel.offset_bottom = 102
    layer.add_child(panel)
    var row := HBoxContainer.new()
    row.add_theme_constant_override("separation", 18)
    panel.add_child(row)

    var left := VBoxContainer.new()
    left.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    row.add_child(left)
    var left_title := Label.new()
    left_title.text = "PLAYER 1"
    left.add_child(left_title)
    p1_bar = ProgressBar.new()
    p1_bar.max_value = 100
    p1_bar.value = 100
    p1_bar.show_percentage = false
    left.add_child(p1_bar)

    status_label = Label.new()
    status_label.text = "FIGHT! WASD / ARROWS • J PUNCH • K HEAVY • L BLOCK"
    status_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    status_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    status_label.custom_minimum_size = Vector2(300, 50)
    row.add_child(status_label)

    var right := VBoxContainer.new()
    right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    row.add_child(right)
    p2_title = Label.new()
    p2_title.text = "CPU"
    p2_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
    right.add_child(p2_title)
    p2_bar = ProgressBar.new()
    p2_bar.max_value = 100
    p2_bar.value = 100
    p2_bar.show_percentage = false
    right.add_child(p2_bar)

    _build_result_overlay(layer)
    _build_main_menu_overlay(layer)

func _build_result_overlay(layer: CanvasLayer) -> void:
    result_overlay = Control.new()
    result_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    result_overlay.visible = false
    result_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
    layer.add_child(result_overlay)

    var dim := ColorRect.new()
    dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    dim.color = Color(0.015, 0.02, 0.035, 0.82)
    dim.mouse_filter = Control.MOUSE_FILTER_STOP
    result_overlay.add_child(dim)

    var panel := PanelContainer.new()
    panel.anchor_left = 0.28
    panel.anchor_top = 0.22
    panel.anchor_right = 0.72
    panel.anchor_bottom = 0.78
    panel.offset_left = 0
    panel.offset_top = 0
    panel.offset_right = 0
    panel.offset_bottom = 0
    result_overlay.add_child(panel)

    var content := VBoxContainer.new()
    content.alignment = BoxContainer.ALIGNMENT_CENTER
    content.add_theme_constant_override("separation", 18)
    panel.add_child(content)

    var title := Label.new()
    title.text = "KNOCKOUT"
    title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    title.add_theme_font_size_override("font_size", 34)
    content.add_child(title)

    result_label = Label.new()
    result_label.text = "CPU WINS"
    result_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    result_label.add_theme_font_size_override("font_size", 27)
    content.add_child(result_label)

    var rematch := Button.new()
    rematch.text = "РЕВАНШ"
    rematch.custom_minimum_size = Vector2(240, 72)
    rematch.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
    rematch.add_theme_font_size_override("font_size", 27)
    rematch.pressed.connect(_on_rematch_pressed)
    content.add_child(rematch)

    var main_menu := Button.new()
    main_menu.text = "ГЛАВНОЕ МЕНЮ"
    main_menu.custom_minimum_size = Vector2(240, 64)
    main_menu.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
    main_menu.add_theme_font_size_override("font_size", 21)
    main_menu.pressed.connect(_on_main_menu_pressed)
    content.add_child(main_menu)

func _show_result_screen(result_text: String) -> void:
    if result_label != null:
        result_label.text = result_text
    if result_overlay != null:
        result_overlay.visible = true

func _on_rematch_pressed() -> void:
    _reset_match()

func _on_main_menu_pressed() -> void:
    result_overlay.visible = false
    main_menu_overlay.visible = true
    match_over = true

func _build_main_menu_overlay(layer: CanvasLayer) -> void:
    main_menu_overlay = Control.new()
    main_menu_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    main_menu_overlay.visible = false
    main_menu_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
    layer.add_child(main_menu_overlay)

    var dim := ColorRect.new()
    dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    dim.color = Color(0.015, 0.02, 0.035, 0.9)
    dim.mouse_filter = Control.MOUSE_FILTER_STOP
    main_menu_overlay.add_child(dim)

    var panel := PanelContainer.new()
    panel.anchor_left = 0.28
    panel.anchor_top = 0.22
    panel.anchor_right = 0.72
    panel.anchor_bottom = 0.78
    main_menu_overlay.add_child(panel)

    var content := VBoxContainer.new()
    content.alignment = BoxContainer.ALIGNMENT_CENTER
    content.add_theme_constant_override("separation", 22)
    panel.add_child(content)

    var title := Label.new()
    title.text = "DEF JAM MOBILE"
    title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    title.add_theme_font_size_override("font_size", 34)
    content.add_child(title)

    var subtitle := Label.new()
    subtitle.text = "FIGHT FOR NEW YORK"
    subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    subtitle.add_theme_font_size_override("font_size", 20)
    content.add_child(subtitle)

    p2_mode_button = Button.new()
    p2_mode_button.text = "РЕЖИМ: ПРОТИВ CPU"
    p2_mode_button.custom_minimum_size = Vector2(300, 64)
    p2_mode_button.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
    p2_mode_button.add_theme_font_size_override("font_size", 20)
    p2_mode_button.pressed.connect(_toggle_p2_mode)
    content.add_child(p2_mode_button)

    var start := Button.new()
    start.text = "НАЧАТЬ БОЙ"
    start.custom_minimum_size = Vector2(260, 76)
    start.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
    start.add_theme_font_size_override("font_size", 27)
    start.pressed.connect(_on_start_pressed)
    content.add_child(start)

func _toggle_p2_mode() -> void:
    p2_local = not p2_local
    p2_mode_button.text = "РЕЖИМ: 2 ИГРОКА" if p2_local else "РЕЖИМ: ПРОТИВ CPU"
    p2_title.text = "PLAYER 2" if p2_local else "CPU"
    p2["name_tag"].text = "PLAYER 2" if p2_local else "CPU"

func _on_start_pressed() -> void:
    _reset_match()

func _reset_match() -> void:
    p1_health = 100.0
    p2_health = 100.0
    p1_attack_timer = 0.0
    p2_attack_timer = 0.0
    p1_flash = 0.0
    p2_flash = 0.0
    p1["root"].position = Vector3(-3.0, 0.0, 0.0)
    p2["root"].position = Vector3(3.0, 0.0, 0.0)
    p1["root"].scale = Vector3.ONE
    p2["root"].scale = Vector3.ONE
    p2["name_tag"].text = "PLAYER 2" if p2_local else "CPU"
    p2_title.text = "PLAYER 2" if p2_local else "CPU"
    match_over = false
    result_overlay.visible = false
    main_menu_overlay.visible = false
    status_label.text = "FIGHT! WASD / ARROWS • J PUNCH • K HEAVY • L BLOCK"
    _update_hud()

func _build_touch_controls() -> void:
    var layer := CanvasLayer.new()
    add_child(layer)
    var left_group := VBoxContainer.new()
    left_group.anchor_left = 0.02
    left_group.anchor_top = 0.76
    left_group.anchor_bottom = 0.98
    left_group.add_theme_constant_override("separation", 4)
    layer.add_child(left_group)
    _touch_button(left_group, "↑", "move_forward")
    var directions := HBoxContainer.new()
    left_group.add_child(directions)
    _touch_button(directions, "←", "move_left")
    _touch_button(directions, "↓", "move_back")
    _touch_button(directions, "→", "move_right")

    var right_group := VBoxContainer.new()
    right_group.anchor_left = 0.76
    right_group.anchor_right = 0.99
    right_group.anchor_top = 0.76
    right_group.anchor_bottom = 0.98
    right_group.add_theme_constant_override("separation", 7)
    layer.add_child(right_group)
    var top_row := HBoxContainer.new()
    right_group.add_child(top_row)
    _touch_button(top_row, "HEAVY", "heavy")
    _touch_button(top_row, "BLOCK", "block")
    _touch_button(right_group, "PUNCH", "attack")

func _touch_button(parent: Node, caption: String, action: String) -> void:
    var button := Button.new()
    button.text = caption
    button.custom_minimum_size = Vector2(68, 54)
    button.add_theme_font_size_override("font_size", 16)
    button.button_down.connect(func() -> void: Input.action_press(action))
    button.button_up.connect(func() -> void: Input.action_release(action))
    parent.add_child(button)

func _update_hud() -> void:
    p1_bar.value = p1_health
    p2_bar.value = p2_health
