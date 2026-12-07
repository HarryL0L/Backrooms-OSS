class_name FoundLevelsMenu
extends Control
## The pause menu's Found Levels page: how many of the side levels you've
## been into (Discovery, kept on this device), each as a worn index card.
## A found level's card is clean paper with the wanderer's mark, its name,
## its line and the day you found it; one you haven't found is a scuffed
## blank with "???" and, once you've read a notebook page about it, the
## page's clue in the writer's hand and how many of its pages you have.
## Under the cards, the pages you've kept: tap one to read it again.
## Works for every level in SideLevels, built or a placeholder.

signal closed
## A kept page was tapped (the game opens it in the PageView).
signal page_requested(n: int)

const CARD_PAPER := Color(0.80, 0.77, 0.67)
const CARD_BLANK := Color(0.27, 0.25, 0.21)
const INK := Color(0.12, 0.12, 0.14)
const PENCIL := Color(0.85, 0.82, 0.70)

var _count: Label
var _grid: GridContainer
var _pages: HFlowContainer
var _pages_title: Label
var _scroll: ScrollContainer
var _back: Button
var _hand: Font
static var _mark_tex: ImageTexture


func _ready() -> void:
	name = "FoundLevels"
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_hand = load(PageView.FONT) if ResourceLoader.exists(PageView.FONT) else get_theme_default_font()
	var shade := ColorRect.new()
	shade.color = Color(0, 0, 0, 0.62)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	add_child(shade)
	var panel := PanelContainer.new()
	panel.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	panel.offset_left = 28
	panel.offset_right = -28
	panel.offset_top = 18
	panel.offset_bottom = -18
	add_child(panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	panel.add_child(v)
	var top := HBoxContainer.new()
	top.add_theme_constant_override("separation", 18)
	v.add_child(top)
	var title := UITheme.title_label("FOUND LEVELS", 30)
	top.add_child(title)
	_count = UITheme.title_label("", 22)
	_count.name = "Count"
	_count.add_theme_color_override("font_color", UITheme.ACCENT)
	_count.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_count.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	top.add_child(_count)
	_back = Button.new()
	_back.name = "Back"
	_back.text = "Back"
	_back.custom_minimum_size = Vector2(140, 52)
	_back.pressed.connect(close)
	top.add_child(_back)
	_scroll = ScrollContainer.new()
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	v.add_child(_scroll)
	var inner := VBoxContainer.new()
	inner.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	inner.add_theme_constant_override("separation", 14)
	_scroll.add_child(inner)
	_grid = GridContainer.new()
	_grid.columns = 2
	_grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_grid.add_theme_constant_override("h_separation", 12)
	_grid.add_theme_constant_override("v_separation", 12)
	inner.add_child(_grid)
	_pages_title = UITheme.title_label("", 20)
	_pages_title.add_theme_color_override("font_color", UITheme.DIM)
	inner.add_child(_pages_title)
	_pages = HFlowContainer.new()
	_pages.add_theme_constant_override("h_separation", 10)
	_pages.add_theme_constant_override("v_separation", 10)
	inner.add_child(_pages)
	resized.connect(_columns)
	hide()


func open() -> void:
	refresh()
	show()
	_scroll.scroll_vertical = 0
	_columns()


func close() -> void:
	if not visible:
		return
	hide()
	closed.emit()


func _unhandled_input(event: InputEvent) -> void:
	if visible and (event.is_action_pressed("ui_cancel") or event.is_action_pressed("pause")):
		get_viewport().set_input_as_handled()
		close()


func _columns() -> void:
	_grid.columns = 2 if size.x > 900.0 else 1


## Rebuilds the cards from Discovery.
func refresh() -> void:
	for c in _grid.get_children():
		c.queue_free()
	for c in _pages.get_children():
		c.queue_free()
	var ids := SideLevels.ids()
	_count.text = "%d of %d found" % [Discovery.found_count(), ids.size()]
	# Found first (in the order you found them), then the rest.
	var found := []
	var rest := []
	for id in ids:
		if Discovery.is_found(id):
			found.append(id)
		else:
			rest.append(id)
	found.sort_custom(func(a: String, b: String) -> bool: return Discovery.found_time(a) < Discovery.found_time(b))
	# (the ones you have a clue to before the blank ones)
	var hinted := rest.filter(func(id: String) -> bool: return not Discovery.clues(id).is_empty())
	var blank := rest.filter(func(id: String) -> bool: return Discovery.clues(id).is_empty())
	for id in found + hinted + blank:
		_grid.add_child(_card(id))
	var all := Discovery.pages()
	var kept := []
	for p in all:
		if Discovery.is_read(int(p.n)):
			kept.append(p)
	_pages_title.text = "Notebook pages kept: %d of %d%s" % [kept.size(), all.size(),
			"" if not kept.is_empty() else "   (torn pages turn up in the rooms; the first is never far from where you start)"]
	for p in kept:
		var b := Button.new()
		b.text = "%d.  %s" % [int(p.n), String(p.date) if String(p.date) != "" else "(no date)"]
		b.custom_minimum_size = Vector2(150, 52)
		b.add_theme_font_override("font", _hand)
		b.add_theme_font_size_override("font_size", 22)
		var n := int(p.n)
		b.pressed.connect(func() -> void: page_requested.emit(n))
		_pages.add_child(b)


func _card(id: String) -> Control:
	var info := SideLevels.info(id)
	var found := Discovery.is_found(id)
	var about := Discovery.pages_about(id)
	var have := 0
	for p in about:
		if Discovery.is_read(int(p.n)):
			have += 1
	var card := PanelContainer.new()
	card.name = "Card_" + id
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	card.custom_minimum_size = Vector2(0, 112)
	var sb := StyleBoxFlat.new()
	sb.bg_color = CARD_PAPER if found else CARD_BLANK
	sb.border_color = Color(0.45, 0.4, 0.3, 0.9) if found else Color(0.5, 0.47, 0.38, 0.35)
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(2)
	sb.shadow_color = Color(0, 0, 0, 0.35)
	sb.shadow_size = 3
	sb.shadow_offset = Vector2(2, 3)
	sb.set_content_margin_all(1)
	card.add_theme_stylebox_override("panel", sb)
	# Paper grain and wear over the card (under its text).
	var grain := ColorRect.new()
	grain.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var gm := ShaderMaterial.new()
	gm.shader = load("res://shaders/notebook_paper.gdshader")
	gm.set_shader_parameter("ruled", 0.0)
	gm.set_shader_parameter("torn", 0.0)
	gm.set_shader_parameter("wear", 1.0 if found else 1.6)
	gm.set_shader_parameter("seed", float(id.hash() % 89))
	gm.set_shader_parameter("paper", sb.bg_color)
	gm.set_shader_parameter("aspect", 4.5)
	grain.material = gm
	grain.color = Color(1, 1, 1, 1)
	card.add_child(grain)
	var pad := MarginContainer.new()
	pad.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for side in ["left", "right"]:
		pad.add_theme_constant_override("margin_" + side, 16)
	for side in ["top", "bottom"]:
		pad.add_theme_constant_override("margin_" + side, 10)
	card.add_child(pad)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	pad.add_child(row)
	var icon := TextureRect.new()
	icon.custom_minimum_size = Vector2(64, 64)
	icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	icon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	icon.texture = _mark()
	icon.modulate = Color(0.12, 0.13, 0.2, 0.85) if found else Color(1, 1, 1, 0.07)
	row.add_child(icon)
	var col := VBoxContainer.new()
	col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	col.add_theme_constant_override("separation", 3)
	row.add_child(col)
	if found:
		var nm := _label(String(info.name), 22, INK)
		col.add_child(nm)
		var intro := _label(String(info.intro), 18, Color(0.24, 0.23, 0.2))
		intro.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		col.add_child(intro)
		var when := "Found %s" % Discovery.date_text(Discovery.found_time(id))
		if not about.is_empty():
			when += "     ·     Pages: %d/%d" % [have, about.size()]
		col.add_child(_label(when, 16, Color(0.36, 0.33, 0.27)))
	else:
		var q := _label("???", 26, Color(0.75, 0.72, 0.6, 0.75))
		col.add_child(q)
		var clues := Discovery.clues(id)
		for c in clues:
			var cl := _label(c, 21, PENCIL)
			cl.add_theme_font_override("font", _hand)
			cl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			col.add_child(cl)
		if not about.is_empty() and have > 0:
			col.add_child(_label("Pages: %d/%d" % [have, about.size()], 16, Color(0.7, 0.67, 0.55, 0.8)))
	card.set_meta("level", id)
	return card


func _label(text: String, fs: int, c: Color) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", fs)
	l.add_theme_color_override("font_color", c)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


static func _mark() -> ImageTexture:
	if _mark_tex == null:
		var img := EntranceTell.mark_image(96, Color(1, 1, 1), 4.6)
		img.generate_mipmaps()
		_mark_tex = ImageTexture.create_from_image(img)
	return _mark_tex
