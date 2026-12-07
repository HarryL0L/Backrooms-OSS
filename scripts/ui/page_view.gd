class_name PageView
extends Control
## A notebook page (Notebook / Discovery) full screen: the torn sheet
## (shaders/notebook_paper.gdshader) with the writer's number and date and
## their text in a handwriting face (First Time Writing!, CC0: see
## assets/discovery/LICENSE.md), the ruled lines under the text, the mark
## sketched under it where the page draws it. Any tap, click or key (Use,
## Esc, Enter, Space, the back gesture through the game) puts it away.
## The text fits itself to the screen (phones in landscape included).

signal closed

const FONT := "res://assets/discovery/first_time_writing.ttf"
const INK := Color(0.15, 0.18, 0.33, 0.93)
const MAX_FS := 30
const MIN_FS := 17

var page := {}
var _shade: ColorRect
var _sheet: Control
var _paper: ColorRect
var _paper_mat: ShaderMaterial
var _num: Label
var _date: Label
var _body: Label
var _sketch: TextureRect
var _hint: Label
var _audio: AudioStreamPlayer
var _font: Font
var _opened_at := 0
var _note := ""
var _shadow_mat: ShaderMaterial
static var _sketch_tex: ImageTexture


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_font = load(FONT) if ResourceLoader.exists(FONT) else get_theme_default_font()
	_shade = ColorRect.new()
	_shade.color = Color(0.0, 0.0, 0.0, 0.78)
	_shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_shade)
	_sheet = Control.new()
	_sheet.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_sheet)
	# A soft shadow under the sheet.
	# (The paper shader in shadow mode, so it has the torn edge too.)
	var sh := ColorRect.new()
	sh.name = "Shadow"
	sh.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_shadow_mat = ShaderMaterial.new()
	_shadow_mat.shader = load("res://shaders/notebook_paper.gdshader")
	_shadow_mat.set_shader_parameter("shadow", 0.45)
	sh.material = _shadow_mat
	_sheet.add_child(sh)
	_paper = ColorRect.new()
	_paper.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_paper_mat = ShaderMaterial.new()
	_paper_mat.shader = _shadow_mat.shader
	_paper.material = _paper_mat
	_sheet.add_child(_paper)
	_num = _hand_label(HORIZONTAL_ALIGNMENT_LEFT)
	_date = _hand_label(HORIZONTAL_ALIGNMENT_RIGHT)
	_body = _hand_label(HORIZONTAL_ALIGNMENT_LEFT)
	_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_sketch = TextureRect.new()
	_sketch.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_sketch.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_sketch.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	_sheet.add_child(_sketch)
	_hint = UITheme.title_label("", 17)
	_hint.add_theme_color_override("font_color", UITheme.DIM)
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_hint)
	_audio = AudioStreamPlayer.new()
	_audio.stream = AudioSynth.cached("rustle")
	_audio.volume_db = -8.0
	add_child(_audio)
	resized.connect(_layout)
	hide()


func _hand_label(align: HorizontalAlignment) -> Label:
	var l := Label.new()
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.horizontal_alignment = align
	l.add_theme_font_override("font", _font)
	l.add_theme_color_override("font_color", INK)
	l.add_theme_constant_override("line_spacing", 2)
	_sheet.add_child(l)
	return l


## Shows page `p` (a Discovery page). `note`: a line under it ("Kept...").
func open(p: Dictionary, note := "", touch := false) -> void:
	page = p
	_note = note
	_num.text = "%d." % int(p.get("n", 0))
	_date.text = String(p.get("date", ""))
	_body.text = String(p.get("text", ""))
	_sketch.visible = String(p.get("sketch", "")) == "mark"
	if _sketch.visible:
		if _sketch_tex == null:
			var img := EntranceTell.mark_image(192, Color(INK.r, INK.g, INK.b), 4.0)
			img.generate_mipmaps()
			_sketch_tex = ImageTexture.create_from_image(img)
		_sketch.texture = _sketch_tex
	var how := "Tap anywhere to put it away" if touch else "Press any key or click to put it away"
	_hint.text = how if note == "" else "%s     ·     %s" % [note, how]
	_paper_mat.set_shader_parameter("seed", float(int(p.get("n", 0)) * 17 % 97))
	_shadow_mat.set_shader_parameter("seed", float(int(p.get("n", 0)) * 17 % 97))
	show()
	_layout()
	_opened_at = Time.get_ticks_msec()
	modulate.a = 0.0
	_sheet.position.y += 18.0
	var tw := create_tween().set_parallel(true)
	tw.tween_property(self, "modulate:a", 1.0, 0.22)
	tw.tween_property(_sheet, "position:y", _sheet.position.y - 18.0, 0.3).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	_audio.play()


