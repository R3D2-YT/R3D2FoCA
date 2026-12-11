-- R3D2FoCA: written for the shipyard AI (2026-12-01)
require("pgevents")

-- Skirmish only: builds the research station (sells the space upgrades; one per player).
-- (2026-12-04: replaced the three skirmish shipyards; ships are now built at the starbase.)
-- The finished station is parked: Prevent_AI_Usage keeps attack/free-store plans from
-- dragging it into fights, since it's a unit with a Corvette category mask.

function Definitions()

	Category = "Tactical_Multiplayer_Build_Shipyards_Space"
	IgnoreTarget = true
	TaskForce = {
	{
		"MainForce"
		,"DenySpecialWeaponAttach"
		,"DenyHeroAttach"
		,"Skirmish_Research_Station = 1"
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
