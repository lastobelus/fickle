extends CharacterBody2D
## Enemy patrol: walks a fixed distance either side of where it started.

const SPEED := 70.0
const GRAVITY := 1100.0
const RANGE := 100.0

var _dir := 1.0
var _home_x := 0.0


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
	_home_x = position.x


func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y += GRAVITY * delta
	if absf(position.x - _home_x) >= RANGE:
		_dir = signf(_home_x - position.x)
	velocity.x = _dir * SPEED
	move_and_slide()
