extends Reference
# [阿寶新增 12-31] 原作者沒寫買法的 24 個角色。這是 做補的買法.py 產生的，改那裡，不要改這裡。
const PLANS = {
	"character_archaeologist": {
		"weapon_type": "melee",
		"stats": {
			"stat_max_hp": 10.0,
			"stat_armor": 9.0,
			"stat_melee_damage": 8.0,
			"stat_percent_damage": 5.0,
			"stat_attack_speed": 5.0,
			"stat_speed": 4.0,
			"stat_luck": 4.0,
			"stat_harvesting": 3.0
		},
		"prefer_weapons": [
			"weapon_slingshot",
			"weapon_shovel"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	},
	"character_arsonist": {
		"weapon_type": "any",
		"stats": {
			"stat_elemental_damage": 10.0,
			"stat_max_hp": 9.0,
			"stat_armor": 8.0,
			"stat_attack_speed": 5.0,
			"stat_speed": 5.0,
			"stat_hp_regeneration": 3.0,
			"stat_harvesting": 3.0
		},
		"prefer_weapons": [
			"weapon_torch",
			"weapon_wand"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30,
		"weapon_set": "set_elemental"
	},
	"character_buccaneer": {
		"weapon_type": "ranged",
		"stats": {
			"stat_ranged_damage": 10.0,
			"stat_max_hp": 8.0,
			"stat_armor": 8.0,
			"stat_percent_damage": 6.0,
			"stat_crit_chance": 4.0,
			"stat_range": 3.0,
			"stat_harvesting": 3.0
		},
		"prefer_weapons": [
			"weapon_laser_gun"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30,
		"stack_combine": true
	},
	"character_builder": {
		"weapon_type": "ranged",
		"stats": {
			"stat_engineering": 10.0,
			"stat_max_hp": 9.0,
			"stat_armor": 9.0,
			"stat_hp_regeneration": 4.0,
			"stat_harvesting": 4.0,
			"stat_attack_speed": 2.0
		},
		"prefer_weapons": [
			"weapon_revolver"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	},
	"character_captain": {
		"weapon_type": "melee",
		"stats": {
			"stat_melee_damage": 9.0,
			"stat_max_hp": 8.0,
			"stat_armor": 8.0,
			"stat_percent_damage": 6.0,
			"stat_attack_speed": 6.0,
			"stat_harvesting": 4.0,
			"stat_dodge": 3.0
		},
		"prefer_weapons": [
			"weapon_spear"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30,
		"max_weapons": 5
	},
	"character_caveman": {
		"weapon_type": "melee",
		"stats": {
			"stat_melee_damage": 10.0,
			"stat_max_hp": 8.0,
			"stat_armor": 7.0,
			"stat_percent_damage": 6.0,
			"stat_attack_speed": 6.0,
			"stat_harvesting": 4.0,
			"stat_lifesteal": 3.0
		},
		"prefer_weapons": [
			"weapon_spear"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	},
	"character_chef": {
		"weapon_type": "melee",
		"stats": {
			"stat_melee_damage": 10.0,
			"stat_max_hp": 9.0,
			"stat_armor": 8.0,
			"stat_percent_damage": 6.0,
			"stat_attack_speed": 5.0,
			"stat_lifesteal": 4.0,
			"stat_harvesting": 3.0
		},
		"prefer_weapons": [
			"weapon_spoon",
			"weapon_torch"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	},
	"character_creature": {
		"weapon_type": "ranged",
		"stats": {
			"stat_curse": 8.0,
			"stat_attack_speed": 9.0,
			"stat_armor": 8.0,
			"stat_max_hp": 8.0,
			"stat_ranged_damage": 7.0,
			"stat_percent_damage": 5.0,
			"stat_lifesteal": 4.0
		},
		"prefer_weapons": [
			"weapon_smg",
			"weapon_machinegun"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30,
		"hitrate_pref": true
	},
	"character_curious": {
		"weapon_type": "melee",
		"stats": {
			"stat_melee_damage": 10.0,
			"stat_max_hp": 8.0,
			"stat_armor": 7.0,
			"stat_percent_damage": 6.0,
			"stat_attack_speed": 5.0,
			"stat_harvesting": 4.0,
			"stat_lifesteal": 3.0
		},
		"prefer_weapons": [],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30,
		"unique_weapons": true
	},
	"character_diver": {
		"weapon_type": "melee",
		"stats": {
			"stat_melee_damage": 10.0,
			"stat_crit_chance": 8.0,
			"stat_max_hp": 8.0,
			"stat_armor": 6.0,
			"stat_attack_speed": 6.0,
			"stat_percent_damage": 5.0,
			"stat_lifesteal": 3.0
		},
		"prefer_weapons": [
			"weapon_harpoon_gun",
			"weapon_dagger"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	},
	"character_droid": {
		"weapon_type": "ranged",
		"stats": {
			"stat_armor": 10.0,
			"stat_ranged_damage": 9.0,
			"stat_harvesting": 8.0,
			"stat_percent_damage": 6.0,
			"stat_attack_speed": 5.0,
			"stat_max_hp": 3.0
		},
		"prefer_weapons": [
			"weapon_double_barrel_shotgun"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 80,
		"gold_floor": 120,
		"reroll_keep": 60
	},
	"character_druid": {
		"weapon_type": "ranged",
		"stats": {
			"stat_max_hp": 10.0,
			"stat_armor": 9.0,
			"stat_luck": 7.0,
			"stat_ranged_damage": 6.0,
			"stat_percent_damage": 6.0,
			"stat_attack_speed": 4.0,
			"stat_dodge": 3.0
		},
		"prefer_weapons": [
			"weapon_pan_flute",
			"weapon_slingshot"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	},
	"character_dwarf": {
		"weapon_type": "melee",
		"stats": {
			"stat_armor": 10.0,
			"stat_max_hp": 9.0,
			"stat_engineering": 8.0,
			"stat_melee_damage": 8.0,
			"stat_percent_damage": 6.0,
			"stat_speed": 3.0,
			"stat_harvesting": 3.0
		},
		"prefer_weapons": [
			"weapon_crowbar",
			"weapon_wrench"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	},
	"character_gangster": {
		"weapon_type": "melee",
		"stats": {
			"stat_attack_speed": 10.0,
			"stat_armor": 8.0,
			"stat_max_hp": 8.0,
			"stat_melee_damage": 7.0,
			"stat_percent_damage": 6.0,
			"stat_crit_chance": 5.0,
			"stat_speed": 3.0
		},
		"prefer_weapons": [
			"weapon_lightning_shiv"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	},
	"character_hiker": {
		"weapon_type": "melee",
		"stats": {
			"stat_speed": 9.0,
			"stat_melee_damage": 10.0,
			"stat_armor": 8.0,
			"stat_max_hp": 7.0,
			"stat_percent_damage": 6.0,
			"stat_dodge": 4.0,
			"stat_harvesting": 3.0
		},
		"prefer_weapons": [
			"weapon_jousting_lance",
			"weapon_boomerang"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	},
	"character_mad_scientist": {
		"weapon_type": "any",
		"stats": {
			"stat_engineering": 10.0,
			"stat_max_hp": 9.0,
			"stat_armor": 9.0,
			"stat_hp_regeneration": 4.0,
			"stat_harvesting": 4.0
		},
		"prefer_weapons": [
			"weapon_wrench"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	},
	"character_ogre": {
		"weapon_type": "melee",
		"stats": {
			"stat_melee_damage": 10.0,
			"stat_max_hp": 9.0,
			"stat_armor": 9.0,
			"stat_percent_damage": 7.0,
			"stat_lifesteal": 3.0,
			"stat_hp_regeneration": 3.0,
			"stat_speed": 3.0
		},
		"prefer_weapons": [
			"weapon_flail"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	},
	"character_poacher": {
		"weapon_type": "melee",
		"stats": {
			"stat_max_hp": 10.0,
			"stat_armor": 10.0,
			"stat_melee_damage": 8.0,
			"stat_attack_speed": 6.0,
			"stat_crit_chance": 4.0,
			"stat_speed": 4.0,
			"stat_lifesteal": 4.0
		},
		"prefer_weapons": [
			"weapon_awl",
			"weapon_crowbar"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	},
	"character_romantic": {
		"weapon_type": "ranged",
		"stats": {
			"stat_max_hp": 10.0,
			"stat_attack_speed": 10.0,
			"stat_armor": 8.0,
			"stat_ranged_damage": 5.0,
			"stat_dodge": 4.0,
			"stat_hp_regeneration": 3.0,
			"stat_harvesting": 3.0
		},
		"prefer_weapons": [
			"weapon_smg"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30,
		"hitrate_pref": true
	},
	"character_sailor": {
		"weapon_type": "melee",
		"stats": {
			"stat_melee_damage": 10.0,
			"stat_armor": 9.0,
			"stat_max_hp": 9.0,
			"stat_attack_speed": 6.0,
			"stat_percent_damage": 4.0,
			"stat_lifesteal": 4.0
		},
		"prefer_weapons": [
			"weapon_trident",
			"weapon_anchor"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 0
	},
	"character_survivor": {
		"weapon_type": "any",
		"stats": {
			"stat_max_hp": 10.0,
			"stat_armor": 9.0,
			"stat_luck": 5.0,
			"stat_melee_damage": 5.0,
			"stat_ranged_damage": 5.0,
			"stat_percent_damage": 6.0,
			"stat_attack_speed": 5.0,
			"stat_hp_regeneration": 4.0
		},
		"prefer_weapons": [
			"weapon_wrench",
			"weapon_slingshot"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30,
		"max_weapons": 8
	},
	"character_time_shifter": {
		"weapon_type": "melee",
		"stats": {
			"stat_max_hp": 10.0,
			"stat_armor": 9.0,
			"stat_melee_damage": 9.0,
			"stat_percent_damage": 6.0,
			"stat_attack_speed": 6.0,
			"stat_speed": 5.0,
			"stat_lifesteal": 4.0,
			"stat_hp_regeneration": 3.0
		},
		"prefer_weapons": [
			"weapon_awl",
			"weapon_spear"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	},
	"character_variant": {
		"weapon_type": "any",
		"stats": {
			"stat_max_hp": 9.0,
			"stat_armor": 9.0,
			"stat_percent_damage": 7.0,
			"stat_attack_speed": 6.0,
			"stat_melee_damage": 5.0,
			"stat_ranged_damage": 5.0,
			"stat_crit_chance": 4.0,
			"stat_harvesting": 3.0
		},
		"prefer_weapons": [
			"weapon_awl",
			"weapon_slingshot"
		],
		"phase_boost": {
			"until_wave": 7,
			"stats": {
				"stat_max_hp": 1.5,
				"stat_armor": 1.5
			}
		},
		"harvest_cap": 30
	},
	"character_veteran": {
		"weapon_type": "ranged",
		"stats": {
			"stat_armor": 10.0,
			"stat_max_hp": 9.0,
			"stat_ranged_damage": 9.0,
			"stat_percent_damage": 7.0,
			"stat_attack_speed": 5.0,
			"stat_hp_regeneration": 3.0,
			"stat_lifesteal": 3.0
		},
		"prefer_weapons": [
			"weapon_sticky_grenade",
			"weapon_machinegun"
		],
		"phase_boost": {
			"until_wave": 6,
			"stats": {
				"stat_max_hp": 1.4
			}
		},
		"harvest_cap": 30
	}
}
