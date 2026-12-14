extends Control

const Preview := preload("res://fickle_preview.gd")

var _preview := Preview.new()
var _choices: Array[String] = ["A"]
var _elapsed := 0.0


func _ready() -> void:
	_preview.set_visible_choices(_choices)
	add_child(_preview)
	var buttons := HBoxContainer.new()
	buttons.position = Vector2(12, 12)
	add_child(buttons)
	_add_button(buttons, "A", ["A"])
	_add_button(buttons, "B", ["B"])
	_add_button(buttons, "A + B", ["A", "B"])


func _add_button(row: HBoxContainer, caption: String, choices: Array[String]) -> void:
	var button := Button.new()
	button.text = caption
	button.pressed.connect(_select.bind(choices))
	row.add_child(button)


func _select(choices: Array[String]) -> void:
	_choices = choices
	_preview.set_visible_choices(choices)
	queue_redraw()


func _process(delta: float) -> void:
	_elapsed += delta
	queue_redraw()


func _draw() -> void:
	var width := size.x / _choices.size()
	for index in _choices.size():
		var choice := _choices[index]
		var panel := Rect2(Vector2(width * index, 0), Vector2(width, size.y))
		var is_a := choice == "A"
		var center := panel.get_center()
		var radius := minf(width, size.y) * 0.22
		var orbit := Vector2.from_angle(_elapsed * (1.0 if is_a else -1.0)) * radius
		draw_rect(panel, Color("24394e") if is_a else Color("523244"))
		draw_arc(center, radius, 0, TAU, 72, Color("ffffff70"), 2.0, true)
		draw_circle(center + orbit, 12, Color("9eddff") if is_a else Color("ffb68d"))
		draw_string(ThemeDB.fallback_font, center + Vector2(-7, 7), choice)
