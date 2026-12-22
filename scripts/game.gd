extends Node3D

# DefJamMobile playable combat slice. Original assets are intentionally not redistributed.
const ARENA_LIMIT := 8.0
const MOVE_SPEED := 5.0
const ATTACK_RANGE := 2.15
const ATTACK_COOLDOWN := 0.42

var p1 := {}
var p2 := {}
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
var touch_layer: CanvasLayer

func _ready() -> void:
    _setup_input()
    _build_arena()
    p1 = _make_fighter("PLAYER", Color(0.12, 0.42, 0.95), Vector3(-3.0, 0.0, 0.0))
    p2 = _make_fighter("CPU", Color(0.85, 0.16, 0.12), Vector3(3.0, 0.0, 0.0))
    _build_hud()
    _build_touch_controls()
    _update_hud()

func _process(delta: float) -> void:
    if match_over and Input.is_key_pressed(KEY_R):
        get_tree().reload_current_scene()
        return
    if match_over:
        return
    p1_attack_timer = maxf(0.0, p1_attack_timer - delta)
    p2_attack_timer = maxf(0.0, p2_attack_timer - delta)
    p1_flash = maxf(0.0, p1_flash - delta)
    p2_flash = maxf(0.0, p2_flash - delta)
    _move_player(delta)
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
        "block": [KEY_L, KEY_SHIFT]
    }
    for action in keys:
        if not InputMap.has_action(action):
            InputMap.add_action(action)
        for keycode in keys[action]:
            var ev := InputEventKey.new()
            ev.physical_keycode = keycode
            InputMap.action_add_event(action, ev)

func _build_arena() -> void:
    var floor_mesh := MeshInstance3D.new()
    var plane := BoxMesh.new()
    plane.size = Vector3(19, 0.5, 19)
    floor_mesh.mesh = plane
    var floor_mat := StandardMaterial3D.new()
    floor_mat.albedo_color = Color(0.075, 0.085, 0.105)
    floor_mat.roughness = 0.88
    floor_mesh.material_override = floor_mat
    floor_mesh.position.y = -0.28
    add_child(floor_mesh)

    var ring_mat := StandardMaterial3D.new()
    ring_mat.albedo_color = Color(0.72, 0.12, 0.08)
    for y in [0.35, 0.85, 1.35]:
        for z in [-7.8, 7.8]:
            _add_beam(Vector3(0, y, z), Vector3(16, 0.09, 0.09), ring_mat)
        for x in [-7.8, 7.8]:
            _add_beam(Vector3(x, y, 0), Vector3(0.09, 0.09, 16), ring_mat)
    var post_mat := StandardMaterial3D.new()
    post_mat.albedo_color = Color(0.12, 0.13, 0.16)
    for x in [-7.8, 7.8]:
        for z in [-7.8, 7.8]:
            _add_beam(Vector3(x, 0.75, z), Vector3(0.18, 1.7, 0.18), post_mat)

    var light := DirectionalLight3D.new()
    light.rotation_degrees = Vector3(-52, -28, 0)
    light.light_energy = 1.35
    light.shadow_enabled = true
    add_child(light)
    var fill := OmniLight3D.new()
    fill.position = Vector3(0, 5.5, 0)
    fill.light_energy = 1.4
    fill.omni_range = 22.0
    add_child(fill)

    var camera := Camera3D.new()
    camera.position = Vector3(0, 10.5, 16.5)
    camera.rotation_degrees = Vector3(-28, 0, 0)
    camera.current = true
    camera.fov = 55.0
    add_child(camera)

func _add_beam(pos: Vector3, dimensions: Vector3, mat: Material) -> void:
    var mesh := MeshInstance3D.new()
    var box := BoxMesh.new()
    box.size = dimensions
    mesh.mesh = box
    mesh.material_override = mat
    mesh.position = pos
    add_child(mesh)

