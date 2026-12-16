extends SceneTree
## Entry point for shoot.py: loads the shot's scene and adds shot_driver.gd to
## it. Runs from res://.godot/video/ (shoot.py copies it there), since
## Godot's -s takes only res:// paths and .godot/ is ignored by git.
##
## User args: --shot PATH [--meta PATH] [--record], then the shot's own args,
## which player.gd reads as usual.

const Driver := preload("res://.godot/video/shot_driver.gd")


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var shot_path := _arg(args, "--shot")
	var shot: Dictionary = {}
	if shot_path != "" and FileAccess.file_exists(shot_path):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(shot_path))
		if parsed is Dictionary:
			shot = parsed
	var scene: Node = load(String(shot.get("scene", "res://demo.tscn"))).instantiate()
	var driver := Driver.new()
	driver.name = "ShotDriver"
	driver.shot = shot
	driver.shot_path = shot_path
	driver.meta_path = _arg(args, "--meta")
	driver.record = "--record" in args
	scene.add_child(driver)
	root.add_child(scene)


func _arg(args: PackedStringArray, name: String) -> String:
	var i := args.find(name)
	return args[i + 1] if i >= 0 and i + 1 < args.size() else ""
