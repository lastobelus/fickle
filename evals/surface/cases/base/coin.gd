extends Area2D
## A coin. Disappears when the player touches it.

signal collected


func _ready() -> void:
	var shape := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = 10
	shape.shape = circle
	add_child(shape)
	var dot := ColorRect.new()
	dot.color = Color(1.0, 0.85, 0.1)
	dot.size = Vector2(14, 14)
	dot.position = Vector2(-7, -7)
	add_child(dot)
	body_entered.connect(_on_body_entered)


func _on_body_entered(_body: Node2D) -> void:
	collected.emit()
	queue_free()
