extends Node
## One adapter per preview process. The root Window is the preview surface.

signal dimmed_changed(dimmed: bool)

const POLL_MS := 200
const HEARTBEAT_MS := 1000
const RETRY_MS := 1000
const DEFAULT_URL := "http://127.0.0.1:49363"

enum StateCall { IDLE, REGISTER, POLL }

var _base_url: String
var _review_id: String
var _preview_token: String
var _preview_id: String
var _session_path := ""
var _session_token := ""
var _seq := 0
var _revision := -1
var _handled_focus_requests: Dictionary = {}
var _choices: Array[String] = []

var _window: Window
var _overlay: ColorRect
var _state_http: HTTPRequest
var _presentation_http: HTTPRequest
var _state_call := StateCall.IDLE
var _presentation_in_flight := false
var _next_state_at := 0
var _next_heartbeat_at := 0
var _presentation_retry_at := 0
var _report_presentation := true
var _last_visible: Array[String] = []
var _last_foreground := false


## Update this after changing what the game actually displays. [] clears both choices.
func set_visible_choices(choices: Array[String]) -> void:
	for choice in choices:
		if choice != "A" and choice != "B":
			push_warning("Fickle preview choices must be A or B.")
			return
	_choices.clear()
	for choice in ["A", "B"]:
		if choice in choices:
			_choices.append(choice)


func _ready() -> void:
	set_process(false)
	_base_url = OS.get_environment("FICKLE_URL").strip_edges().trim_suffix("/")
	_review_id = OS.get_environment("FICKLE_REVIEW_ID")
	_preview_token = OS.get_environment("FICKLE_PREVIEW_TOKEN")
	_preview_id = OS.get_environment("FICKLE_PREVIEW_ID")
	if _review_id.is_empty() or _preview_token.is_empty() or _preview_id.is_empty():
		if not (_review_id.is_empty() and _preview_token.is_empty() and _preview_id.is_empty()):
			push_warning("Fickle preview requires FICKLE_REVIEW_ID, FICKLE_PREVIEW_TOKEN and FICKLE_PREVIEW_ID.")
		return
	if _base_url.is_empty():
		_base_url = DEFAULT_URL

	process_mode = Node.PROCESS_MODE_ALWAYS
	_window = get_tree().root
	_state_http = _new_http_request(_on_state_completed)
	_presentation_http = _new_http_request(_on_presentation_completed)
	_add_overlay()
	set_process(true)


func _new_http_request(on_completed: Callable) -> HTTPRequest:
	var http := HTTPRequest.new()
	http.timeout = 2.0
	http.max_redirects = 0
	http.request_completed.connect(on_completed)
	add_child(http)
	return http


func _add_overlay() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 1025
	add_child(layer)
	_overlay = ColorRect.new()
	_overlay.color = Color(0, 0, 0, 0.48)
	_overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_overlay.hide()
	layer.add_child(_overlay)
	_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


func _process(_delta: float) -> void:
	var now := Time.get_ticks_msec()
	if _session_path.is_empty():
		if _state_call == StateCall.IDLE and not _presentation_in_flight and now >= _next_state_at:
			_register(now)
		return

	_send_presentation_if_due(now)
	if _state_call == StateCall.IDLE and now >= _next_state_at:
		_poll_state(now)


func _register(now: int) -> void:
	_next_state_at = now + RETRY_MS
	var body := {"reviewId": _review_id, "previewId": _preview_id, "pid": OS.get_process_id()}
	if _send(_state_http, "/v1/previews", _preview_token, HTTPClient.METHOD_POST, body) == OK:
		_state_call = StateCall.REGISTER


func _poll_state(now: int) -> void:
	_next_state_at = now + POLL_MS
	if _send(_state_http, _session_path + "/state", _session_token, HTTPClient.METHOD_GET) == OK:
		_state_call = StateCall.POLL
	else:
		_set_dimmed(false)


func _send(
	http: HTTPRequest, path: String, token: String, method: HTTPClient.Method, body: Dictionary = {}
) -> Error:
	var headers := PackedStringArray(["Authorization: Bearer " + token, "Accept: application/json"])
	if body.is_empty():
		return http.request(_base_url + path, headers, method)
	headers.append("Content-Type: application/json")
	return http.request(_base_url + path, headers, method, JSON.stringify(body))


