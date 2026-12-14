extends SceneTree


class TickingGame extends Node:
	var ticks := 0

	func _process(_delta: float) -> void:
		ticks += 1


class FixturePreview extends "res://fickle_preview.gd":
	var shown := true
	var focused := false
	var focus_attempts := 0

	func _native_window_visible() -> bool:
		return shown

	func _native_window_focused() -> bool:
		return focused

	func _raise_native_window() -> void:
		focus_attempts += 1
		# The first request is refused. The second is observed as focused.
		focused = focus_attempts == 2

	func has_native_window() -> bool:
		return super._native_window_visible()


func _initialize() -> void:
	call_deferred("_run")


func _run() -> void:
	var game := TickingGame.new()
	root.add_child(game)
	var adapter := FixturePreview.new()
	var overlays: Array[bool] = []
	adapter.dimmed_changed.connect(func(dimmed: bool) -> void: overlays.append(dimmed))
	adapter.set_visible_choices(["A"])
	root.add_child(adapter)
	assert(not adapter.has_native_window(), "The headless display has no visible native window")
	assert(await _wait_until(func() -> bool: return adapter.focus_attempts == 1))
	assert(adapter._overlay.visible and adapter._overlay.mouse_filter == Control.MOUSE_FILTER_IGNORE)
	var before := game.ticks
	await create_timer(0.35).timeout
	assert(not paused and game.ticks > before, "The game must continue while dimmed")
	assert(adapter._overlay.visible, "The dimmed state must be live while the game is ticking")
	adapter.set_visible_choices(["B"])
	await create_timer(0.35).timeout
	adapter.set_visible_choices(["B", "A", "A"])
	assert(await _wait_until(func() -> bool: return adapter.focus_attempts == 2))
	assert(not adapter._overlay.visible)
	await create_timer(1.35).timeout
	adapter.shown = false
	assert(await _wait_until(func() -> bool: return adapter._overlay.visible))
	adapter.shown = true
	adapter.focused = false
	adapter.set_visible_choices(["B"])
	assert(await _wait_until(func() -> bool: return adapter._session_path.ends_with("/session-2")))
	assert(overlays == [true, false, true, false], "Show, hide and disconnect should report only actual overlay changes")
	await create_timer(0.35).timeout
	assert(adapter.focus_attempts == 2, "A repeated focus request must not raise the window")
	print("Fickle loopback probe passed")
	quit()


func _wait_until(condition: Callable) -> bool:
	var deadline := Time.get_ticks_msec() + 5000
	while not condition.call() and Time.get_ticks_msec() < deadline:
		await create_timer(0.025).timeout
	return condition.call()
