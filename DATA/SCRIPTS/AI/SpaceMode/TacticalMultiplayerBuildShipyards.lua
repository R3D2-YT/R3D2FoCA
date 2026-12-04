-- R3D2FoCA: written for the shipyard AI (2026-12-01)
require("pgevents")

-- Skirmish only: builds the next skirmish shipyard the starbase offers
-- (Tier I at starbase level 2, Tier II at 3, Tier III at 4; each is limited to one per player).
-- The finished shipyard is parked: Prevent_AI_Usage keeps attack/free-store plans from
-- dragging it into fights, since it's a mobile unit with a Corvette category mask.

function Definitions()

	Category = "Tactical_Multiplayer_Build_Shipyards_Space"
	IgnoreTarget = true
	TaskForce = {
	{
		"MainForce"
		,"DenySpecialWeaponAttach"
		,"DenyHeroAttach"
		,"Tier_I_Shipyard_Skirmish | Tier_II_Shipyard_Skirmish | Tier_III_Shipyard_Skirmish = 1"
	}
	}
	AllowFreeStoreUnits = false

end

function MainForce_Thread()

	BlockOnCommand(MainForce.Build_All())

	for _, unit in pairs(MainForce.Get_Unit_Table()) do
		if TestValid(unit) then
			unit.Prevent_AI_Usage(true)
		end
	end

	MainForce.Set_Plan_Result(true)
	ScriptExit()
end

function MainForce_Production_Failed(tf, failed_object_type)
	ScriptExit()
end
