extends Node
## Flies the player's camera along a shot's keyframes, for recording with
## Godot's Movie Maker. flythrough.gd adds it to the scene; shoot.py runs that.
##
## A shot is a JSON file:
##   {"scene": "res://demo.tscn",        optional, the default
##    "args": ["--world", "-3"],          optional, passed to the player as user args
##    "fov": 70, "render_scale": 1.0,     optional
##    "fractal": {"region_transition": 100},  optional, set on the world's fractal
##    "pre_roll": 1.0, "post_roll": 1.0,  seconds held on the first and last view
##    "ease_ends": true,                  start and stop gently (else keep moving)
##    "keys": [{"t": 0, "camera": "x,y,z,dx,dy,dz"},
##             {"t": 6, "at": [x, y, z], "target": [x, y, z]}]}
## "camera" takes what player.gd's P key prints (with or without "--camera").
##
## Rendering (record = false): hold the first view until erosion and its detail
## have settled, then pre_roll, the path, post_roll, and quit. The frame the
## pre-roll started on is written to the meta file, so shoot.py can trim the
## settling off. It also lists the GPU time of every frame from the pre-roll
## on (gpu_ms), as Godot measures it: real timings even though Movie Maker
## doesn't run in real time.
##
## Recording (record = true): fly as usual. K adds the current view as a key
## (4 s after the last one) and saves the shot; Backspace removes the last key;
## Enter plays the path in real time, then hands the camera back.

var shot: Dictionary = {}
var shot_path := ""
var meta_path := ""
var record := false

var _player: Node
var _world: Node
var _keys: Array = [] # [{t, at, look}]
var _state := "settling" # settling, preroll, path, free
var _frame := 0
var _still := 0
var _t := 0.0
var _start_frame := -1
var _gpu_ms: Array = []


func _ready() -> void:
	process_priority = 1000 # after the player has moved
	_player = get_parent().get_node("Player")
	_world = get_parent().get_node("ManifoldWorld")
	var hud := get_parent().get_node_or_null("DemoHud")
	if hud:
		hud.visible = false
		hud.process_mode = Node.PROCESS_MODE_DISABLED # also stops its idle reset
	if shot.has("fov"):
		_player.get_node("Camera3D").fov = float(shot.fov)
	var fractal: Resource = _world.fractal
	for key in shot.get("fractal", {}):
		fractal.set(key, shot.fractal[key])
	if shot.has("render_scale"):
		get_viewport().scaling_3d_scale = float(shot.render_scale)
	_load_keys()
	RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)
	if record:
		_state = "free"
		print("RECORD %s: K adds a key, Backspace removes the last, Enter previews (%d keys)"
			% [shot_path, _keys.size()])
	elif _keys.is_empty():
		push_error("shot has no keys: " + shot_path)
		get_tree().quit(1)


func _load_keys() -> void:
	_keys.clear()
	for k in shot.get("keys", []):
		var at: Vector3
		var look: Vector3
		if k.has("camera"):
			var v: PackedFloat64Array = String(k.camera).replace("--camera", "").strip_edges().split_floats(",")
			at = Vector3(v[0], v[1], v[2])
			look = Vector3(v[3], v[4], v[5])
		else:
			at = Vector3(k.at[0], k.at[1], k.at[2])
			look = Vector3(k.target[0], k.target[1], k.target[2]) - at
		_keys.append({"t": float(k.t), "at": at, "look": look.normalized()})


func _process(delta: float) -> void:
	_frame += 1
	if _start_frame >= 0:
		_gpu_ms.append(snappedf(RenderingServer.viewport_get_measured_render_time_gpu(
			get_viewport().get_viewport_rid()), 0.01))
	match _state:
		"settling":
			_place(0.0)
			if _frame < 10:
				return
			# Settled once nothing has been baking for a second (detail too,
			# unless the shot says not to wait for it), or at settle_timeout.
			_t += delta
			var eroding: bool = _world.is_eroding()
			var detail: bool = _world.is_eroding_detail() and bool(shot.get("wait_detail", true))
			_still = 0 if eroding or detail else _still + 1
			if _frame % 60 == 0:
				print("settling: %.0f s, eroding %s, detail %s" % [_t, eroding, detail])
			var settled := _still >= 60 or _t >= float(shot.get("settle_timeout", 20.0))
			if settled:
				if _still < 60:
					push_warning("world didn't settle in %.0f s; recording anyway" % _t)
				_state = "preroll"
				_t = 0.0
				_start_frame = _frame
				print("SHOT start frame %d" % _start_frame)
		"preroll":
			_place(0.0)
			_t += delta
			if _t >= float(shot.get("pre_roll", 1.0)):
				_state = "path"
				_t = 0.0
		"path":
			_t += delta
			_place(_t)
			if _t >= _duration() + (0.0 if record else float(shot.get("post_roll", 1.0))):
				if record:
					_state = "free"
					print("preview done")
				else:
					_finish()