func _send_presentation_if_due(now: int) -> void:
	if _presentation_in_flight or now < _presentation_retry_at:
		return
	var visible: Array[String] = []
	var foreground := false
	if _native_window_visible():
		visible = _choices.duplicate()
		foreground = _native_window_focused()
	if (not _report_presentation and now < _next_heartbeat_at
			and visible == _last_visible and foreground == _last_foreground):
		return

	_seq += 1
	var body := {"seq": _seq, "foreground": foreground, "visible": visible}
	var err := _send(_presentation_http, _session_path + "/presentation", _session_token,
			HTTPClient.METHOD_PUT, body)
	if err != OK:
		_presentation_retry_at = now + RETRY_MS
		return
	_presentation_in_flight = true
	_report_presentation = false
	_last_visible = visible
	_last_foreground = foreground
	_next_heartbeat_at = now + HEARTBEAT_MS


func _native_window_visible() -> bool:
	return _window.visible and _window.mode != Window.MODE_MINIMIZED and _window.can_draw()


func _native_window_focused() -> bool:
	return DisplayServer.window_is_focused(_window.get_window_id())


func _raise_native_window() -> void:
	if DisplayServer.get_name() == "headless":
		return
	if _window.mode == Window.MODE_MINIMIZED:
		_window.mode = Window.MODE_WINDOWED
	_window.grab_focus()


func _on_state_completed(result: int, status: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	var call_kind := _state_call
	_state_call = StateCall.IDLE
	if call_kind == StateCall.POLL and _session_path.is_empty():
		return  # The other request already reported session expiry.
	if result != HTTPRequest.RESULT_SUCCESS:
		if call_kind == StateCall.POLL:
			_set_dimmed(false)
		return
	if call_kind == StateCall.POLL and _is_expired(status):
		_forget_session()
		return
	if status < 200 or status >= 300:
		if call_kind == StateCall.POLL:
			_set_dimmed(false)
		return
	var json := JSON.new()
	if json.parse(body.get_string_from_utf8()) != OK or not (json.data is Dictionary):
		return
	if call_kind == StateCall.REGISTER:
		_accept_session(json.data)
	elif call_kind == StateCall.POLL:
		_apply_state(json.data)


func _accept_session(response: Dictionary) -> void:
	var session_id: Variant = response.get("sessionId")
	var token: Variant = response.get("sessionToken")
	if not (session_id is String and token is String) or session_id.is_empty() or token.is_empty():
		return
	_session_path = "/v1/previews/" + session_id.uri_encode()
	_session_token = token
	_next_state_at = 0
	_presentation_retry_at = 0
	_report_presentation = true


func _apply_state(state: Dictionary) -> void:
	var revision: Variant = state.get("revision")
	var dimmed: Variant = state.get("dimmed")
	var focus_id: Variant = state.get("focusRequestId")
	if not (revision is int or revision is float) or not dimmed is bool:
		return
	if revision < _revision:
		return
	_revision = int(revision)
	_set_dimmed(dimmed)
	if focus_id is String and not focus_id.is_empty() and not _handled_focus_requests.has(focus_id):
		_handled_focus_requests[focus_id] = true
		_raise_native_window()
		# The next sample reports the observed state even if activation failed or was already true.
		_report_presentation = true


func _on_presentation_completed(result: int, status: int, _headers: PackedStringArray, _body: PackedByteArray) -> void:
	_presentation_in_flight = false
	if _session_path.is_empty():
		return
	if result == HTTPRequest.RESULT_SUCCESS and _is_expired(status):
		_forget_session()
	elif result != HTTPRequest.RESULT_SUCCESS or status < 200 or status >= 300:
		_report_presentation = true
		_presentation_retry_at = Time.get_ticks_msec() + RETRY_MS


func _is_expired(status: int) -> bool:
	return status in [401, 403, 404, 410]


func _set_dimmed(dimmed: bool) -> void:
	if _overlay.visible == dimmed:
		return
	_overlay.visible = dimmed
	dimmed_changed.emit(dimmed)


func _forget_session() -> void:
	_session_path = ""
	_session_token = ""
	_seq = 0
	_revision = -1
	_handled_focus_requests.clear()
	_set_dimmed(false)
	_next_state_at = Time.get_ticks_msec() + RETRY_MS