func _make_fighter(label: String, color: Color, pos: Vector3) -> Dictionary:
    var root := Node3D.new()
    root.position = pos
    add_child(root)
    var body_mat := StandardMaterial3D.new()
    body_mat.albedo_color = color
    body_mat.metallic = 0.08
    body_mat.roughness = 0.58
    var dark_mat := StandardMaterial3D.new()
    dark_mat.albedo_color = color.darkened(0.48)
    var skin_mat := StandardMaterial3D.new()
    skin_mat.albedo_color = Color(0.68, 0.43, 0.29)
    _add_capsule(root, Vector3(0, 1.05, 0), 0.43, 1.2, body_mat)
    _add_sphere(root, Vector3(0, 1.95, 0), 0.32, skin_mat)
    _add_capsule(root, Vector3(-0.52, 1.1, 0), 0.15, 0.85, body_mat, Vector3(0, 0, -0.25))
    _add_capsule(root, Vector3(0.52, 1.1, 0), 0.15, 0.85, body_mat, Vector3(0, 0, 0.25))
    _add_capsule(root, Vector3(-0.22, 0.35, 0), 0.19, 0.75, dark_mat)
    _add_capsule(root, Vector3(0.22, 0.35, 0), 0.19, 0.75, dark_mat)
    var name_tag := Label3D.new()
    name_tag.text = label
    name_tag.position = Vector3(0, 2.45, 0)
    name_tag.font_size = 30
    name_tag.modulate = Color.WHITE
    root.add_child(name_tag)
    return {"root": root, "base": color, "body": root.get_child(0), "left_arm": left_arm, "right_arm": right_arm, "tag": name_tag, "stun": 0.0}

func _add_capsule(parent: Node3D, pos: Vector3, radius: float, height: float, mat: Material, rot := Vector3.ZERO) -> MeshInstance3D:
    var mesh := MeshInstance3D.new()
    var shape := CapsuleMesh.new()
    shape.radius = radius
    shape.height = height
    mesh.mesh = shape
    mesh.material_override = mat
    mesh.position = pos
    mesh.rotation = rot
    parent.add_child(mesh)

func _add_sphere(parent: Node3D, pos: Vector3, radius: float, mat: Material) -> void:
    var mesh := MeshInstance3D.new()
    var shape := SphereMesh.new()
    shape.radius = radius
    shape.height = radius * 2.0
    mesh.mesh = shape
    mesh.material_override = mat
    mesh.position = pos
    parent.add_child(mesh)

func _move_player(delta: float) -> void:
    var v := Vector2(
        float(Input.is_action_pressed("move_right")) - float(Input.is_action_pressed("move_left")),
        float(Input.is_action_pressed("move_back")) - float(Input.is_action_pressed("move_forward"))
    )
    if v.length() > 1.0:
        v = v.normalized()
    p1.root.position.x += v.x * MOVE_SPEED * delta
    p1.root.position.z += v.y * MOVE_SPEED * delta
    _clamp_fighter(p1)
    if Input.is_action_just_pressed("attack"):
        _attack(p1, p2, false)
    if Input.is_action_just_pressed("heavy"):
        _attack(p1, p2, true)
    if Input.is_action_pressed("block"):
        p1.root.scale = Vector3(0.92, 0.92, 0.92)
    else:
        p1.root.scale = Vector3.ONE

func _move_cpu(delta: float) -> void:
    var offset: Vector3 = p1.root.position - p2.root.position
    var distance := offset.length()
    if distance > 1.65:
        var direction := offset.normalized()
        p2.root.position += direction * 2.8 * delta
    elif p2_attack_timer <= 0.0 and randf() < 0.035:
        _attack(p2, p1, randf() < 0.28)
    _clamp_fighter(p2)

func _clamp_fighter(fighter: Dictionary) -> void:
    fighter.root.position.x = clampf(fighter.root.position.x, -7.0, 7.0)
    fighter.root.position.z = clampf(fighter.root.position.z, -7.0, 7.0)

func _face_each_other() -> void:
    p1.root.look_at(Vector3(p2.root.position.x, p1.root.position.y, p2.root.position.z), Vector3.UP)
    p2.root.look_at(Vector3(p1.root.position.x, p2.root.position.y, p1.root.position.z), Vector3.UP)

