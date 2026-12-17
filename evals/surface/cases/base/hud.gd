extends CanvasLayer
## On-screen counters.

var coin_label: Label


func _ready() -> void:
	coin_label = Label.new()
	coin_label.position = Vector2(16, 12)
	add_child(coin_label)
	set_coins(0)


func set_coins(count: int) -> void:
	coin_label.text = "Coins: %d" % count
