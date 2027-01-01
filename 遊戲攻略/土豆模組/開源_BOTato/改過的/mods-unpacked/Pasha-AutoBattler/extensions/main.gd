extends "res://main.gd"

const AICanvas  = preload("res://mods-unpacked/Pasha-AutoBattler/extensions/ai_canvas.gd")
const AITelemetry = preload("res://mods-unpacked/Pasha-AutoBattler/extensions/ai_telemetry.gd")
const CoopFocusHud = preload("res://mods-unpacked/Pasha-AutoBattler/extensions/coop_focus_hud.gd")

const AbaoOrders = preload("res://mods-unpacked/Pasha-AutoBattler/steering/abao_orders.gd")   # [阿寶改 12-31]

var canvas_layer
var ai_telemetry
var coop_focus_hud

func _ready():
	canvas_layer = AICanvas.new()
	add_child(canvas_layer)
	ai_telemetry = AITelemetry.new()
	add_child(ai_telemetry)
	coop_focus_hud = CoopFocusHud.new()
	add_child(coop_focus_hud)
	var orders = AbaoOrders.new()   # [阿寶改 12-31] 口令插口
	orders.name = "AbaoOrders"
	add_child(orders)

func free():
	remove_child(canvas_layer)
	.free()
