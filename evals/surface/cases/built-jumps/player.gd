extends CharacterBody2D
## The player: a box that runs and jumps.

signal fell
signal landed

enum JumpFeel { FLOATY, SNAPPY }

const SPEED := 220.0
const FALL_LIMIT := 900.0

# Two jump feels to try. F1 flips between them.
const FEELS := {
	JumpFeel.FLOATY: {"jump": -400.0, "rise": 780.0, "fall": 900.0, "cut_on_release": false},
	JumpFeel.SNAPPY: {"jump": -540.0, "rise": 1500.0, "fall": 2100.0, "cut_on_release": true},
}

var jump_feel := JumpFeel.FLOATY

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


func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_F1:
		jump_feel = JumpFeel.SNAPPY if jump_feel == JumpFeel.FLOATY else JumpFeel.FLOATY


func _physics_process(delta: float) -> void:
	var feel: Dictionary = FEELS[jump_feel]
	if not is_on_floor():
		velocity.y += (feel["rise"] if velocity.y < 0.0 else feel["fall"]) * delta
		if feel["cut_on_release"] and velocity.y < 0.0 and Input.is_action_just_released("ui_accept"):
			velocity.y *= 0.4
	elif Input.is_action_just_pressed("ui_accept"):
		velocity.y = feel["jump"]
	velocity.x = Input.get_axis("ui_left", "ui_right") * SPEED
	move_and_slide()
	if is_on_floor() and not _was_on_floor:
		landed.emit()
	_was_on_floor = is_on_floor()
	if position.y > FALL_LIMIT:
		fell.emit()
