extends CharacterBody2D
## The player: a box that runs and jumps.

signal fell
signal landed

const SPEED := 220.0
const JUMP_VELOCITY := -430.0
const GRAVITY := 1100.0
const FALL_LIMIT := 900.0

var body: ColorRect
var _was_on_floor := false


func _ready() -> void:
	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(24, 32)
	shape.shape = rect
	add_child(shape)
	body = ColorRect.new()
	body.color = Color(0.95, 0.75, 0.2)
	body.size = Vector2(24, 32)
	body.position = Vector2(-12, -16)
	add_child(body)


func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y += GRAVITY * delta
	elif Input.is_action_just_pressed("ui_accept"):
		velocity.y = JUMP_VELOCITY
	velocity.x = Input.get_axis("ui_left", "ui_right") * SPEED
	move_and_slide()
	if is_on_floor() and not _was_on_floor:
		landed.emit()
	_was_on_floor = is_on_floor()
	if position.y > FALL_LIMIT:
		fell.emit()
