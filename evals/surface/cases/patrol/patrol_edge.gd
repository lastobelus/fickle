extends CharacterBody2D
## Enemy patrol: turns around when there is no floor ahead.

const SPEED := 70.0
const GRAVITY := 1100.0
const LOOK_AHEAD := 16.0

var _dir := 1.0
var _probe: RayCast2D


func _ready() -> void:
	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(24, 24)
	shape.shape = rect
	add_child(shape)
	var box := ColorRect.new()
	box.color = Color(0.8, 0.25, 0.25)
	box.size = Vector2(24, 24)
	box.position = Vector2(-12, -12)
	add_child(box)
	_probe = RayCast2D.new()
	_probe.target_position = Vector2(0, 30)
	add_child(_probe)


func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y += GRAVITY * delta
	_probe.position.x = _dir * LOOK_AHEAD
	_probe.force_raycast_update()
	if is_on_floor() and not _probe.is_colliding():
		_dir = -_dir
		_probe.position.x = _dir * LOOK_AHEAD
	velocity.x = _dir * SPEED
	move_and_slide()