func close() -> void:
	if not visible:
		return
	hide()
	closed.emit()


func _input(event: InputEvent) -> void:
	if not visible:
		return
	var press := false
	if event is InputEventScreenTouch and event.pressed:
		press = true
	elif event is InputEventMouseButton and event.pressed and event.device != InputEvent.DEVICE_ID_EMULATION \
			and event.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT]:
		press = true
	elif (event is InputEventKey or event is InputEventJoypadButton) and event.is_pressed() and not event.is_echo():
		press = true
	if not press:
		return
	get_viewport().set_input_as_handled()
	# (Not the very press that picked it up.)
	if Time.get_ticks_msec() - _opened_at < 350:
		return
	close()


## Sizes the sheet to the screen and fits the text to it: a wide field
## notebook's page, as tall as the screen allows, the writing as big as
## fits, the rules lined up under the writing.
func _layout() -> void:
	if not visible:
		return
	var vs := size
	if vs.x < 10.0:
		vs = get_viewport_rect().size
	var h := minf(vs.y * 0.86, 900.0)
	var w := minf(vs.x * 0.92, h * 1.08)
	_sheet.size = Vector2(w, h)
	_sheet.position = Vector2((vs.x - w) * 0.5, (vs.y - h) * 0.5 - vs.y * 0.025)
	_sheet.pivot_offset = _sheet.size * 0.5
	_sheet.rotation = (float(int(page.get("n", 0)) % 5) - 2.0) * 0.004
	_paper.size = _sheet.size
	var shadow := _sheet.get_node("Shadow") as ColorRect
	shadow.position = Vector2(6, 9)
	shadow.size = _sheet.size
	_paper_mat.set_shader_parameter("aspect", w / h)
	_shadow_mat.set_shader_parameter("aspect", w / h)
	_hint.position = Vector2(16.0, vs.y - 34.0)
	_hint.size = Vector2(vs.x - 32.0, 26.0)
	# The writing: the biggest size that fits.
	var mx := w * 0.075 + 8.0
	var top := h * 0.075
	var tw := w - mx * 1.55
	var sketch_h := 0.0
	var fs := MAX_FS
	var lh := 0.0
	while fs >= MIN_FS:
		lh = _font.get_height(fs) + 2.0
		sketch_h = lh * 3.2 if _sketch.visible else 0.0
		var hdr := lh * 1.25
		var th := _font.get_multiline_string_size(_body.text, HORIZONTAL_ALIGNMENT_LEFT, tw, fs, -1, \
				TextServer.BREAK_MANDATORY | TextServer.BREAK_WORD_BOUND).y
		var lines := roundf(th / maxf(_font.get_height(fs), 1.0))
		if top + hdr + lines * lh + sketch_h <= h * 0.95:
			break
		fs -= 1
	for l in [_num, _date, _body]:
		(l as Label).add_theme_font_size_override("font_size", fs)
	var hdr_h := lh * 1.25
	_num.position = Vector2(mx, top - lh * 0.15)
	_num.size = Vector2(tw * 0.3, lh)
	_date.position = Vector2(mx + tw * 0.4, top - lh * 0.15)
	_date.size = Vector2(tw * 0.6, lh)
	_body.position = Vector2(mx, top + hdr_h)
	_body.size = Vector2(tw, h - top - hdr_h)
	_body.reset_size()
	_body.size.x = tw
	if _sketch.visible:
		var th2 := _body.get_minimum_size().y
		_sketch.size = Vector2(lh * 3.0, lh * 3.0)
		_sketch.position = Vector2(mx + tw * 0.5 - lh * 1.5, top + hdr_h + th2 + lh * 0.1)
	# Rules under the baselines.
	var asc := _font.get_ascent(fs)
	_paper_mat.set_shader_parameter("rule_step", lh / h)
	_paper_mat.set_shader_parameter("rule_top", (top + hdr_h + asc + 3.0) / h)
	_paper_mat.set_shader_parameter("margin_x", (mx - 10.0) / w)
