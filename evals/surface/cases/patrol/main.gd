extends Node2D
## Builds the level from data and wires the pieces together.

const PlayerScript := preload("res://player.gd")
const CoinScript := preload("res://coin.gd")
const HudScript := preload("res://hud.gd")
const EnemyPatrol := preload("res://patrol_range.gd")

const SPAWN := Vector2(120, 380)
const ENEMY_SPAWN := Vector2(580, 364)

# x, y, width of each platform. Each is 20 px thick.
const PLATFORMS := [
	[0, 440, 420],
	[500, 380, 160],
	[720, 320, 90],
	[860, 260, 70],
	[1000, 320, 300],
]

const COINS := [
	Vector2(560, 340),
	Vector2(765, 280),
	Vector2(895, 220),
	Vector2(1100, 280),
]

var player
var hud
var coins_collected := 0


func _ready() -> void:
	for p in PLATFORMS:
		add_child(_make_platform(p[0], p[1], p[2]))
	player = PlayerScript.new()
	player.name = "Player"
	player.position = SPAWN
	player.fell.connect(_on_player_fell)
	add_child(player)
	var camera := Camera2D.new()
	camera.name = "Camera"
	player.add_child(camera)
	hud = HudScript.new()
	hud.name = "Hud"
	add_child(hud)
	var enemy = EnemyPatrol.new()
	enemy.name = "Enemy"
	enemy.position = ENEMY_SPAWN
	add_child(enemy)
	for c in COINS:
		var coin = CoinScript.new()
		coin.position = c
		coin.collected.connect(_on_coin_collected)
		add_child(coin)


func _make_platform(x: float, y: float, width: float) -> StaticBody2D:
	var body := StaticBody2D.new()
	body.position = Vector2(x, y)
	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(width, 20)
	shape.shape = rect
	shape.position = Vector2(width / 2.0, 10)
	body.add_child(shape)
	var slab := ColorRect.new()
	slab.color = Color(0.25, 0.3, 0.4)
	slab.size = Vector2(width, 20)
	body.add_child(slab)
	return body


func _on_coin_collected() -> void:
	coins_collected += 1
	hud.set_coins(coins_collected)


func _on_player_fell() -> void:
	player.position = SPAWN
	player.velocity = Vector2.ZERO