func _finish() -> void:
	if meta_path != "":
		var f := FileAccess.open(meta_path, FileAccess.WRITE)
		f.store_string(JSON.stringify({"start_frame": _start_frame, "frames": _frame,
			"fps": Engine.get_physics_ticks_per_second(), "gpu_ms": _gpu_ms}))
		f.close()
	get_tree().quit()


func _duration() -> float:
	return _keys[-1].t if _keys.size() else 0.0


func _place(t: float) -> void:
	if _keys.is_empty():
		return
	var at: Vector3 = _sample(t, "at")
	var look: Vector3 = _sample(t, "look")
	_player._place_camera(at, look)


# Cubic Hermite through the keys, with tangents scaled to each key's timing so
# speed carries smoothly through them; zero tangents at the ends when easing.
func _sample(t: float, field: String) -> Vector3:
	var n := _keys.size()
	if n == 1 or t <= _keys[0].t:
		return _keys[0][field]
	if t >= _keys[n - 1].t:
		return _keys[n - 1][field]
	var i := 0
	while _keys[i + 1].t < t:
		i += 1
	var t0: float = _keys[i].t
	var t1: float = _keys[i + 1].t
	var h := t1 - t0
	var u := (t - t0) / h
	var p0: Vector3 = _keys[i][field]
	var p1: Vector3 = _keys[i + 1][field]
	var m0 := _tangent(i, field) * h
	var m1 := _tangent(i + 1, field) * h
	var u2 := u * u
	var u3 := u2 * u
	return (2 * u3 - 3 * u2 + 1) * p0 + (u3 - 2 * u2 + u) * m0 \
		+ (-2 * u3 + 3 * u2) * p1 + (u3 - u2) * m1


func _tangent(i: int, field: String) -> Vector3:
	var n := _keys.size()
	if i == 0 or i == n - 1:
		if bool(shot.get("ease_ends", true)):
			return Vector3.ZERO
		var a := maxi(i - 1, 0)
		var b := mini(i + 1, n - 1)
		return (_keys[b][field] - _keys[a][field]) / (_keys[b].t - _keys[a].t)
	return (_keys[i + 1][field] - _keys[i - 1][field]) / (_keys[i + 1].t - _keys[i - 1].t)


func _unhandled_input(event: InputEvent) -> void:
	if not record or not (event is InputEventKey) or not event.pressed or event.echo:
		return
	match event.keycode:
		KEY_K:
			var cam: Camera3D = _player.get_node("Camera3D")
			var at := cam.global_position
			var look := -cam.global_basis.z
			var t: float = 0.0 if _keys.is_empty() else _keys[-1].t + 4.0
			var keys: Array = shot.get("keys", [])
			keys.append({"t": t, "camera": "%.3f,%.3f,%.3f,%.5f,%.5f,%.5f"
				% [at.x, at.y, at.z, look.x, look.y, look.z]})
			shot["keys"] = keys
			_save()
			print("key %d at t=%.1f" % [keys.size(), t])
		KEY_BACKSPACE:
			var keys: Array = shot.get("keys", [])
			if keys.size():
				keys.pop_back()
				_save()
				print("removed the last key, %d left" % keys.size())
		KEY_ENTER, KEY_KP_ENTER:
			if _keys.size():
				_state = "path"
				_t = 0.0
				print("previewing %.1f s" % _duration())


func _save() -> void:
	var f := FileAccess.open(shot_path, FileAccess.WRITE)
	f.store_string(JSON.stringify(shot, "  "))
	f.close()
	_load_keys()