func _attack(attacker: Dictionary, defender: Dictionary, heavy: bool) -> void:
    var is_player := attacker == p1
    if is_player and p1_attack_timer > 0.0:
        return
    if not is_player and p2_attack_timer > 0.0:
        return
    if is_player:
        p1_attack_timer = 0.62 if heavy else ATTACK_COOLDOWN
    else:
        p2_attack_timer = 0.9 if heavy else 0.65
    var dist: float = attacker.root.position.distance_to(defender.root.position)
    if dist <= (2.7 if heavy else ATTACK_RANGE):
        if defender == p1 and Input.is_action_pressed("block"):
            return
        var damage := 18.0 if heavy else 9.0
        if defender == p1:
            p1_health = maxf(0.0, p1_health - damage)
            p1_flash = 0.16
        else:
            p2_health = maxf(0.0, p2_health - damage)
            p2_flash = 0.16
        defender.root.position += (defender.root.position - attacker.root.position).normalized() * (0.55 if heavy else 0.25)
        if p1_health <= 0.0 or p2_health <= 0.0:
            match_over = true
            status_label.text = "KNOCKOUT — " + ("CPU WINS" if p1_health <= 0.0 else "PLAYER WINS") + "  |  Press R to restart"
    else:
        status_label.text = "MISS"
    if heavy:
        status_label.text = "HEAVY HIT" if dist <= 2.7 else "HEAVY MISS"
    else:
        status_label.text = "HIT" if dist <= ATTACK_RANGE else "MISS"

func _animate_attack(fighter: Dictionary, heavy: bool) -> void:\n    var arm: Node3D = fighter.right_arm\n    var start := arm.rotation\n    var swing := Vector3(-1.0 if heavy else -0.72, 0.0, 0.0)\n    var tween := create_tween()\n    tween.tween_property(arm, "rotation", start + swing, 0.09)\n    tween.tween_property(arm, "rotation", start, 0.18)\n\nfunc _update_fighter_visual(fighter: Dictionary, flash: float) -> void:
    var mat: StandardMaterial3D = fighter.body.material_override
    mat.albedo_color = Color.WHITE if flash > 0.0 else fighter.base

func _build_hud() -> void:
    var layer := CanvasLayer.new()
    add_child(layer)
    var panel := PanelContainer.new()
    panel.anchor_left = 0.0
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
    var ltitle := Label.new()
    ltitle.text = "PLAYER 1"
    left.add_child(ltitle)
    p1_bar = ProgressBar.new()
    p1_bar.max_value = 100
    p1_bar.value = 100
    p1_bar.show_percentage = false
    left.add_child(p1_bar)
    status_label = Label.new()
    status_label.text = "FIGHT!  WASD / ARROWS • J PUNCH • K HEAVY • L BLOCK"
    status_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
    status_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
    status_label.custom_minimum_size = Vector2(260, 50)
    row.add_child(status_label)
    var right := VBoxContainer.new()
    right.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    row.add_child(right)
    var rtitle := Label.new()
    rtitle.text = "CPU"
    rtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
    right.add_child(rtitle)
    p2_bar = ProgressBar.new()
    p2_bar.max_value = 100
    p2_bar.value = 100
    p2_bar.show_percentage = false
    right.add_child(p2_bar)

func _build_touch_controls() -> void:
    touch_layer = CanvasLayer.new()
    add_child(touch_layer)
    var dpad := HBoxContainer.new()
    dpad.anchor_left = 0.02
    dpad.anchor_top = 0.78
    dpad.anchor_bottom = 0.98
    dpad.add_theme_constant_override("separation", 6)
    touch_layer.add_child(dpad)
    var updown := VBoxContainer.new()
    updown.add_theme_constant_override("separation", 4)
    dpad.add_child(updown)
    _touch_button(updown, "↑", "move_forward")
    var lr := HBoxContainer.new()
    updown.add_child(lr)
    _touch_button(lr, "←", "move_left")
    _touch_button(lr, "↓", "move_back")
    _touch_button(lr, "→", "move_right")
    var spacer := Control.new()
    spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
    dpad.add_child(spacer)
    var actions := VBoxContainer.new()
    actions.anchor_left = 0.78
    actions.anchor_right = 0.98
    actions.anchor_top = 0.76
    actions.anchor_bottom = 0.98
    actions.add_theme_constant_override("separation", 8)
    touch_layer.add_child(actions)
    var top := HBoxContainer.new()
    actions.add_child(top)
    _touch_button(top, "HEAVY", "heavy")
    _touch_button(top, "BLOCK", "block")
    var bottom := HBoxContainer.new()
    actions.add_child(bottom)
    _touch_button(bottom, "PUNCH", "attack")

func _touch_button(parent: Node, caption: String, action: String) -> void:
    var button := Button.new()
    button.text = caption
    button.custom_minimum_size = Vector2(64, 54)
    button.add_theme_font_size_override("font_size", 16)
    button.button_down.connect(func(): Input.action_press(action))
    button.button_up.connect(func(): Input.action_release(action))
    parent.add_child(button)

func _update_hud() -> void:
    p1_bar.value = p1_health
    p2_bar.value = p2_health
